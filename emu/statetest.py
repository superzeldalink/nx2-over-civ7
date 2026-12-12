"""statetest.py <fittest program> <work folder> <heaps.txt (any measurement of the step-1 table)>: what the loader's fit.c does over several
starts of a game, on the PC: a fitted table put in place, held, taken back. Each start is a run of the program (fittest.c), as on
the console each is a new process; the files it leaves are looked at after each."""
import os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
TOP = os.path.dirname(TOOLS) if os.path.basename(TOOLS) == 'nx2-fit' else TOOLS  # the workspace: the folder above , or the tools' own folder at the root of a clone of nx2-over-civ7
sys.path.insert(0, os.path.join(HERE, '..'))
import fit, heapdef

prog, work, heaps = sys.argv[1:4]
os.makedirs(work, exist_ok=True)
NAME = 'Product.Nin_Ounce_NVN2.HeapDef.byml.zs'
STEP1 = open(os.path.join(TOP, 'oot-heapdef/step1', NAME), 'rb').read()
RAW = open(os.path.join(TOP, 'oot-heapdef/step1/heapdef.byml'), 'rb').read()
fails = []


def measurement(path, mapped_mb, looks=None):
    lines = [l for l in open(heaps, encoding='utf-8').read().split('\n') if not l.startswith(('short', 'apart', 'end'))]
    if looks: lines = ['looks %d torn 0 seconds %d' % (looks, looks) if l.startswith('looks ') else l for l in lines]
    head = ['apart 2802'] + (['short %d look 40' % (mapped_mb << 20)] if mapped_mb else [])
    at = next(k for k, l in enumerate(lines) if l.startswith('#'))
    open(path, 'w', encoding='utf-8').write('\n'.join(lines[:at] + head + lines[at:]))
    return path


def expected(path, told):
    cur = heapdef.table(RAW)
    new, new_told = fit.fit(cur, cur, told, [path], say=lambda s: None, take='needed')
    return heapdef.packed(heapdef.with_sizes(RAW, dict((n, kb) for n, kb in new.items() if kb and kb > 0))), new_told


class Card:
    def __init__(self, name, table=STEP1, told=7654):
        self.root = os.path.join(work, name)
        shutil.rmtree(self.root, ignore_errors=True)
        self.game, self.mods = os.path.join(self.root, 'game'), os.path.join(self.root, 'mods')
        os.makedirs(self.game)
        os.makedirs(self.mods)
        self.table_path = os.path.join(self.mods, 'System/HeapSize', NAME)
        if table:
            os.makedirs(os.path.dirname(self.table_path))
            open(self.table_path, 'wb').write(table)
        if told: open(os.path.join(self.game, 'told'), 'w').write(str(told))
        self.name = name
    def run(self, measured, *more):
        env = dict(os.environ, NX2_FOLDER=self.game, NX2_GAME_TABLE=os.path.join(TOP, 'oot-heapdef/step1', NAME))
        out = subprocess.run([prog, 'run', self.mods, measured] + [str(m) for m in more], env=env, capture_output=True, text=True)
        self.said = out.stdout + out.stderr
        if out.returncode: fails.append('%s: the program ended with %d: %s' % (self.name, out.returncode, self.said[-300:]))
        return self.said
    def table(self): return open(self.table_path, 'rb').read() if os.path.exists(self.table_path) else None
    def told(self):
        p = os.path.join(self.game, 'told')
        return int(open(p).read()) if os.path.exists(p) else None
    def state(self):
        p = os.path.join(self.game, 'fit-state.txt')
        if not os.path.exists(p): return None
        return dict(l.split(' ', 1) for l in open(p).read().split('\n')[1:] if ' ' in l)
    def has(self, f): return os.path.exists(os.path.join(self.game, f))


def check(card, what, ok):
    print('  %-4s %s' % ('ok' if ok else 'FAIL', what))
    if not ok:
        fails.append('%s: %s' % (card.name, what))
        print('      ' + card.said.replace('\n', '\n      ')[-900:])


