#!/usr/bin/env python3
"""Read nx2-flow's recorder.dat (<folder>/recorder; nx2-flow loader/runtime/recorder.c): where each of the game's busy threads
was, a hundred times a second, and the game's graphics calls as they began and ended, over the last minute or so before the game
ended.

    python3 -I recorder.py <recorder.dat> [--log <log.txt>] [--last <ms>] [--all] [--regs <regs.dat> [--regs-last <n>]]

--log names the threads by the loader's log ("thread N of the game's", their priority and core); --last is the stretch before
the end that is shown thread by thread (2000 ms); --all prints every record in order. --regs reads regs.dat (the recorder's text "hot <module> <from> <to>"): a thread's registers
about every millisecond while it was in that stretch of code; the last --regs-last (12) looks are shown whole, the rest by place.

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


REG_V = list(range(8)) + list(range(16, 27))
KINDS = {1: 'io', 2: 'static', 3: 'code', 4: 'code data', 5: 'heap', 6: 'shared', 8: 'alias code', 9: 'alias code data', 0xA: 'ipc',
         0xB: 'stack', 0xC: 'thread local', 0xD: 'transfer', 0xE: 'process', 0x10: 'shared code', 0x11: 'inaccessible', 0x12: 'non-secure ipc',
         0x13: 'non-device ipc', 0x14: 'kernel', 0x15: 'gpu'}


def pointed(b):
    """regs.dat's byte for what a register points at (recorder.c points_at): '' not an address, else where."""
    if b == 0:
        return ''
    if b == 0xFE:
        return 'NOTHING THERE'
    if b == 0xFF:
        return '(not asked)'
    perm = ''.join(c if b & m else '-' for c, m in (('r', 1), ('w', 2), ('x', 4)))
    return '%s %s' % (KINDS.get(b >> 3, 'kind %x' % (b >> 3)), perm)


def show_regs(path, mods, names, last):
    data = open(path, 'rb').read()
    if len(data) < 0x1000 or data[:8] != b'NX2REG1\0':
        print('%s: not a register file (no NX2REG1 at its start)' % path)
        return
    head, rec, nrecs, hot_us = struct.unpack_from('<4I', data, 8)
    module = data[40:72].split(b'\0')[0].decode('ascii', 'replace')
    hot_from, hot_to, off_from, off_to = struct.unpack_from('<4Q', data, 72)
    seq_head, periods = struct.unpack_from('<2I', data, 104)
    if rec != 640 or head + rec * nrecs > len(data):
        print('%s: a register file of another shape' % path)
        return
    walk_from, walk_to = struct.unpack_from('<2Q', data, 112)
    regs, walks = [], []
    for k in range(nrecs):
        at = head + rec * k
        ms, kind, slot, seq, psr = struct.unpack_from('<IHHII', data, at)
        if kind == 4:
            part, nodes = struct.unpack_from('<2H', data, at + 12)
            base, first = struct.unpack_from('<2Q', data, at + 16)
            ended, total = struct.unpack_from('<2I', data, at + 32)
            vals = [struct.unpack_from('<12Q', data, at + 40 + 96 * j) for j in range(min(nodes, 6))]
            walks.append(dict(k=k, ms=ms, slot=slot, part=part, base=base, first=first, ended=ended, total=total, nodes=vals))
            continue
        if kind != 3:
            continue
        tick, ran, pc, sp = struct.unpack_from('<4Q', data, at + 16)
        fpcr, fpsr = struct.unpack_from('<2I', data, at + 48)
        x = struct.unpack_from('<31Q', data, at + 56)
        v = [data[at + 304 + 16 * j:at + 320 + 16 * j] for j in range(19)]
        points = data[at + 608:at + 640]
        regs.append(dict(ms=ms, slot=slot, seq=seq, psr=psr, tick=tick, ran=ran, pc=pc, sp=sp, fpcr=fpcr, fpsr=fpsr, x=x, v=v, points=points))
    regs.sort(key=lambda r: r['seq'])
    print('\nregs.dat: %s+%x..%x, a look about every %u us; %d looks kept, %d stretches ended (the head says seq %d)%s' % (
        module, off_from, off_to, hot_us, len(regs), periods, seq_head,
        '; the list walked at %s+%x..%x read %d times' % (module, walk_from, walk_to, sum(1 for w in walks if w['part'] == 0)) if walk_to else ''))
    show_walks(walks, mods)
    if not regs:
        return
    stretches, cur = [], [regs[0]]
    for r in regs[1:]:
        if r['slot'] != cur[-1]['slot'] or r['ms'] - cur[-1]['ms'] > 500:
            stretches.append(cur)
            cur = []
        cur.append(r)
    stretches.append(cur)
    for st in stretches:
        print('  %s: %d looks from %.3f s to %.3f s' % (names.get(st[0]['slot'], 'slot %d' % st[0]['slot']), len(st), st[0]['ms'] / 1000,
                                                       st[-1]['ms'] / 1000))
    print('the last stretch, by place (look, ms, pc; registers pointing at nothing):')
    for r in stretches[-1][-200:]:
        bad = [('x%d' % j if j < 31 else 'pc') for j in range(32) if r['points'][j] == 0xFE]
        print('  %6d %9.3f  %s  lr %s%s' % (r['seq'], r['ms'] / 1000, where(mods, r['pc']), where(mods, r['x'][30]),
                                          '  NOTHING AT ' + ' '.join(bad) if bad else ''))
    for r in regs[-last:]:
        print('\nlook %d at %.3f s, %s, pc %s, sp %x, psr %x, fpcr %x, fpsr %x, ran %d ticks' % (
            r['seq'], r['ms'] / 1000, names.get(r['slot'], 'slot %d' % r['slot']), where(mods, r['pc']), r['sp'], r['psr'], r['fpcr'],
            r['fpsr'], r['ran']))
        for k in range(0, 31, 4):
            print('  ' + '  '.join('x%-2d %16x %-22s' % (j, r['x'][j], where(mods, r['x'][j]) if where(mods, r['x'][j]) != '%x' % (r['x'][j] & MASK)
                                                         else pointed(r['points'][j])) for j in range(k, min(k + 4, 31))))
        bad = [('x%d' % j if j < 31 else 'pc') for j in range(32) if r['points'][j] == 0xFE]
        if bad:
            print('  pointing at nothing: ' + ', '.join(bad))
        for j, b in enumerate(r['v']):
            f = struct.unpack('<4f', b)
            print('  v%-2d %s  (%s)' % (REG_V[j], b[::-1].hex(), ' '.join('%.6g' % z for z in f)))


