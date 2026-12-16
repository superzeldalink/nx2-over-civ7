"""texmip.py: Ocarina of Time's textures (romfs/Tex/*.bntx.zs) without their largest mip level: a quarter of the memory each.

  python3 -I texmip.py survey <nup> [n]                  n textures at random (400): what would be done, what it saves, the checks
  python3 -I texmip.py build <nup> <out dir> [--min 512] [--jobs 16] [--only <regex>]
                                                         <out dir>/Tex/<name>.bntx.zs for each texture made smaller; a list beside

A texture's levels are laid in the GPU's block-linear form, one after another (BNTX 4.1.1, platform "Ounc"). Level 1 of a W x H
texture is laid exactly as level 0 of a W/2 x H/2 texture would be (the block height of each level is the base's, made smaller
for small levels: min(base, what the level's height asks for)), so the smaller texture is the old one's bytes from level 1 on,
unchanged; only the texture's description (size, levels, the block height, the levels' places) and the file's tables of where
things are change. A texture is changed only when this model gives back its own table of levels and its size exactly; every
other texture and file is left as it is. Only plain 2D textures (one layer, one sample, block-linear) are changed.

Game files are data here: nothing of them is run. Run with python3 -I.
"""
import os, re, sys, struct, random, collections, multiprocessing, json, site
sys.path.append(site.getusersitepackages())   # (-I leaves the user's packages out: zstandard is there)
import zstandard

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
import nup, nx2fit, zs

# format >> 8: bytes of a block, block width, block height
FMT = {0x02: (1, 1, 1), 0x07: (2, 1, 1), 0x09: (2, 1, 1), 0x0a: (2, 1, 1), 0x0b: (4, 1, 1), 0x0c: (4, 1, 1), 0x0e: (4, 1, 1),
       0x0f: (4, 1, 1), 0x1a: (8, 4, 4), 0x1b: (16, 4, 4), 0x1c: (16, 4, 4), 0x1d: (8, 4, 4), 0x1e: (16, 4, 4),
       0x1f: (16, 4, 4), 0x20: (16, 4, 4)}
for k, (bw, bh) in {0x2d: (4, 4), 0x2e: (5, 4), 0x2f: (5, 5), 0x30: (6, 5), 0x31: (6, 6), 0x32: (8, 5), 0x33: (8, 6),
                    0x34: (8, 8), 0x35: (10, 5), 0x36: (10, 6), 0x37: (10, 8), 0x38: (10, 10), 0x39: (12, 10),
                    0x3a: (12, 12)}.items():
    FMT[k] = (16, bw, bh)


def cdiv(a, b): return (a + b - 1) // b
def align(a, b): return cdiv(a, b) * b
def u16(d, o): return struct.unpack_from('<H', d, o)[0]
def u32(d, o): return struct.unpack_from('<I', d, o)[0]
def u64(d, o): return struct.unpack_from('<Q', d, o)[0]


def level_bhl(fmt, h, l, bhl):
    bh = FMT[fmt >> 8][2]
    rows = cdiv(max(1, h >> l), bh)
    while bhl > 0 and cdiv(rows, 8) <= (1 << (bhl - 1)): bhl -= 1
    return bhl


def levels(fmt, w, h, mips, bhl):
    """the byte sizes of a 2D texture's levels, block-linear"""
    bpb, bw, bh = FMT[fmt >> 8]
    out = []
    for l in range(mips):
        cols, rows = cdiv(max(1, w >> l), bw), cdiv(max(1, h >> l), bh)
        out.append(align(cols * bpb, 64) * align(rows, 8 << level_bhl(fmt, h, l, bhl)))
    return out


def parse(d):
    if d[:4] != b'BNTX' or d[0x20:0x24] != b'Ounc': raise ValueError('not a BNTX of the Ounce platform')
    count, info, brtd = u32(d, 0x24), u64(d, 0x28), u64(d, 0x30)
    if d[brtd:brtd + 4] != b'BRTD': raise ValueError('no BRTD')
    texs = []
    for i in range(count):
        o = u64(d, info + 8 * i)
        if d[o:o + 4] != b'BRTI': raise ValueError('no BRTI')
        t = dict(at=o, dim=d[o + 0x11], tile=u16(d, o + 0x12), mips=u16(d, o + 0x16), samples=u32(d, o + 0x18),
                 fmt=u32(d, o + 0x1c), w=u32(d, o + 0x24), h=u32(d, o + 0x28), depth=u32(d, o + 0x2c),
                 layers=u32(d, o + 0x30), bhl=u32(d, o + 0x34), lay2=u32(d, o + 0x38), size=u32(d, o + 0x50),
                 alignment=u32(d, o + 0x54), tdim=u32(d, o + 0x5c), mipat=u64(d, o + 0x70))
        t['offs'] = [u64(d, t['mipat'] + 8 * k) for k in range(t['mips'])]
        texs.append(t)
    return count, brtd, texs


