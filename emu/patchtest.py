"""patchtest.py <fittest program> <work folder>: the loader's trial of changes to a game's code (fit.c, nx2_patch_*) over several starts,
on the PC. Each start is a run of the program (fittest.c patch), as on the console each is a new process."""
import os, shutil, subprocess, sys

prog, work = sys.argv[1:3]
fails = []


class Card:
    def __init__(self, name, trial=True):
        self.game = os.path.join(work, name)
        shutil.rmtree(self.game, ignore_errors=True)
        os.makedirs(self.game)
        if trial: open(os.path.join(self.game, 'patch-trial'), 'w').write('0\n')
        self.name = name
    def start(self, seconds, *more):
        out = subprocess.run([prog, 'patch', str(seconds)] + list(more), env=dict(os.environ, NX2_FOLDER=self.game), capture_output=True, text=True)
        if out.returncode: fails.append('%s: the program ended with %d' % (self.name, out.returncode))
        self.said = out.stdout
        return next((l for l in out.stdout.split('\n') if l.startswith('folder ')), '')   # (the loader's own lines are printed too)
    def has(self, name): return os.path.exists(os.path.join(self.game, name))
    def files(self): return sorted(os.listdir(self.game))


def want(card, what, got, expected):
    if got != expected: fails.append('%s: %s is %r, not %r (files %s)\n%s' % (card.name, what, got, expected, card.files(), card.said))


c = Card('no trial', trial=False)
want(c, 'folder', c.start(5, 'died'), 'folder exefs_patches')
want(c, 'files', c.files(), [])
want(c, 'folder again', c.start(200), 'folder exefs_patches')

c = Card('held')
want(c, 'folder', c.start(120), 'folder exefs_patches')
want(c, 'files', c.files(), [])
want(c, 'folder after', c.start(3, 'died'), 'folder exefs_patches')
want(c, 'files after', c.files(), [])

c = Card('died at its start')
want(c, 'folder', c.start(12, 'died'), 'folder exefs_patches')
want(c, 'files', c.files(), ['patch-died', 'patch-trial'])
want(c, 'folder at the next start', c.start(300), 'folder exefs_patches-fallback')
want(c, 'files then', c.files(), ['notice.txt', 'patch-off'])
want(c, 'folder later', c.start(300, 'died'), 'folder exefs_patches-fallback')
want(c, 'files later', c.files(), ['notice.txt', 'patch-off'])
os.remove(os.path.join(c.game, 'patch-off'))
want(c, 'folder with patch-off deleted', c.start(10, 'died'), 'folder exefs_patches')

c = Card('died short of memory')
want(c, 'folder', c.start(40, 'died', 'short'), 'folder exefs_patches')
want(c, 'files', c.files(), ['patch-trial'])
want(c, 'folder at the next start', c.start(95), 'folder exefs_patches')
want(c, 'files then', c.files(), [])

c = Card('closed three times before 90 seconds')
for k in range(3):
    want(c, 'folder at start %d' % (k + 1), c.start(30), 'folder exefs_patches')
    want(c, 'files after start %d' % (k + 1), c.files(), ['patch-trial'])
want(c, 'folder at the fourth start', c.start(30), 'folder exefs_patches-fallback')
want(c, 'files then', c.files(), ['notice.txt', 'patch-off'])

c = Card('closed twice, then ran')
c.start(30); c.start(30)
want(c, 'folder at the third start', c.start(91), 'folder exefs_patches')
want(c, 'files then', c.files(), [])

c = Card('died after it had held')
want(c, 'folder', c.start(400, 'died'), 'folder exefs_patches')
want(c, 'files', c.files(), [])

for f in fails: print('WRONG: ' + f)
print('patch trial: %s' % ('ALL AS EXPECTED' if not fails else '%d wrong' % len(fails)))
sys.exit(1 if fails else 0)
