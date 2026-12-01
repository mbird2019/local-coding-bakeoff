"""Tiny PNG reader (8-bit, non-interlaced, as rsvg-convert writes): returns rows of RGBA tuples-bytes."""
import struct, zlib

def read_png(data):
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos, idat, hdr = 8, b"", None
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if typ == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", body)
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
    w, h, depth, ctype, _, _, inter = hdr
    assert depth == 8 and inter == 0 and ctype in (2, 6), f"unsupported PNG {hdr}"
    bpp = 4 if ctype == 6 else 3
    raw = zlib.decompress(idat)
    stride = w * bpp
    rows, prev = [], bytearray(stride)
    i = 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        rows.append(bytes(line)); prev = line
    return w, h, bpp, rows

def color_stats(data):
    """(distinct quantised colours, share of the most common colour, share of non-transparent pixels)"""
    w, h, bpp, rows = read_png(data)
    cnt, opaque = {}, 0
    for r in rows[::2]:
        for x in range(0, w, 2):
            px = r[x * bpp:x * bpp + bpp]
            a = px[3] if bpp == 4 else 255
            if a > 8: opaque += 1
            q = (px[0] >> 4, px[1] >> 4, px[2] >> 4, a >> 6)
            cnt[q] = cnt.get(q, 0) + 1
    tot = sum(cnt.values())
    return len(cnt), max(cnt.values()) / tot, opaque / tot