def plain(t):
    return (t['dim'] == 2 and t['tdim'] == 1 and t['layers'] == 1 and t['depth'] == 1 and t['samples'] == 1
            and t['tile'] == 0 and (t['fmt'] >> 8) in FMT and t['mips'] >= 2)


def model_ok(t):
    """the model gives back the texture's own levels and size"""
    if not ((t['fmt'] >> 8) in FMT and t['layers'] == 1 and t['depth'] == 1): return False
    sizes = levels(t['fmt'], t['w'], t['h'], t['mips'], t['bhl'])
    at = t['offs'][0]
    for k, s in enumerate(sizes):
        if t['offs'][k] != at: return False
        at += s
    return sum(sizes) == t['size']


def baked_light(d, brtd, o):
    """a scene's baked light (RBake_...): left whole, as texhalf.c leaves it"""
    at = u64(d, o + 0x60)
    return at < brtd and brtd - at >= 8 and u16(d, at) >= 6 and d[at + 2:at + 8] == b'RBake_'


def smaller(d, min_side, two=0):
    """the file with each plain texture of both sides >= min_side made a level smaller (two levels: both sides >= two, when
    two is given); None when nothing is changed.
    Returns (bytes, [(name, w, h, old size, new size)], reason when None)"""
    count, brtd, texs = parse(d)
    rlt, fsize = u32(d, 0x18), u32(d, 0x1c)
    if fsize != len(d) or d[rlt:rlt + 4] != b'_RLT': return None, [], 'header'
    data0 = brtd + 0x10
    # the textures' data one after another from data0, each on its alignment, the end on 4 KB: checked against the file
    order = sorted(texs, key=lambda t: t['offs'][0])
    at = data0
    for t in order:
        if not model_ok(t): return None, [], 'model'
        if t['alignment'] > 0x200 or align(at, max(1, t['alignment'])) != t['offs'][0]: return None, [], 'places'
        at = t['offs'][0] + t['size']
    # (the relocation table follows the data on 4 KB; in files that say a smaller alignment of their own, on that)
    end_align = 0x1000
    if align(at, end_align) != rlt:
        if not 9 <= d[0x0e] <= 11: return None, [], 'end'
        end_align = 1 << d[0x0e]
    if align(at, end_align) != rlt or brtd + u64(d, brtd + 8) != rlt: return None, [], 'end'
    if u32(d, rlt + 4) != rlt or u32(d, rlt + 8) != 2 or u32(d, rlt + 0x10 + 0x18 + 8) != brtd: return None, [], 'rlt'
    out = bytearray(d[:data0])
    data = bytearray()
    done = []
    for t in order:
        chain = d[t['offs'][0]:t['offs'][0] + t['size']]
        # something above the low byte of the layout word (Mario Kart World's terrain map tiles): left whole
        cut = (plain(t) and t['w'] >= min_side and t['h'] >= min_side and not baked_light(d, brtd, t['at'])
               and not (t['bhl'] >> 8))
        pos = len(data)
        pos = align(data0 + pos, max(1, t['alignment'])) - data0
        data += b'\0' * (pos - len(data))
        o = t['at']
        if cut:
            n = 2 if two and t['mips'] >= 3 and t['w'] >= two and t['h'] >= two else 1   # (the levels it loses)
            first = sum(levels(t['fmt'], t['w'], t['h'], n, t['bhl']))
            chain = chain[first:]
            w, h, mips = max(1, t['w'] >> n), max(1, t['h'] >> n), t['mips'] - n
            bhl = level_bhl(t['fmt'], t['h'], n, t['bhl'])
            sizes = levels(t['fmt'], w, h, mips, bhl)
            assert sum(sizes) == len(chain), 'the smaller chain is not what the model says'
            struct.pack_into('<H', out, o + 0x16, mips)
            struct.pack_into('<III', out, o + 0x24, w, h, 1)
            struct.pack_into('<I', out, o + 0x34, bhl)
            struct.pack_into('<I', out, o + 0x50, len(chain))
            offs, a = [], data0 + pos
            for s in sizes: offs.append(a); a += s
            for k in range(t['mips']):
                struct.pack_into('<Q', out, t['mipat'] + 8 * k, offs[k] if k < mips else 0)
            name_at = u64(d, o + 0x60)
            name = d[name_at + 2:name_at + 2 + u16(d, name_at)].decode('utf-8', 'replace')
            done.append((name, t['w'], t['h'], t['size'], len(chain)))
        else:
            for k in range(t['mips']):
                struct.pack_into('<Q', out, t['mipat'] + 8 * k, t['offs'][k] - t['offs'][0] + data0 + pos)
        data += chain
    if not done: return None, [], 'nothing'
    new_rlt = align(data0 + len(data), end_align)
    data += b'\0' * (new_rlt - data0 - len(data))
    out += data
    tail = bytearray(d[rlt:])
    struct.pack_into('<I', tail, 4, new_rlt)
    struct.pack_into('<I', tail, 0x10 + 0x18 + 0xc, new_rlt - brtd)   # section 1 (BRTD on): its size
    out += tail
    struct.pack_into('<Q', out, brtd + 8, new_rlt - brtd)
    struct.pack_into('<I', out, 0x18, new_rlt)
    struct.pack_into('<I', out, 0x1c, len(out))
    return bytes(out), done, None


