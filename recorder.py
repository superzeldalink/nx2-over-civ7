#!/usr/bin/env python3
"""Read nx2-flow's recorder.dat (<folder>/recorder; nx2-flow loader/runtime/recorder.c): where each of the game's busy threads
was, a hundred times a second, and the game's graphics calls as they began and ended, over the last minute or so before the game
ended.

    python3 -I recorder.py <recorder.dat> [--log <log.txt>] [--last <ms>] [--all]

--log names the threads by the loader's log ("thread N of the game's", their priority and core); --last is the stretch before
the end that is shown thread by thread (2000 ms); --all prints every record in order.

The file comes from the console: it is only read here, as data."""
import argparse
import collections
import re
import struct
import sys

SVC = {0x0B: 'SleepThread', 0x18: 'WaitSynchronization', 0x1A: 'ArbitrateLock', 0x1C: 'WaitProcessWideKeyAtomic',
       0x21: 'SendSyncRequest', 0x34: 'WaitForAddress', 0x35: 'SignalToAddress', 0x2C: 'MapPhysicalMemory', 0x01: 'SetHeapSize',
       0x06: 'QueryMemory', 0x03: 'SetMemoryAttribute', 0x80: 'SetGpuMemoryAttribute'}
WAITS = {0x0B, 0x18, 0x1A, 0x1C, 0x21, 0x34}
MASK = (1 << 39) - 1  # (a Switch 2 game signs its return addresses: the high bits are the signature)


def read_head(data):
    if len(data) < 0x1000 or data[:8] != b'NX2REC1\0':
        raise SystemExit('not a recorder file (no NX2REC1 at its start)')
    head, rec, recs, every_us = struct.unpack_from('<4I', data, 8)
    freq, start_tick = struct.unpack_from('<2Q', data, 24)
    nmod, ticks_ok = struct.unpack_from('<2I', data, 40)
    if rec != 64 or head < 0x1000 or head + rec * recs > len(data) or nmod > 32:
        raise SystemExit('a recorder file of another shape (record %d bytes, %d records, %d modules)' % (rec, recs, nmod))
    modules = []
    for k in range(nmod):
        at = 48 + 64 * k
        name = data[at:at + 32].split(b'\0')[0].decode('ascii', 'replace')
        code, code_end, dat, dat_end = struct.unpack_from('<4Q', data, at + 32)
        modules.append((name, code, code_end, dat, dat_end))
    watched = []
    for k in range(24):
        at = 48 + 64 * 32 + 48 * k
        watched.append(data[at:at + 48].split(b'\0')[0].decode('ascii', 'replace'))
    return dict(head=head, recs=recs, every_us=every_us, freq=freq, ticks_ok=ticks_ok, modules=modules, watched=watched)


def where(modules, a):
    a &= MASK
    for name, code, code_end, dat, dat_end in modules:
        if code <= a < code_end:
            return '%s+%x' % (name, a - code)
        if dat and dat <= a < dat_end:
            return '%s+%x' % (name, (code_end - code) + (a - dat))
    for name, code, code_end, dat, dat_end in modules:  # (the loader's system call thunks are kept just before each module)
        if code - 0x10000 <= a < code:
            return "%s's system call thunk" % name
    return '%x' % a


def read_records(data, h):
    """The records in the order they were written: the ring is written in turn, so where the times fall back is its start."""
    found = []
    for k in range(h['recs']):
        at = h['head'] + 64 * k
        ms, kind = struct.unpack_from('<IH', data, at)
        if kind in (1, 2):
            found.append((k, ms, at))
    for j in range(len(found) - 1):
        if found[j][1] > found[j + 1][1]:
            found = found[j + 1:] + found[:j + 1]
            break
    out = []
    for _, ms, at in found:
        kind = struct.unpack_from('<H', data, at + 4)[0]
        if kind == 1:
            slot, ran_us, svc = struct.unpack_from('<HIH', data, at + 6)
            pc, lr, sp, f0, f1, f2 = struct.unpack_from('<6Q', data, at + 16)
            out.append(dict(ms=ms, kind=1, slot=slot, ran_us=ran_us, svc=svc, pc=pc, lr=lr, sp=sp, frames=[f for f in (f0, f1, f2) if f]))
        else:
            what = struct.unpack_from('<H', data, at + 6)[0]
            call, phase = struct.unpack_from('<IH', data, at + 8)
            thread, a, b, r = struct.unpack_from('<4Q', data, at + 16)
            out.append(dict(ms=ms, kind=2, what=what, call=call, phase=phase, thread=thread, a=a, b=b, r=r))
    return out


def thread_names(log_path):
    names = {0: 'main'}
    if not log_path:
        return names
    pat = re.compile(r'\[svc\] thread (\d+) of the game\'s \(handle [0-9a-f]+\): priority (-?\d+), core (-?\d+) asked; it has core (-?\d+)')
    with open(log_path, 'rb') as f:
        for raw in f:
            m = pat.search(raw.decode('utf-8', 'replace'))
            if m:
                names[int(m.group(1))] = 'thread %s (priority %s, core %s)' % (m.group(1), m.group(2), m.group(4))
    return names