NOT_READ = 0xBAD0BAD0BAD0BAD0


def show_walks(walks, mods):
    """The lists read at the walk (recorder.c walk_read): each node, its object, and the pointers the walk follows from it."""
    def h(v):
        return '(none)' if v == NOT_READ else '%x' % v
    for w in sorted(walks, key=lambda w: w['k']):
        if w['part'] == 0:
            print('\nthe list at %x (its head %x), read at %.3f s by thread slot %d; its first node %s' % (w['base'], w['base'] + 8, w['ms'] / 1000,
                                                                                                   w['slot'], h(w['first'])))
            print('     node         next         object       flags count  +0x10        +0x38        ->+0x70      ->+0x40      n    array        [0]+0x10 [0]+0x18')
        for v in w['nodes']:
            fc = '(none)        ' if v[3] == NOT_READ else '%8x %5d' % (v[3] & 0xFFFFFFFF, v[3] >> 32)
            print('  %-12s %-12s %-12s %s  %-12s %-12s %-12s %-12s %-4s %-12s %-8s %s' % (
                h(v[0]), h(v[1]), h(v[2]), fc, h(v[4]), h(v[5]), h(v[6]), h(v[7]), h(v[8]), h(v[9]), h(v[10]), h(v[11])))
        if w['ended']:
            print('  -> %d nodes; %s' % (w['total'], {1: 'back at the head', 2: 'a node with no memory there', 3: 'stopped at 64'}.get(w['ended'], '?')))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('file')
    ap.add_argument('--log')
    ap.add_argument('--last', type=int, default=2000)
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--regs')
    ap.add_argument('--regs-last', type=int, default=12)
    args = ap.parse_args()
    try:
        report(args)
    finally:
        if args.regs:
            h = read_head(open(args.file, 'rb').read())
            show_regs(args.regs, h['modules'], thread_names(args.log), args.regs_last)


def report(args):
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