short = measurement(os.path.join(work, 'short.txt'), 1336)            # (short of more than the heaps can lose: all is taken)
part = measurement(os.path.join(work, 'part.txt'), 2400)              # (short of 466 MB: a part)
fine = measurement(os.path.join(work, 'fine.txt'), 0, looks=150)      # (never refused)
want_all, told_all = expected(short, 7654)
want_part, told_part = expected(part, 7654)
assert want_all != want_part != STEP1 and told_part > told_all

print('A. a run that ran short and ended itself; the next start fits; that run holds; the one after changes nothing')
c = Card('A')
c.run(part, 'died')
check(c, 'the first run leaves a table for the next start, and changes nothing yet', c.has('fit-next.txt') and c.has('fit-next.zs') and c.table() == STEP1 and c.told() == 7654 and c.state() is None)
c.run(fine)
check(c, 'the second start puts fit.py\'s table in place, byte for byte, and its figure', c.table() == want_part and c.told() == told_part)
check(c, 'the table before is kept', open(os.path.join(c.game, 'fit-before.zs'), 'rb').read() == STEP1 and c.state()['told-before'] == '7654')
check(c, 'the run went on past the measured one: held', c.state()['status'] == 'held' and not c.has('fit-next.txt') and not c.has('fit-died'))
c.run(fine)
check(c, 'the third start leaves all as it is', c.table() == want_part and c.told() == told_part and c.state()['status'] == 'held' and c.state()['applied'] == '1')

print('B. the fitted table ends the game at its start: the next start takes it back, and fits no more')
c = Card('B')
c.run(short, 'died')
c.run(fine, 'upto', 8, 'died')
check(c, 'put in place, on trial, and the early end is written down', c.table() == want_all and c.told() == told_all and c.state()['status'] == 'trying' and c.has('fit-died'))
c.run(short, 'died')
check(c, 'the next start puts the table and the figure before back', c.table() == STEP1 and c.told() == 7654 and c.state()['status'] == 'reverted' and not c.has('fit-died'))
c.run(short, 'died')
check(c, 'and what later runs leave is not put in place', c.table() == STEP1 and c.told() == 7654 and c.state()['status'] == 'reverted')
os.remove(os.path.join(c.game, 'fit-state.txt'))
c.run(fine)
check(c, 'until fit-state.txt is deleted: then the table the last run left is', c.table() == want_all and c.told() == told_all and c.state()['status'] == 'held')

print('C. three starts with the fitted table that are closed early, without the game ending itself')
c = Card('C')
c.run(short, 'died')
c.run(fine, 'upto', 30)
check(c, 'on trial after the first', c.table() == want_all and c.state()['status'] == 'trying' and c.state()['tries'] == '0')
c.run(fine, 'upto', 30)
check(c, 'on trial after the second', c.table() == want_all and c.state()['status'] == 'trying' and c.state()['tries'] == '1')
c.run(fine, 'upto', 30)
check(c, 'on trial after the third', c.table() == want_all and c.state()['status'] == 'trying' and c.state()['tries'] == '2')
c.run(fine, 'upto', 30)
check(c, 'the fourth start takes it back', c.table() == STEP1 and c.told() == 7654 and c.state()['status'] == 'reverted')

print('C2. closed early once, then a run that goes on: held')
c = Card('C2')
c.run(short, 'died')
c.run(fine, 'upto', 30)
c.run(fine)
check(c, 'held at the second run with it', c.table() == want_all and c.state()['status'] == 'held')

