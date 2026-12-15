"""The loader's own rules (fit.c: nx2_own_patches, own_table, the notice, the patch folder's sum), run on the PC through fittest and
held against what prepare.py makes for the same games.

  python3 -I owntest.py <fittest> <work folder> [--root <folder with nx2-fit, sd, games>]

Reads the games' code from cache (prepare.py's copies) and, for the first table, a game's own table from its NUP.
Nothing of a game is run. Prints one line per check and "own rules: ALL AS EXPECTED", or what differed (exit 1)."""
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import heapdef  # noqa: E402
import prepare  # noqa: E402
import zs  # noqa: E402

SILKSONG, TOTK, OOT = '040013c00e930000', '0400f2c0115b6001', '0400486024dec000'
bad = []


def check(what, ok, more=''):
    print('%-4s %s%s' % ('ok' if ok else 'BAD', what, (': ' + more) if more and not ok else ''))
    if not ok: bad.append(what)


def run(fittest, folder, *args):
    env = dict(os.environ, NX2_FOLDER=folder)
    r = subprocess.run([fittest, *args], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.stdout.decode('utf-8', 'replace')


def tree(folder):
    out = {}
    for base, _, files in os.walk(folder):
        for f in files:
            p = os.path.join(base, f)
            out[os.path.relpath(p, folder).replace(os.sep, '/')] = open(p, 'rb').read()
    return out


def fresh(work, name):
    p = os.path.join(work, name)
    shutil.rmtree(p, ignore_errors=True)
    os.makedirs(p)
    return p


def main():
    a = sys.argv[1:]
    tools = os.path.dirname(HERE)
    root = os.path.dirname(tools) if os.path.basename(tools) == 'nx2-fit' else tools  # the workspace: the folder above , or the tools' own folder at the root of a clone of nx2-over-civ7
    if '--root' in a:
        root = a[a.index('--root') + 1]
        del a[a.index('--root'):a.index('--root') + 2]
    fittest, work = os.path.abspath(a[0]), os.path.abspath(a[1])
    cache, sd = os.path.join(tools, 'cache'), os.path.join(root, 'sd', 'nx2-flow')
    os.makedirs(work, exist_ok=True)

    # ---- a Unity game's sound and movies: the files prepare.py made, to the byte
    note = json.load(open(os.path.join(cache, SILKSONG, 'main.json')))
    image, build, text = os.path.join(cache, SILKSONG, 'main.img'), note['build'], '%x' % note['text']
    staged = {k: v for k, v in tree(os.path.join(sd, SILKSONG)).items() if k.startswith('exefs_patches')}
    f = fresh(work, 'unity')
    said = run(fittest, f, 'own', image, text, build)
    made = tree(f)
    check('a Unity game: the three patch files are prepare.py\'s, to the byte', {k: v for k, v in made.items() if k.startswith('exefs_patches')} == staged and len(staged) == 3,
          '%s / %s' % (sorted(made), sorted(staged)))
    check('... on trial, taken by this start, and the user is told', made.get('patch-trial') == b'1\n' and 'folder exefs_patches\n' in said and b'by rule' in made.get('notice.txt', b''), said[-300:])
    before = tree(f)
    said = run(fittest, f, 'own', image, text, build)
    after = tree(f)
    check('... a second start writes none of them again', all(after[k] == before[k] for k in before if k.startswith('exefs_patches')) and after.get('notice.txt') == before.get('notice.txt')
          and after.get('patch-trial') == b'2\n', said[-300:])
    f = fresh(work, 'unity-noauto')
    open(os.path.join(f, 'noauto'), 'wb').close()
    run(fittest, f, 'own', image, text, build)
    check('... with <folder>/noauto nothing is made', sorted(tree(f)) == ['noauto'], str(sorted(tree(f))))
    f = fresh(work, 'unity-off')
    open(os.path.join(f, 'patch-off'), 'wb').write(b'by hand\n')
    said = run(fittest, f, 'own', image, text, build)
    check('... while changes are left out (patch-off) nothing is made', sorted(tree(f)) == ['patch-off'] and 'folder exefs_patches-fallback' in said, said[-300:])

    # ---- games the rules are not for: nothing
    for title in sorted(os.listdir(cache)):
        n = os.path.join(cache, title, 'main.json')
        if title == SILKSONG or not os.path.exists(n): continue
        note = json.load(open(n))
        f = fresh(work, 'other-' + title)
        said = run(fittest, f, 'own', os.path.join(cache, title, 'main.img'), '%x' % note['text'], note['build'])
        check('%s (not made with Unity): no change to its code is made' % title, tree(f) == {}, '%s %s' % (sorted(tree(f)), said[-200:]))

    # ---- the patch folder's sum: other changes than those left out are tried
    f = fresh(work, 'sum')
    os.makedirs(os.path.join(f, 'exefs_patches', 'a'))
    open(os.path.join(f, 'exefs_patches', 'a', 'X.ips'), 'wb').write(b'PATCH\x00\x01\x00\x00\x01\x00EOF')
    open(os.path.join(f, 'patch-trial'), 'wb').write(b'0\n')
    run(fittest, f, 'patch', '20', 'died')
    said = run(fittest, f, 'patch', '100')
    t = tree(f)
    check('changes that ended the game are left out, and what they were is kept', 'folder exefs_patches-fallback' in said and b'\nsum ' in t.get('patch-off', b'') and b'left out' in t.get('notice.txt', b''), said[-300:])
    said = run(fittest, f, 'patch', '100')
    check('... the same files stay left out', 'folder exefs_patches-fallback' in said and 'patch-off' in tree(f), said[-300:])
    open(os.path.join(f, 'exefs_patches', 'a', 'X.ips'), 'wb').write(b'PATCH\x00\x01\x00\x00\x01\x01EOF')
    said = run(fittest, f, 'patch', '100')
    t = tree(f)
    check('... other files put there are tried, and held after 90 s', 'folder exefs_patches\n' in said and 'patch-off' not in t and 'patch-trial' not in t and b'tried again' in t.get('notice.txt', b''), said[-300:])

    # ---- the first table, by rule: TotK's is prepare.py's, to the byte
    nups = {}
    for p in sorted(glob.glob(os.path.join(root, 'games', '*.nup'))):
        try:
            g = prepare.Game(p, cache)
            nups[g.title] = g
        except Exception as e:  # (a file that isn't one: not this test's to say)
            print('     (%s: %s)' % (os.path.basename(p), e))
    # The staged Tears table was made with 6192 MiB returned to the kernel and 64 MiB of slack.
    for title, told_last, less, want_told in ((TOTK, 7502, 1076, 6128), (OOT, 8992, 2802, None)):
        g = nups.get(title)
        if not g:
            check('%s: its NUP is in games/' % title, False)
            continue
        name = 'romfs/System/HeapSize/Product.Nin_Ounce_NVN2.HeapDef.byml.zs'
        dicts = zs.dictionaries(g.read('romfs/Pack/ZsDic.pack.zs')) if 'romfs/Pack/ZsDic.pack.zs' in g.paths else {}
        original = zs.unpack(g.read(name), dicts)
        if title == OOT:
            recipe = prepare.RECIPES[OOT]
            flags = recipe['files']
            check('OoT fixed profile skips heap sampling and allocation tracing',
                  recipe.get('proven') and 'trial' not in recipe and 'allocs' not in flags
                  and {'noheaps', 'nofit', 'nowait', 'texhalf', 'mic'} <= flags.keys())
        # Exercise the loader's exact-build profile, including manual opt-outs.
        info = json.load(open(os.path.join(cache, title, 'main.json')))
        image = os.path.join(cache, title, 'main.img')
        for case in ('console', 'emulator', 'version', 'build', 'manual', 'noauto', 'nofit', 'low'):
            f = fresh(work, 'profile-' + title + '-' + case)
            mods = os.path.join(f, 'mods')
            os.makedirs(mods)
            given = {'console': 6190, 'low': 6000}.get(case, 6192)
            version = '1.1.1' if title == OOT else '1.4.3'
            env = dict(os.environ, NX2_FOLDER=f, NX2_TEST_TITLE=title,
                       NX2_TEST_VERSION='0' if case == 'version' else version,
                       NX2_TEST_MEMORY='6100' if case == 'manual' else '0')
            if case in ('noauto', 'nofit'): open(os.path.join(f, case), 'wb').close()
            open(os.path.join(f, 'own.byml'), 'wb').write(original)
            run(fittest, f, 'tableis', os.path.join(f, 'own.byml'), os.path.basename(name))
            open(os.path.join(f, 'told-last'), 'wb').write(b'mb=%d\nfrom=automatic\ngiven=%d\n' % (told_last, given))
            result = subprocess.check_output([fittest, 'own', image, '%x' % info['text'],
                                              '0' if case == 'build' else info['build'], mods], env=env)
            t = tree(f)
            rel = 'mods/System/HeapSize/' + os.path.basename(name)
            if case not in ('console', 'emulator'):
                good = (b'measured oot=0 totk=0' in result and rel not in t and 'told' not in t
                        and not any(p.endswith('.ips') for p in t))
            elif title == OOT:
                expected = heapdef.packed(heapdef.with_sizes(original, recipe['table']['sizes']))
                good = (t.get(rel) == expected and t.get('told') == b'6962' and b'measured oot=1 totk=0' in result
                        and recipe['table']['told'] == 6962)
            else:
                good = (t.get(rel) == tree(os.path.join(sd, title)).get(rel) and t.get('told') == b'6128'
                        and b'measured oot=0 totk=1' in result)
            check('%s: measured profile %s' % (title, case), good)
        f = fresh(work, 'table-' + title)
        mods = os.path.join(f, 'mods')
        os.makedirs(mods)
        open(os.path.join(f, 'own.byml'), 'wb').write(original)
        base = os.path.basename(name)
        run(fittest, f, 'tableis', os.path.join(f, 'own.byml'), base)
        os.remove(os.path.join(f, 'own.byml'))
        t = tree(f)
        check('%s: a run with the game\'s own table keeps it for the rule' % title, t.get('table-own.byml') == original and t.get('table-own.txt', b'').startswith(b'table ' + base.encode()))
        said = run(fittest, f, 'start', mods)
        check('%s: nothing is made before a start has measured (no figures yet)' % title, sorted(tree(f)) == ['table-own.byml', 'table-own.txt'], said[-300:])
        open(os.path.join(f, 'told-last'), 'wb').write(b'mb=%d\nfrom=automatic\ngiven=6192\n' % told_last)
        open(os.path.join(f, 'heap-first'), 'wb').write(b'%d' % less)
        for stop, why in (('noauto', b''), ('told', b'7000'), ('nofit', b'')):
            open(os.path.join(f, stop), 'wb').write(why)
            said = run(fittest, f, 'start', mods)
            check('%s: ... nor with <folder>/%s' % (title, stop), tree(mods) == {} and 'fit-state.txt' not in tree(f), said[-300:])
            os.remove(os.path.join(f, stop))
        said = run(fittest, f, 'trial', mods, '5')
        t, m = tree(f), tree(mods)
        rel = 'System/HeapSize/' + base
        now = heapdef.table(zs.unpack(m[rel], {})) if rel in m else {}
        orig = heapdef.table(original)
        changed = {n: (orig[n][0] >> 10, now[n][0] >> 10) for n in now if now[n][0] != orig[n][0]}
        print('     %s by rule: told %s; %s' % (title, t.get('told', b'?').decode(), ', '.join('%s %d > %d MB' % (n, a, b) for n, (a, b) in changed.items())))
        if want_told:
            want = tree(os.path.join(sd, title))
            check('%s: the table put in place is prepare.py\'s, to the byte, and the figure told' % title,
                  m.get(rel) == want.get('mods/' + rel) and t.get('told') == want.get('told') == b'%d' % want_told, said[-400:])
        else:
            check('%s: a table is put in place that only makes heaps smaller' % title, changed and all(b < a for a, b in changed.values()) and int(t.get('told', b'0')) < told_last, said[-400:])
        check('%s: ... on trial, and the user is told' % title, b'status trying' in t.get('fit-state.txt', b'') and b'by rule' in t.get('notice.txt', b''), said[-300:])
        # the game runs two minutes with it, its heaps not of the kind read: held
        g2 = fresh(work, 'held-' + title)
        shutil.copytree(f, g2, dirs_exist_ok=True)
        said = run(fittest, g2, 'trial', os.path.join(g2, 'mods'), '130', 'blind')
        check('%s: ... held after two minutes of a game whose heaps can\'t be read' % title, b'status held' in tree(g2).get('fit-state.txt', b''), said[-300:])
        # the game ends itself with it: the next start takes it back
        said = run(fittest, f, 'trial', mods, '8', 'died')
        said += run(fittest, f, 'start', mods)
        t = tree(f)
        check('%s: ... taken back when the game ends itself with it, and the user is told' % title,
              tree(mods) == {} and 'told' not in t and b'status reverted' in t.get('fit-state.txt', b'') and b'taken back' in t.get('notice.txt', b''), said[-400:])
        said = run(fittest, f, 'start', mods)
        check('%s: ... and not made again after that' % title, tree(mods) == {} and 'told' not in tree(f), said[-300:])

    print('own rules: %s' % ('ALL AS EXPECTED' if not bad else '%d WRONG: %s' % (len(bad), '; '.join(bad))))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
