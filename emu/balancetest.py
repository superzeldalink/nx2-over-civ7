"""python3 -I emu/balancetest.py /path/to/fittest [kept/bananza-host [original table-own.byml]]"""
from pathlib import Path
import os
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import heapdef

PROG = Path(sys.argv[1]).resolve()
NAME = 'Product.Nin_Ounce_NVN2.HeapDef.byml.zs'
MB = 1 << 20


def table():
    # A small BYML with two fixed siblings. No game data needed.
    def word(i):
        return struct.pack('<I', i)
    buf = bytearray(b'YB\x02\x00' + bytes(12))

    def add(block):
        start = len(buf)
        buf.extend(block)
        return start

    def strings(names):
        data = bytearray()
        offsets = []
        for s in names:
            offsets.append(len(data))
            data.extend(s.encode() + b'\0')
        offsets.append(len(data))
        return add(word(0xc2 + len(names)*256) + b''.join(word(4+4*len(offsets)+off) for off in offsets) + data)

    def dictionary(*items):
        return add(word(0xc1 + len(items)*256) + b''.join(word(key + (kind << 24)) + word(val) for key, kind, val in items))

    keys = strings(['Donor', 'Heaps', 'Parent', 'Size', 'Target'])
    texts = strings(['Arena'])
    donor = dictionary((2, 0xa0, 0), (3, 0xd1, 256*1024))
    target = dictionary((2, 0xa0, 0), (3, 0xd1, 128*1024))
    heaps = dictionary((0, 0xc1, donor), (4, 0xc1, target))
    root = dictionary((1, 0xc1, heaps))
    struct.pack_into('<III', buf, 4, keys, texts, root)
    return bytes(buf)


def row(addr, parent, name, size, hole, fresh, checks=3):
    return '\t'.join(map(str, (addr, 1, parent, addr, size*MB, '-', 'exp', 60, 0, 0, 0, 0,
                               hole*MB, 0, 60, checks, 0, fresh*MB, '-', name))) + '\n'


def run(folder, command, *args):
    p = subprocess.run([PROG, command, folder/'mods', *map(str, args)], env=dict(os.environ, NX2_FOLDER=str(folder)),
                       stdout=subprocess.PIPE, text=True, check=True)
    return p.stdout


def setup(folder, raw):
    p = folder/'mods/System/HeapSize'/NAME
    p.parent.mkdir(parents=True)
    p.write_bytes(raw)
    (folder/'allocs').touch()
    return p


def synthetic(folder, mode):
    raw = table()
    old = heapdef.packed(raw)
    p = setup(folder, old)
    if mode in ('noauto', 'noheaps', 'nofit'):
        (folder/mode).touch()
    if mode == 'noallocs':
        (folder/'allocs').unlink()
    report = folder/'heaps.txt'
    data = 'nx2-flow heaps 2\ngame 0400000000000001 told 6600\nlooks 60 torn 0 seconds 60\n'
    data += row(1, 0, 'Arena', 450, 10, 5)
    data += row(2, 1, 'Target', 128, 4, 2)
    data += row(3, 9 if mode == 'foreign' else 1, 'Donor', 256, 100, 5 if mode == 'used' else 90,
                1 if mode == 'unchecked' else 3)
    if mode == 'twins':
        data += row(4, 1, 'Donor', 256, 90, 90)
    if mode == 'nested':
        data += row(4, 3, 'Pool', 16, 10, 10)
    report.write_text(data)
    run(folder, 'balance', report, 'Target', 16*MB, 6*MB, 1 if mode == 'single' else 3, mode)
    next_file = folder/'fit-next.txt'
    assert p.read_bytes() == old
    if mode not in ('apply', 'manual', 'disable', 'held'):
        assert not next_file.exists() and not (folder/'fit-next.zs').exists(), mode
        return
    assert 'balance 1' in next_file.read_text()
    expected = heapdef.packed(heapdef.with_sizes(raw, {'Donor': 245*1024, 'Target': 139*1024}))
    assert (folder/'fit-next.zs').read_bytes() == expected
    if mode == 'manual':
        p.write_bytes(b'changed by hand')
        run(folder, 'start')
        assert p.read_bytes() == b'changed by hand'
    elif mode == 'disable':
        (folder/'noauto').touch()
        run(folder, 'start')
        assert p.read_bytes() == old
    elif mode == 'held':
        run(folder, 'trial', 95)
        assert p.read_bytes() == expected and 'status held' in (folder/'fit-state.txt').read_text()
    else:
        run(folder, 'trial', 5, 'died')
        assert p.read_bytes() == expected
        run(folder, 'start')
        assert p.read_bytes() == old and 'status reverted' in (folder/'fit-state.txt').read_text()
    assert not (folder/'told').exists()