def call_name(h, what):
    if what == 0xFFFF:
        return 'a call between modules'
    if what == 0xFFFE:
        return 'graphics calls left out (their count is the call number)'
    if what < len(h['watched']) and h['watched'][what]:
        return h['watched'][what]
    return 'watched call %d' % what


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('file')
    ap.add_argument('--log')
    ap.add_argument('--last', type=int, default=2000)
    ap.add_argument('--all', action='store_true')
    args = ap.parse_args()
    data = open(args.file, 'rb').read()
    h = read_head(data)
    recs = read_records(data, h)
    names = thread_names(args.log)
    mods = h['modules']
    print('modules: ' + ', '.join('%s at %x' % (m[0], m[1]) for m in mods))
    print('graphics calls watched: ' + ', '.join('%d %s' % (k, n) for k, n in enumerate(h['watched']) if n))
    if not recs:
        print('no records: the recorder wrote none')
        return
    samples = [r for r in recs if r['kind'] == 1]
    marks = [r for r in recs if r['kind'] == 2]
    first, end = recs[0]['ms'], recs[-1]['ms']
    print('%d records (%d places of threads, %d graphics calls), from %.2f s to %.2f s after the recorder started; the kernel %s which '
          'threads ran' % (len(recs), len(samples), len(marks), first / 1000, end / 1000, 'said' if h['ticks_ok'] else 'did not say'))

    def place(r):
        up = ' < '.join([where(mods, r['lr'])] + [where(mods, f) for f in r['frames']])
        if r['svc'] != 0xFFFF:
            return 'in system call %x %s, from %s' % (r['svc'], SVC.get(r['svc'], ''), up)
        return 'at %s, from %s' % (where(mods, r['pc']), up)

    def name(slot):
        return names.get(slot, 'thread %d' % slot)

    if args.all:
        for r in recs:
            if r['kind'] == 1:
                print('%9.3f  %-36s %s%s' % (r['ms'] / 1000, name(r['slot'])[:36], place(r), '  (ran %d us)' % r['ran_us'] if r['ran_us'] else ''))
            else:
                print('%9.3f  graphics %-5s %-28s call %d of it, thread %x: %x %x -> %x' % (r['ms'] / 1000, 'begin' if r['phase'] == 0 else 'end',
                      call_name(h, r['what']), r['call'], r['thread'], r['a'], r['b'], r['r']))
        return

    # Each thread in the last stretch: those that ran first, by how long, with where they were; then those that only waited.
    since = end - args.last
    by = collections.defaultdict(list)
    for r in samples:
        if r['ms'] >= since:
            by[r['slot']].append(r)
    busy, waiting = [], []
    for slot, rs in by.items():
        ran = sum(r['ran_us'] for r in rs)
        worked = [r for r in rs if r['svc'] not in WAITS]
        (busy if ran or worked else waiting).append((ran, len(worked), slot, rs))
    print('\nthe last %d ms (from %.3f s): %d threads ran or were outside a wait, %d only waited' % (args.last, since / 1000, len(busy), len(waiting)))
    for ran, worked, slot, rs in sorted(busy, key=lambda t: (-t[0], -t[1])):
        last = rs[-1]
        print('  %s: %d looks, %.1f ms run; last at %.3f s, %s' % (name(slot), len(rs), ran / 1000, last['ms'] / 1000, place(last)))
        most = collections.Counter(where(mods, r['pc']) for r in rs if r['svc'] not in WAITS).most_common(5)
        if most:
            print('      most at: ' + ', '.join('%s (%d)' % m for m in most))
    print('\nonly waiting (where, at the last look):')
    for _, _, slot, rs in sorted(waiting, key=lambda t: t[2]):
        print('  %s: %s' % (name(slot), place(rs[-1])))

    # Graphics calls begun and not ended at the end, and the last ones of each kind.
    left_out = sum(r['call'] for r in marks if r['what'] == 0xFFFE)
    marks = [r for r in marks if r['what'] != 0xFFFE]
    if left_out:
        print('\n(%d graphics calls were left out: the recorder keeps the newest %d of each look)' % (left_out, 16))
    open_calls = {}
    for r in marks:
        key = (r['what'], r['call'])
        if r['phase'] == 0:
            open_calls[key] = r
        else:
            open_calls.pop(key, None)
    print('\ngraphics calls begun and not ended when the file ends:')
    for (what, call), r in sorted(open_calls.items(), key=lambda kv: kv[1]['ms']):
        print('  %.3f s  %s, call %d of it, thread %x (%x, %x)' % (r['ms'] / 1000, call_name(h, what), call, r['thread'], r['a'], r['b']))
    if not open_calls:
        print('  none')
    print('\nthe last graphics calls:')
    for r in marks[-12:]:
        print('  %.3f s  %-5s %s, call %d of it, thread %x (%x, %x) -> %x' % (r['ms'] / 1000, 'begin' if r['phase'] == 0 else 'end',
              call_name(h, r['what']), r['call'], r['thread'], r['a'], r['b'], r['r']))


if __name__ == '__main__':
    sys.exit(main())