# ---------------------------------------------------------------- the game's package
_state = {}


def _open(nupf):
    if _state.get('pid') != os.getpid():   # (each process its own file: a file shared over fork shares its place too)
        _state.clear(); _state['pid'] = os.getpid()
        f = open(nupf, 'rb'); toc = nup.parse(f); paths = nx2fit.files_of(toc)
        dicts = zs.dictionaries(raw(f, toc, paths['romfs/Pack/ZsDic.pack.zs']))
        _state.update(f=f, toc=toc, paths=paths, dicts=dicts, cdicts={k: zstandard.ZstdCompressionDict(v) for k, v in dicts.items()})
    return _state


def raw(f, toc, where):
    fl = toc[3][where[1]]
    f.seek(fl['at']); data = f.read(fl['kept'])
    if fl['codec'] == 1: data = zstandard.ZstdDecompressor().decompressobj().decompress(data)
    elif fl['codec'] != 0: raise ValueError('codec %d' % fl['codec'])
    return data


def unzs(st, data):
    want = zs.frame_dict_id(data)
    dctx = zstandard.ZstdDecompressor(dict_data=st['cdicts'][want]) if want else zstandard.ZstdDecompressor()
    return dctx.decompressobj().decompress(data), want


def window_log(data):
    """the window a zstd frame asks for (log2), or the content size's when it is one segment"""
    fhd = data[4]
    if fhd & 0x20: return None
    wd = data[5]
    return 10 + (wd >> 3)


def rezs(st, plain_bytes, want, like):
    flags = dict(write_content_size=1, write_dict_id=1)
    params = zstandard.ZstdCompressionParameters.from_level(15, source_size=len(plain_bytes), **flags)
    wl = window_log(like)
    if wl and params.window_log > wl:
        params = zstandard.ZstdCompressionParameters.from_level(15, source_size=len(plain_bytes), window_log=wl, **flags)
    cctx = zstandard.ZstdCompressor(compression_params=params, dict_data=st['cdicts'][want] if want else None)
    out = cctx.compress(plain_bytes)
    dctx = zstandard.ZstdDecompressor(dict_data=st['cdicts'][want]) if want else zstandard.ZstdDecompressor()
    assert dctx.decompressobj().decompress(out) == plain_bytes
    return out


def tex_paths(st, only=None):
    rx = re.compile(only) if only else None
    return sorted(p for p in st['paths'] if p.startswith('romfs/Tex/') and p.endswith('.bntx.zs') and (not rx or rx.search(p)))