def replay(folder, base, tag):
    src = base/tag/'folder'
    old = (src/'mods/System/HeapSize'/NAME).read_bytes()
    p = setup(folder, old)
    (folder/'told').write_bytes((src/'told').read_bytes())
    events = [l.split('\t') for l in (src/'allocs.txt').read_text().splitlines()[4:]]
    event, = [e for e in events if int(e[0]) >= MB and int(e[2]) and not int(e[1])]
    run(folder, 'balance', src/'heaps.txt', event[8], event[0], event[4], event[2])
    expected = (base/'h-8/folder/mods/System/HeapSize'/NAME).read_bytes()
    assert (folder/'fit-next.zs').read_bytes() == expected
    run(folder, 'trial', 5, 'died')
    assert p.read_bytes() == expected and (folder/'told').read_bytes() == b'6168'
    run(folder, 'start')
    assert p.read_bytes() == old and (folder/'told').read_bytes() == b'6168'


def first_table(folder, base, original, mode):
    mods = folder/'mods'
    mods.mkdir(parents=True)
    env = dict(os.environ, NX2_FOLDER=str(folder), NX2_TEST_TITLE='040074a01bf12000',
               NX2_TEST_VERSION='3.2.0', NX2_TEST_MEMORY='0')
    if mode == 'version':
        env['NX2_TEST_VERSION'] = '3.2.1'
    if mode == 'manual':
        env['NX2_TEST_MEMORY'] = '6100'
    if mode == 'title':
        env['NX2_TEST_TITLE'] = '0400000000000001'
    if mode == 'noauto':
        (folder/'noauto').touch()
    if mode == 'different':
        data = heapdef.with_sizes(original.read_bytes(), {'SubScene': 1800*1024})
        original = folder/'different.byml'
        original.write_bytes(data)
    given = {'console': 6190, 'native': 9000, 'low': 6000}.get(mode, 6192)
    (folder/'told-last').write_text(f'mb={given - 64}\nfrom=automatic\ngiven={given}\n')
    def call(*args):
        subprocess.run([PROG, *args], env=env, check=True, stdout=subprocess.PIPE)
    call('tableis', original, NAME)
    call('trial', mods, '5', 'died', mode)
    if mode == 'gameshare':
        for _ in range(4):
            assert not (folder/'fit-died').exists()
            call('trial', mods, '90', 'died', mode)
            assert 'status trying' in (folder/'fit-state.txt').read_text()
        call('trial', mods, '5', 'died')
    p = mods/'System/HeapSize'/NAME
    if mode in ('console', 'emulator', 'gameshare', 'other', 'stale'):
        assert p.read_bytes() == (base/'p-8/folder/mods/System/HeapSize'/NAME).read_bytes()
        assert (folder/'told').read_bytes() == b'6168'
        call('start', mods)
        assert 'status reverted' in (folder/'fit-state.txt').read_text()
    assert not p.exists() and not (folder/'told').exists(), mode


with tempfile.TemporaryDirectory() as tmp:
    modes = 'apply held manual disable cancel single foreign used unchecked twins nested noallocs noauto noheaps nofit'.split()
    for scenario in modes:
        synthetic(Path(tmp)/scenario, scenario)
    print(len(modes), 'synthetic redistribution and recovery checks passed')
    if len(sys.argv) > 2:
        for tag in ('h-5', 'h-6'):
            replay(Path(tmp)/tag, Path(sys.argv[2]), tag)
            print(tag, 'matched h-8 and restored the original table after simulated early exit')
    if len(sys.argv) > 3:
        cases = 'console emulator gameshare other stale native low noauto version title manual different'.split()
        for mode in cases:
            first_table(Path(tmp)/('start-' + mode), Path(sys.argv[2]), Path(sys.argv[3]), mode)
        print(len(cases), 'starting profile checks passed')
