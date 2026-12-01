"""Source-preserving native editors. Unmapped sections stay byte-identical."""
import codecs
import json
import math
import struct
from pathlib import Path

from .bridge_core import InvalidAsset, SIGNATURES
from .map_data import parse_dof, parse_nvm

TEXT_EXTS = {'.txt', '.ini', '.csv', '.xml', '.lua', '.json', '.cfg'}
STRUCTURED = {'.bsr', '.bsk', '.ban', '.bmt', '.nvm', '.dof'}
TEXTURES = {'.ddj', '.dds'}
EDITABLE = STRUCTURED | TEXT_EXTS | TEXTURES | {'.bms'}


class Cursor:
    def __init__(self, raw, pos=12):
        self.raw = raw
        self.pos = pos

    def take(self, size):
        end = self.pos + size
        if size < 0 or end > len(self.raw):
            raise InvalidAsset(f'Truncated resource at byte {self.pos}')
        data = self.raw[self.pos:end]
        self.pos = end
        return data

    def number(self):
        return struct.unpack('<I', self.take(4))[0]

    def string(self):
        return self.take(self.number()).decode('cp1252', 'surrogateescape')

    def count(self, minimum):
        count = self.number()
        if count > (len(self.raw) - self.pos) // minimum:
            raise InvalidAsset('Record count exceeds remaining file size')
        return count


def header(ext, data):
    signature = SIGNATURES.get(ext, {'.bmt': b'JMXVBMT 0102', '.ddj': b'JMXVDDJ 1000', '.dds': b'DDS '}.get(ext))
    if signature and not data.startswith(signature):
        raise InvalidAsset(f'Unsupported {ext} header: {data[:12]!r}')


def fields(ext, raw):
    header(ext, raw)
    offsets = {}
    if ext in ('.dof', '.nvm'):
        (parse_dof if ext == '.dof' else parse_nvm)(raw, offsets)
        return offsets
    r = Cursor(raw)

    def field(name, fmt):
        offsets[name] = r.pos, fmt
        if fmt == 'str':
            return r.string()
        data = r.take(struct.calcsize('<' + fmt))
        return struct.unpack('<' + fmt, data)[0]

    if ext == '.bsr':
        r.take(32)
        flags = r.number()
        r.take(20)
        field('name', 'str')
        r.take(48)
        r.take(r.number())
        field('bounds_min_xzy', '3f')
        field('bounds_max_xzy', '3f')
        r.take(24)
        if r.number():
            field('collision_matrix', '16f')
        for i in range(r.count(8)):
            field(f'material[{i}].type', 'I')
            field(f'material[{i}].path', 'str')
        for i in range(r.count(4)):
            field(f'mesh[{i}].path', 'str')
            if flags & 1:
                r.take(4)
        r.take(8)
        for i in range(r.count(4)):
            field(f'animation[{i}].path', 'str')
        if r.number():
            field('skeleton.path', 'str')
    elif ext == '.bmt':
        for i in range(r.count(87)):
            prefix = f'material[{i}].'
            field(prefix + 'name', 'str')
            for c in ('diffuse', 'ambient', 'specular', 'emissive'):
                field(prefix + c, '4f')
            field(prefix + 'power', 'f')
            flags = r.number()
            field(prefix + 'texture', 'str')
            r.take(6)
            field(prefix + 'relative_to_data', 'B')
            if flags & 0x2000:
                r.take(r.number())
                r.take(4)
    elif ext == '.bsk':
        for i in range(r.count(97)):
            prefix = f'bone[{i}].'
            field(prefix + 'type', 'B')
            field(prefix + 'name', 'str')
            field(prefix + 'parent', 'str')
            for space in ('parent', 'origin', 'local'):
                field(prefix + space + '_rotation_xyzw', '4f')
                field(prefix + space + '_translation', '3f')
            for k in range(r.count(4)):
                field(prefix + f'child[{k}]', 'str')
    else:
        raise InvalidAsset(f'Unknown field layout {ext}')
    return offsets


def read_field(raw, pos, fmt):
    if fmt == 'str':
        return Cursor(raw, pos).string()
    values = struct.unpack_from('<' + fmt, raw, pos)
    values = [v if not isinstance(v, float) or math.isfinite(v) else str(v) for v in values]
    return values[0] if len(values) == 1 else values


def pack_string(value):
    data = value.encode('cp1252', 'surrogateescape')
    if '\x00' in value:
        raise InvalidAsset('Embedded null in resource name')
    return struct.pack('<I', len(data)) + data


