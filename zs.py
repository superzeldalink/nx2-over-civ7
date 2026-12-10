"""Zstandard files of a game (.zs), with the game's own dictionaries (romfs/Pack/ZsDic.pack.zs, a SARC of .zsdic files).
The zstd program does the unpacking; a frame that names a dictionary is given the one with that number."""
import os, struct, subprocess, tempfile


def frame_dict_id(data):
    if data[:4] != b'\x28\xb5\x2f\xfd': raise ValueError('not a Zstandard frame')
    d = data[4]
    at = 5 + (0 if d & 0x20 else 1)
    n = (0, 1, 2, 4)[d & 3]
    return int.from_bytes(data[at:at + n], 'little') if n else 0


def sarc(data):
    """name -> bytes of a SARC archive"""
    assert data[:4] == b'SARC', 'not a SARC'
    bom = data[6:8]
    e = '<' if bom == b'\xff\xfe' else '>'
    header, = struct.unpack_from(e + 'H', data, 4)
    data_at, = struct.unpack_from(e + 'I', data, 12)
    assert data[header:header + 4] == b'SFAT'
    fat_header, count = struct.unpack_from(e + 'HH', data, header + 4)
    nodes = header + fat_header
    names = nodes + 16 * count
    assert data[names:names + 4] == b'SFNT'
    names += struct.unpack_from(e + 'H', data, names + 4)[0]
    out = {}
    for k in range(count):
        _, attr, start, end = struct.unpack_from(e + '4I', data, nodes + 16 * k)
        name = '%d' % k
        if attr >> 24:
            at = names + (attr & 0xFFFFFF) * 4
            name = data[at:data.index(b'\0', at)].decode()
        out[name] = data[data_at + start:data_at + end]
    return out


def unpack(data, dicts=None):
    """the bytes a .zs file stands for; `dicts` is number -> dictionary bytes"""
    want = frame_dict_id(data)
    with tempfile.TemporaryDirectory() as tmp:
        args = ['zstd', '-d', '-c']
        if want:
            if not dicts or want not in dicts: raise ValueError('the frame needs dictionary %d, which the game\'s ZsDic.pack does not have' % want)
            path = os.path.join(tmp, 'dict')
            open(path, 'wb').write(dicts[want])
            args += ['-D', path]
        return subprocess.run(args, input=data, capture_output=True, check=True).stdout


def dictionaries(pack_zs):
    """number -> dictionary bytes, from the bytes of Pack/ZsDic.pack.zs"""
    out = {}
    for name, body in sarc(unpack(pack_zs)).items():
        if body[:4] == b'\x37\xa4\x30\xec': out[struct.unpack_from('<I', body, 4)[0]] = body
    return out
