"""fit.py: a table of heaps (HeapDef) that fits, from what the loader measured (<folder>/heaps.txt, the loader's heaps.c).

  python3 -I fit.py <original HeapDef .byml> <table the run used .byml> <told the run used, MB> <out folder> <heaps.txt> [more ...]

heaps.txt has each heap of the game's tree: its size, where it hangs in the tree, the least its largest free block ever was at a
look (one a second), and the least the longest run of never-written pages in its free blocks ever was at a check (one a minute).
What a heap can lose is the lesser of the two (its "spare"), less a margin, and what its children lose.

  new size = size - spare + margin - what its children lose           (never more than it has)

Kept as they are: heaps the loader couldn't read (another kind), heaps it never saw, heaps measured with another size than the
table's, names that are in the tree twice, and heaps with next to no spare (a budget the game fills by itself, like the
textures', or one that wanted more: the measurement can't say how much less would do); those last still lose what their children
lose. A child's loss is passed to its parent only if the child was in the tree, under that parent, at every look: the tree as
measured counts, not the table's own parents (the table's children are not all carved from their parents: some sum to more).
A heap also keeps room for those of its children in the table that were not in the tree at every look (a heap made only when
a movie plays, say): the spare it had may be where they go. If such an entry of the table is memory taken inside its parent and
not a heap of its own, that room is kept twice; --inside <name> says so. --keep <name> leaves a heap as it is.
The told figure goes down by what the first heap's (the root's) children lose, and by the root's own spare less 48 MB (and less
the table's top heaps that were never in the tree).

Only what is missing: --take <MB> (or, by itself, when the measurement says how much the game was short of: the stretch its table
keeps apart from its heap, less what it had mapped of it when the first mapping was refused, and 64 MB). Every heap then loses
the same part of what it could lose, so that together they lose that much and no more: a heap measured in one room of the game
keeps most of what a later room may want. --all takes everything, as above.

A rule of thumb, not a proof: a look a second can miss a block taken and given back at once without being written to, and a heap
given what it used and a margin can still run short if it gets cut up differently.

nx2fit.py does this for a game's NUP, with the files in their places on the card; this is the same thing by hand."""
import collections, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heapdef

MB = 1 << 20
COLUMNS = ('at', 'depth', 'parent', 'start', 'size', 'table', 'kind', 'looks', 'gone', 'free_now', 'hole_now', 'free', 'hole', 'blocks', 'seen', 'checks',
           'fresh_now', 'fresh', 'words', 'name')
HEX = ('at', 'parent', 'start')
TEXT = ('table', 'kind', 'words', 'name')


def measured(path):
    """one heaps.txt: its head lines (word -> the rest), and its heaps as dicts"""
    rows, head = [], {}
    for line in open(path, 'rb').read().decode('utf-8', 'replace').split('\n'):
        if not line or line.startswith('#'): continue
        f = line.split('\t')
        if len(f) < len(COLUMNS):
            w = line.split()
            head[w[0]] = w[1:]
            continue
        rows.append(dict((c, v if c in TEXT else int(v, 16) if c in HEX else int(v)) for c, v in zip(COLUMNS, f)))
    if head.get('nx2-flow') != ['heaps', '2']: raise SystemExit('%s: not a heaps.txt of the kind read here (nx2-flow heaps 2)' % path)
    return head, rows