def survey(nupf, n):
    st = _open(nupf)
    ps = tex_paths(st)
    random.seed(1)
    pick = random.sample(ps, min(n, len(ps)))
    why = collections.Counter(); fmts = collections.Counter(); lay2 = collections.Counter(); bhl_default = collections.Counter()
    tot = 0; save = {256: 0, 512: 0, 1024: 0}; ntex = 0; multi = 0; wl = collections.Counter()
    for p in pick:
        z = raw(st['f'], st['toc'], st['paths'][p]); d, want = unzs(st, z)
        wl[(want, window_log(z))] += 1
        count, brtd, texs = parse(d)
        multi += count > 1
        for t in texs:
            ntex += 1; tot += t['size']; fmts[hex(t['fmt'])] += t['size']; lay2[hex(t['lay2'])] += 1
            if plain(t):
                bh = FMT[t['fmt'] >> 8][2]
                bhl_default[(t['bhl'], level_bhl(t['fmt'], t['h'], 0, 5), level_bhl(t['fmt'], t['h'], 0, 4))] += 1
                if model_ok(t):
                    first = levels(t['fmt'], t['w'], t['h'], 1, t['bhl'])[0]
                    for m in save:
                        if t['w'] >= m and t['h'] >= m: save[m] += first
        for m in (512,):
            out, done, reason = smaller(d, m)
            why[reason or 'changed'] += 1
            if out:
                c2, b2, t2 = parse(out)
                for t in t2: assert model_ok(t), 'a changed texture does not pass its own check'
    MB = 1 << 20
    print('%d files (%d textures, %d files with more than one): %.1f MB of texture memory' % (len(pick), ntex, multi, tot / MB))
    for m, s in save.items(): print('  without level 0 of the plain ones of both sides >= %4d: %.1f MB less (%.0f%%)' % (m, s / MB, 100 * s / tot))
    print('files at 512:', dict(why))
    print('formats (by memory):', [(k, round(v / MB, 1)) for k, v in fmts.most_common(8)])
    print('layout word 2:', lay2.most_common(6))
    print('(stored, default from 32, default from 16) block heights:', bhl_default.most_common(6))
    print('(dictionary, window log):', wl.most_common(5))
    print('all textures: %d files' % len(ps))


def _work(args):
    nupf, p, out_dir, min_side = args
    st = _open(nupf)
    z = raw(st['f'], st['toc'], st['paths'][p]); d, want = unzs(st, z)
    try:
        out, done, reason = smaller(d, min_side)
    except Exception as e:
        return p, None, 'error: %s' % e, len(d), 0
    if not out: return p, None, reason, len(d), 0
    zz = rezs(st, out, want, z)
    rel = p[len('romfs/'):]
    dst = os.path.join(out_dir, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(zz)
    return p, done, None, len(d), len(out)


def build(nupf, out_dir, min_side, jobs, only):
    st = _open(nupf)
    ps = tex_paths(st, only)
    MB = 1 << 20
    why = collections.Counter(); before = after = 0; mem_before = mem_after = 0; rows = []
    with multiprocessing.Pool(jobs) as pool:
        for k, (p, done, reason, n0, n1) in enumerate(pool.imap_unordered(_work, [(nupf, p, out_dir, min_side) for p in ps], 8)):
            why[reason or 'changed'] += 1
            if done:
                before += n0; after += n1
                for name, w, h, s0, s1 in done:
                    mem_before += s0; mem_after += s1; rows.append((p, name, w, h, s0, s1))
            if k % 2000 == 0: print('  %d of %d' % (k, len(ps)), flush=True)
    rows.sort()
    with open(os.path.join(os.path.dirname(os.path.abspath(out_dir)), os.path.basename(os.path.abspath(out_dir)) + '-list.tsv'), 'w') as f:   # (beside the folder, not in it)
        f.write('# file\ttexture\twidth\theight\tbytes before\tbytes after\n')
        for r in rows: f.write('\t'.join(str(x) for x in r) + '\n')
    print('%d texture files: %s' % (len(ps), dict(why)))
    print('changed: %d textures, their memory %.1f MB -> %.1f MB; files %.1f MB -> %.1f MB unpacked' % (
        len(rows), mem_before / MB, mem_after / MB, before / MB, after / MB))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'survey': survey(a[1], int(a[2]) if len(a) > 2 else 400)
    elif a[0] == 'build':
        opts = dict(min=512, jobs=16, only=None)
        rest = a[3:]
        while rest:
            k = rest.pop(0)[2:]; opts[k] = rest.pop(0)
        build(a[1], a[2], int(opts['min']), int(opts['jobs']), opts['only'])
