"""Edit legacy two-dimensional DXT1/3/5 textures with their original DDS layout."""
import struct
import numpy as np
from .bridge_core import InvalidAsset


def layout(raw):
    base = 20 if raw.startswith(b'JMXVDDJ 1000') else 0
    d = raw[base:]
    if d[:4] != b'DDS ' or len(d) < 128 or struct.unpack_from('<I', d, 4)[0] != 124:
        raise InvalidAsset('Expected a legacy DDS header')
    h, w = struct.unpack_from('<II', d, 12)
    levels = max(1, struct.unpack_from('<I', d, 28)[0])
    code = d[84:88]
    if code not in (b'DXT1', b'DXT3', b'DXT5') or struct.unpack_from('<I', d, 112)[0]:
        raise InvalidAsset('Paint supports 2D DXT1, DXT3 and DXT5')
    if min(w, h) < 1 or levels > max(w, h).bit_length():
        raise InvalidAsset('Invalid DDS dimensions or mip count')
    pos = base + 128
    parts = []
    for _ in range(levels):
        size = ((w+3)//4) * ((h+3)//4) * (8 if code == b'DXT1' else 16)
        if pos+size > len(raw):
            raise InvalidAsset('Truncated DDS mip level')
        parts.append((pos, size, w, h))
        w, h, pos = max(1,w//2), max(1,h//2), pos+size
    return code, parts


def palette(a, b, four):
    def rgb(v):
        comps = [(v >> 11) & 31, (v >> 5) & 63, v & 31]
        return np.stack([(c << bits) | (c >> (8-2*bits)) for c,bits in zip(comps,(3,2,3))], axis=-1).astype('i4')
    p, q = rgb(a), rgb(b)
    mask = four[:, None]
    return np.stack([p, q, np.where(mask, (2*p+q)//3, (p+q)//2), np.where(mask,(p+2*q)//3,0)],axis=1)


def alpha_palette(a,b):
    return np.stack([a,b]+[np.where(a>b, ((7-i)*a+i*b)//7, ((5-i)*a+i*b)//5 if i<5 else (0 if i==5 else 255)) for i in range(1,7)],axis=1)


def bits(words, n):
    return ((words[:,None] >> (np.arange(16,dtype='u8')*n)) & ((1<<n)-1)).astype('i4')


def unpack_bytes(blocks):
    return np.bitwise_or.reduce(blocks.astype('u8') << (8*np.arange(blocks.shape[1],dtype='u8')),axis=1)


def packed(index,n,size):
    word = np.bitwise_or.reduce(index.astype('u8') << (np.arange(16,dtype='u8')*n),axis=1)
    return ((word[:,None] >> (8*np.arange(size,dtype='u8'))) & 255).astype('u1')


def decode_blocks(blocks,code):
    colors = blocks[:,-8:]
    a,b = (unpack_bytes(colors[:,i:i+2]).astype('i4') for i in (0,2))
    four = (a>b) | (code!=b'DXT1')
    idx = bits(unpack_bytes(colors[:,4:]),2)
    rows = np.arange(len(a))[:,None]
    rgb = palette(a,b,four)[rows,idx]
    if code == b'DXT1':
        alpha = np.where((idx==3)&~four[:,None],0,255)
    elif code == b'DXT3':
        alpha = bits(unpack_bytes(blocks[:,:8]),4)*17
    else:
        av = alpha_palette(blocks[:,0].astype('i4'),blocks[:,1].astype('i4'))
        alpha = av[rows,bits(unpack_bytes(blocks[:,2:8]),3)]
    return np.concatenate([rgb,alpha[:,:,None]],axis=2).astype('u1')


def as_blocks(img):
    h,w = img.shape[:2]
    img = np.pad(img,((0,(-h)%4),(0,(-w)%4),(0,0)),mode='edge')
    return img.reshape((h+3)//4,4,(w+3)//4,4,4).transpose(0,2,1,3,4).reshape(-1,16,4)


def image_bytes(raw):
    code, parts = layout(raw)
    pos,size,w,h = parts[0]
    blocks = np.frombuffer(raw[pos:pos+size],dtype='u1').reshape(-1,8 if code==b'DXT1' else 16)
    return decode_blocks(blocks,code).reshape((h+3)//4,(w+3)//4,4,4,4).transpose(0,2,1,3,4).reshape((h+3)//4*4,(w+3)//4*4,4)[:h,:w].copy()


def encode_blocks(pixels,code):
    colors = pixels[:,:,:3].astype('i4')
    rows = np.arange(len(colors))
    intensity = colors @ np.array([3,6,1])
    alpha = pixels[:,:,3].astype('i4')
    transparent = (alpha<128) & (code==b'DXT1')
    low = colors[rows,np.where(transparent,3000,intensity).argmin(axis=1)]
    high = colors[rows,np.where(transparent,-1,intensity).argmax(axis=1)]
    def quant(c):
        return ((c[:,0]>>3)<<11) | ((c[:,1]>>2)<<5) | (c[:,2]>>3)
    lo,hi = np.minimum(quant(low),quant(high)),np.maximum(quant(low),quant(high))
    four = ~transparent.any(axis=1)
    a,b = np.where(four,hi,lo), np.where(four,lo,hi)
    pal = palette(a,b,four)
    dist = ((colors[:,:,None,:]-pal[:,None,:,:])**2).sum(axis=3)
    dist[:,:,-1] = np.where((~four | ((a==b)&(code==b'DXT1')))[:,None],1000000,dist[:,:,-1])
    idx = np.where(transparent,3,dist.argmin(axis=2))
    color = np.column_stack([a&255,a>>8,b&255,b>>8,packed(idx,2,4)]).astype('u1')
    if code==b'DXT1':
        return color
    if code==b'DXT3':
        return np.column_stack([packed((alpha+8)//17,4,8),color])
    a,b = alpha.max(axis=1),alpha.min(axis=1)
    idx = np.abs(alpha[:,:,None]-alpha_palette(a,b)[:,None,:]).argmin(axis=2)
    return np.column_stack([a,b,packed(idx,3,6),color]).astype('u1')


def downsample(img):
    h,w = img.shape[:2]
    # Include the last source texel for odd-sized mip levels.
    def reduce_axis(values, axis, length):
        size = max(1,length//2)
        starts = np.arange(size)*length//size
        counts = np.diff(np.append(starts,length))
        shape = [1]*values.ndim
        shape[axis] = size
        return np.add.reduceat(values,starts,axis=axis)/counts.reshape(shape)
    return np.rint(reduce_axis(reduce_axis(img.astype('f4'),0,h),1,w)).astype('u1')


def paint(raw, image):
    code, levels = layout(raw)
    original = image_bytes(raw)
    if image.shape != original.shape or image.dtype != np.uint8:
        raise InvalidAsset('Texture dimensions must match the imported image')
    if np.array_equal(image,original):
        return raw
    out = bytearray(raw)
    for i,(pos,size,w,h) in enumerate(levels):
        if i:
            image,original = downsample(image),downsample(original)
        blocks = as_blocks(image)
        changed = np.any(blocks != as_blocks(original),axis=(1,2))
        dest = np.frombuffer(out,dtype='u1',count=size,offset=pos).reshape(len(blocks),-1)
        for start in range(0,len(blocks),4096):
            sel = np.flatnonzero(changed[start:start+4096])+start
            if len(sel):
                dest[sel] = encode_blocks(blocks[sel],code)
    return bytes(out)