print('D. the figure told is changed by hand between the runs: what the run left is not used')
c = Card('D')
c.run(short, 'died')
open(os.path.join(c.game, 'told'), 'w').write('7600')
c.run(fine)
check(c, 'nothing put in place, nothing left over', c.table() == STEP1 and c.told() == 7600 and c.state() is None and not c.has('fit-next.txt') and not c.has('fit-next.zs'))
c = Card('D2')
c.run(short, 'died')
open(c.table_path, 'wb').write(want_part)
c.run(fine)
check(c, 'the same for another table in the mods folder', c.table() == want_part and c.told() == 7654 and c.state() is None)
c = Card('D3')
c.run(short, 'died')
z = open(os.path.join(c.game, 'fit-next.zs'), 'rb').read()
open(os.path.join(c.game, 'fit-next.zs'), 'wb').write(z[:-7])
c.run(fine)
check(c, 'and for a table that was cut off as it was written', c.table() == STEP1 and c.told() == 7654 and c.state() is None)

print('E. no table in the mods folder and no figure by hand: the game\'s own table, fitted; then taken back')
c = Card('E', table=None, told=None)
c.run(short, 'died')
check(c, 'a table for the next start', c.has('fit-next.txt') and c.table() is None and c.told() is None)
want_e, told_e = expected(short, 6600)
c.run(fine, 'upto', 5, 'died')
check(c, 'put in place in a folder made for it, with a figure', c.table() == want_e and c.told() == told_e and c.state()['table-before'] == '0' and c.state()['told-before'] == '0')
c.run(fine)
check(c, 'taken back: no table in the mods folder, no figure', c.table() is None and c.told() is None and c.state()['status'] == 'reverted')

print('F. <folder>/nofit')
c = Card('F')
c.run(short, 'died')
open(os.path.join(c.game, 'nofit'), 'w').close()
c.run(fine)
check(c, 'nothing is put in place', c.table() == STEP1 and c.told() == 7654 and c.state() is None)

print('G. a run that never ran short leaves nothing')
c = Card('G')
c.run(fine, 'died')
check(c, 'no table for the next start', not c.has('fit-next.txt') and not c.has('fit-next.zs'))

print('H. a second fit on a table that held; it ends the game early, and the table that held comes back')
long_short = measurement(os.path.join(work, 'long.txt'), 2400, looks=150)
c = Card('H')
c.run(part, 'died')
c.run(long_short, 'died')
check(c, 'the fitted table held, and the run left another for the next start', c.state()['status'] == 'held' and c.table() == want_part and c.has('fit-next.txt') and not c.has('fit-died'))
c.run(fine, 'upto', 9, 'died')
second = c.table()
check(c, 'the second is put in place over the first, which is kept', second not in (want_part, STEP1, None) and c.told() < told_part and c.state()['applied'] == '2' and
      open(os.path.join(c.game, 'fit-before.zs'), 'rb').read() == want_part and c.state()['told-before'] == str(told_part) and c.state()['status'] == 'trying')
c.run(fine)
check(c, 'taken back to the table that held, not to the first one', c.table() == want_part and c.told() == told_part and c.state()['status'] == 'reverted')

print('I. the fitted table\'s run ends itself early, but after a refused mapping: short as before, not the table\'s fault')
c = Card('I')
c.run(part, 'died')
c.run(short, 'upto', 30, 'died')
check(c, 'the table stays (held), and the run leaves one for the next start', c.table() == want_part and c.told() == told_part and c.state()['status'] == 'held' and not c.has('fit-died') and c.has('fit-next.txt'))
c.run(fine)
check(c, 'which is put in place', c.table() not in (want_part, STEP1) and c.told() < told_part and c.state()['applied'] == '2')

print('J. a table put there by hand while a fitted one is on trial')
c = Card('J')
c.run(short, 'died')
c.run(fine, 'upto', 8, 'died')
open(c.table_path, 'wb').write(want_part)
open(os.path.join(c.game, 'told'), 'w').write(str(told_part))
c.run(fine)
check(c, 'stays: nothing is taken back over it, and the trial is forgotten', c.table() == want_part and c.told() == told_part and c.state() is None and not c.has('fit-died'))

print()
print('ALL AS EXPECTED' if not fails else '%d NOT AS EXPECTED:\n  %s' % (len(fails), '\n  '.join(fails)))
sys.exit(1 if fails else 0)