def margin(used):
    """what is left free above what a heap was seen to use of its own: a fifth of it, 2 MB at the least and 64 MB at the most"""
    return max(2 * MB, min(64 * MB, used // 5))


def needed(head):
    """what the measured run was short of, MB: None if its heaps.txt doesn't say (it never ran short, or an older loader)"""
    short, apart = head.get('short'), head.get('apart')
    if not short or not apart: return None
    return max(0, int(apart[0]) - (int(short[0]) >> 20)) + 64


def fit(orig, cur, told, files, say=print, inside=(), keep=(), take=None):
    """orig, cur: name -> (KB, parent), the game's own table and the one the measured run used. -> (name -> new KB, new told MB)
    take: MB to take in all, None for all there is, 'needed' for what the measurements say was missing (all, if none says)"""
    spare, size, state = {}, {}, {}          # by name: bytes it could lose; its measured size; why it is kept, if it is
    kids_size = collections.defaultdict(int)  # by name: its children's sizes as measured (those in the tree at the end)
    under, steady = {}, {}                   # by name: the name of the heap it hangs from; was it there at every look
    root_spare, root_name, used_files, strangers, short = None, None, 0, {}, None
    for path in files:
        head, rows = measured(path)
        looks, checks = head.get('looks', ['0', 'torn', '0', 'seconds', '?']), int(head.get('checks', ['0'])[0])
        say('%s: %d heaps, %s looks (%s of them torn), %d checks of pages, %s s; told %s' % (path, len(rows), looks[0], looks[2], checks, looks[4], head.get('game', ['?'] * 3)[2]))
        if int(looks[0]) < 5:
            say('  too few looks: not used')
            continue
        used_files += 1
        torn = int(looks[2])
        if needed(head) is not None: short = max(short or 0, needed(head))
        by_at = dict((r['at'], r) for r in rows)
        roots = [r for r in rows if not r['parent']]
        root = max(roots, key=lambda r: r['size']) if roots else None
        names = collections.Counter(r['name'] for r in rows)
        for r in rows:
            name, parent = r['name'], by_at.get(r['parent'])
            read = r['kind'] == 'exp' and r['looks'] > 0
            lose = min(r['hole'], r['fresh']) if read and r['checks'] else 0
            here = sum(c['size'] for c in rows if c['parent'] == r['at'] and not c['gone'])
            if r is root:
                root_name = name
                root_spare = lose if root_spare is None else min(root_spare, lose)
                say('  the first heap "%s": %d MB, %d MB of it its children; its largest free block was never less than %d MB, and %d MB of its free blocks were '
                    'never written to' % (name, r['size'] // MB, here // MB, r['hole'] // MB, r['fresh'] // MB))
                continue
            if name not in cur or (cur[name][0] or 0) <= 0:
                if r['size'] >= MB: strangers[name] = r['size']
                continue
            why = ('in the tree %d times' % names[name] if names[name] > 1 else
                   'another kind of heap' if not read else
                   'measured as %d KB, not the table\'s size' % (r['size'] >> 10) if abs(r['size'] - cur[name][0] * 1024) > max(0x10000, cur[name][0] * 10) else
                   'its pages were not checked (a run of under a minute)' if not r['checks'] else '')
            if name in keep: why = 'asked to be kept (--keep)'
            if why: state[name] = why
            spare[name] = min(spare.get(name, lose), lose)
            size[name] = r['size']
            kids_size[name] = max(kids_size[name], here)
            under[name] = parent['name'] if parent else '?'
            there = bool(parent) and not r['gone'] and r['seen'] + torn >= parent['seen']
            steady[name] = steady.get(name, True) and there
    if not used_files: raise SystemExit('no measurement that can be used')
    children = collections.defaultdict(list)   # (the tree as measured, by name)
    for name, parent in under.items(): children[parent].append(name)
    table_children = collections.defaultdict(list)
    for name, (kb, parent) in cur.items():
        if parent: table_children[parent].append(name)
    new, full, room = {}, set(), {}
    def lost_below(name): return sum(cur[k][0] - one(k) for k in children[name] if steady[k])   # KB
    def room_for(names, parent):
        """KB kept for the table's children of `parent` that may be made in it later: not in the tree, or not at every look"""
        return sum(one(k) for k in names if (cur[k][0] or 0) > 0 and k not in inside and (k not in under or under[k] == parent and not steady[k]))
    def one(name):
        if name in new: return new[name]
        kb = cur[name][0]
        if kb is None or kb <= 0 or name not in size or name in state:
            new[name] = kb
            return kb
        new[name] = kb   # (a tree that loops: none does, and this ends it)
        below = lost_below(name)
        own_area = size[name] - kids_size[name]
        if spare[name] < max(256 << 10, own_area // 100):
            full.add(name)
            new[name] = kb - below
            return new[name]
        used = size[name] - spare[name]
        room[name] = room_for(table_children[name], name)
        want = used + margin(max(0, used - kids_size[name])) - below * 1024 + room[name] * 1024
        least = sum(one(k) for k in children[name]) + 2048   # (never less than its children as they will be, whatever was measured)
        new[name] = min(kb, max((want + 0xFFFF >> 16) * 64, least))
        return new[name]
    for name in cur: one(name)
    lost = lost_below(root_name) // 1024 if root_name is not None else 0
    tops = room_for([n for n, (kb, parent) in cur.items() if not parent], root_name)
    root_cut = max(0, root_spare - 48 * MB - tops * 1024) // MB if root_spare is not None else 0
    if take == 'needed': take = short
    there = lost + root_cut
    if take is not None and take < there:
        # only a part: each heap loses that part of what it could lose of its own, a parent what its children lose besides
        full_new, new = new, {}
        def full_below(name): return sum(cur[k][0] - full_new[k] for k in children[name] if steady[k])
        def part(name):
            if name in new: return new[name]
            kb = cur[name][0]
            new[name] = kb
            if kb is None or kb <= 0 or name not in size or name in state: return kb
            own = kb - full_below(name) - full_new[name]
            own = max(0, own) * take // there // 64 * 64
            below = sum(kb2 - part(k) for k, kb2 in ((k, cur[k][0]) for k in children[name] if steady[k]))
            least = sum(part(k) for k in children[name]) + 2048
            new[name] = min(kb, max(kb - below - own, least))
            return new[name]
        for name in cur: part(name)
        lost = sum(cur[k][0] - new[k] for k in children[root_name] if steady[k]) // 1024
        root_cut = root_cut * take // there
        say('')
        say('of %d MB that could be taken, %d MB are (%s): each heap loses that part of what it could lose' % (
            there, take, 'what the game was short of' if take == short else 'as asked'))
    say('')
    say('%-36s %10s %10s %10s %10s' % ('heap (KB)', 'original', 'this run', 'spare', 'new'))
    def show(name, depth):
        o, c, n = orig.get(name, (None, ''))[0], cur[name][0], new[name]
        notes = []
        if name in state: notes.append(state[name] + ': kept')
        elif name in full: notes.append('next to no spare: kept' if n == c else 'next to no spare of its own')
        elif name not in size and c and c > 0: notes.append('not in the tree: kept')
        if room.get(name): notes.append('%d KB of room kept for children not there at every look' % room[name])
        if name in under:
            if under[name] != (cur[name][1] or root_name): notes.append('in the tree under %s' % under[name])
            if not steady[name]: notes.append('not there at every look: its parent keeps its room')
        say('%-36s %10s %10s %10s %10s   %s' % ('  ' * depth + name, o, c, spare[name] >> 10 if name in spare and name not in state else '', n, '; '.join(notes)))
        for k in table_children[name]: show(k, depth + 1)
    for name, (kb, parent) in cur.items():
        if not parent: show(name, 0)
    if strangers:
        say('in the tree and not in the table (1 MB and more): %s' % ', '.join('%s %d MB' % (n, b // MB) for n, b in sorted(strangers.items(), key=lambda x: -x[1])[:12]))
    new_told = told - lost - root_cut
    say('')
    say('the first heap\'s children lose %d MB; its own spare is %s MB, of which %d MB are taken (48 MB left%s)' % (
        lost, root_spare // MB if root_spare is not None else '?', root_cut, ', and %d MB for the table\'s top heaps never in the tree' % (tops // 1024) if tops else ''))
    say('told: %d MB -> %d MB' % (told, new_told))
    return new, new_told


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('original'), ap.add_argument('used'), ap.add_argument('told', type=int), ap.add_argument('out'), ap.add_argument('heaps', nargs='+')
    ap.add_argument('--inside', nargs='+', default=[]), ap.add_argument('--keep', nargs='+', default=[])
    ap.add_argument('--take', type=int), ap.add_argument('--all', action='store_true')
    a = ap.parse_args()
    original, used, told, out = a.original, a.used, a.told, a.out
    o = open(original, 'rb').read()
    new, new_told = fit(heapdef.table(o), heapdef.table(open(used, 'rb').read()), told, a.heaps, inside=a.inside, keep=a.keep,
                        take=None if a.all else a.take if a.take is not None else 'needed')
    os.makedirs(out, exist_ok=True)
    table = heapdef.with_sizes(o, dict((n, kb) for n, kb in new.items() if kb is not None and kb > 0))
    assert all(heapdef.table(table)[n][0] == new[n] for n in new), 'the table written is not the table fitted'
    open(os.path.join(out, 'heapdef.byml'), 'wb').write(table)
    open(os.path.join(out, 'HeapDef.byml.zs'), 'wb').write(heapdef.packed(table))
    open(os.path.join(out, 'told'), 'w').write('%d' % new_told)
    print('written to %s: heapdef.byml, HeapDef.byml.zs (to be given the game\'s own name for it), told' % out)


if __name__ == '__main__':
    main()