def write_fields(ext, raw, values):
    layout = fields(ext, raw)
    if values.keys() != layout.keys():
        raise InvalidAsset('Keep field names and record counts intact')
    patches = []
    for name, (pos, fmt) in layout.items():
        original = read_field(raw, pos, fmt)
        value = values[name]
        if value == original:
            continue
        if fmt == 'str':
            size = 4 + struct.unpack_from('<I', raw, pos)[0]
            encoded = pack_string(value)
            if ext == '.dof' and len(encoded) != size:
                raise InvalidAsset('DOF paths and names must keep their original byte length')
        else:
            nums = value if isinstance(value, list) else [value]
            if any(not isinstance(x, (float, int)) or not math.isfinite(x) for x in nums):
                raise InvalidAsset(f'Expected finite numbers in {name}')
            encoded = struct.pack('<' + fmt, *nums)
            size = len(encoded)
        patches.append((pos, size, encoded))
    if ext == '.bsr' and any(size != len(buf) for _, size, buf in patches):
        for pos in range(12, 44, 4):
            offset, = struct.unpack_from('<I', raw, pos)
            if offset > len(raw):
                raise InvalidAsset('Unknown BSR section offset')
            shift = sum(len(buf)-size for start, size, buf in patches if start + size <= offset)
            if shift:
                patches.append((pos, 4, struct.pack('<I', offset + shift)))
    # One forward pass also handles editing thousands of terrain vertices.
    out = bytearray()
    previous = 0
    for pos, size, encoded in sorted(patches):
        out.extend(raw[previous:pos])
        out.extend(encoded)
        previous = pos + size
    out.extend(raw[previous:])
    return bytes(out)


def read_ban(raw):
    header('.ban', raw)
    r = Cursor(raw, 20)
    name = r.string()
    duration, fps, cyclic = struct.unpack('<3I', r.take(12))
    n = r.count(4)
    times = list(struct.unpack(f'<{n}I', r.take(4*n)))
    tracks = {}
    for _ in range(r.count(8)):
        bone = r.string()
        if bone in tracks:
            raise InvalidAsset(f'Duplicate BAN track {bone}')
        n = r.count(28)
        tracks[bone] = [list(v) for v in struct.iter_unpack('<7f', r.take(28*n))]
    return dict(name=name, duration_ms=duration, fps=fps, cyclic=cyclic, times_ms=times, tracks=tracks), r.pos


def write_ban(raw, doc):
    original, end = read_ban(raw)
    if doc == original:
        return raw
    if doc.keys() != original.keys():
        raise InvalidAsset('Missing or unknown BAN fields')
    times = doc['times_ms']
    if not times or times != sorted(set(times)) or doc['duration_ms'] < times[-1] or doc['fps'] < 1:
        raise InvalidAsset('BAN times must increase and fit the clip duration')
    if doc['cyclic'] not in (0, 1):
        raise InvalidAsset('BAN cyclic must be 0 or 1')
    out = bytearray(raw[:20] + pack_string(doc['name']))
    out.extend(struct.pack('<4I', doc['duration_ms'], doc['fps'], doc['cyclic'], len(times)))
    out.extend(struct.pack(f'<{len(times)}I', *times))
    out.extend(struct.pack('<I', len(doc['tracks'])))
    for name, track in doc['tracks'].items():
        if len(track) != len(times):
            raise InvalidAsset(f'{name} needs one transform per key time')
        out.extend(pack_string(name) + struct.pack('<I', len(track)))
        for key in track:
            if len(key) != 7 or not all(math.isfinite(v) for v in key):
                raise InvalidAsset(f'{name} needs quaternion XYZW and translation XYZ')
            out.extend(struct.pack('<7f', *key))
    return bytes(out) + raw[end:]


def text_codec(data):
    for bom, enc in ((codecs.BOM_UTF8, 'utf-8'), (codecs.BOM_UTF16_LE, 'utf-16-le'), (codecs.BOM_UTF16_BE, 'utf-16-be')):
        if data.startswith(bom):
            return bom, enc
    if b'\0' in data:
        raise InvalidAsset('Unsupported binary text encoding')
    try:
        data.decode('utf-8')
        return b'', 'utf-8'
    except UnicodeDecodeError:
        return b'', 'cp1252'


def editable_text(ext, raw):
    if ext in TEXT_EXTS:
        bom, enc = text_codec(raw)
        return raw[len(bom):].decode(enc).replace('\r\n', '\n')
    if ext == '.ban':
        return json.dumps(read_ban(raw)[0], indent=1)
    return json.dumps({k: read_field(raw, *v) for k, v in fields(ext, raw).items()}, indent=1)


def encode_text(ext, raw, text):
    if ext in TEXT_EXTS:
        if text == editable_text(ext, raw):
            return raw
        bom, enc = text_codec(raw)
        prev = raw[len(bom):].decode(enc)
        if '\r\n' in prev:
            if '\n' in prev.replace('\r\n', ''):
                raise InvalidAsset('Mixed line endings require explicit normalization before editing')
            text = text.replace('\n', '\r\n')
        return bom + text.encode(enc)
    doc = json.loads(text)
    return write_ban(raw, doc) if ext == '.ban' else write_fields(ext, raw, doc)
