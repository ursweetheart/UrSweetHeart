# Python port of GitAscii src/engine/ascii/converter.ts (non-braille path), grayscale colors.
import json, sys
from PIL import Image

DENSE = " `.-':_,^=;><+!rc*/z?sLTv)J7(|Fi{C}fI31tlu[neoZ5Yxjya]2ESwqkP6h9d4VpOGbUAKXHm8RD#$Bg0MNWQ%&@"

def lin(c):
    n = c / 255
    return n / 12.92 if n <= 0.04045 else ((n + 0.055) / 1.055) ** 2.4

def convert(path, cols=150, rows=75, edge=True, contrast=10, gamma=1.1):
    im = Image.open(path).convert('L')  # B/W theme: grayscale source
    s = min(im.size)
    im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width - s) // 2 + s, (im.height - s) // 2 + s))
    im = im.resize((cols, rows), Image.LANCZOS)
    px = im.load()
    f = (259 * (contrast + 255)) / (255 * (259 - contrast))
    lum = [[0.0] * cols for _ in range(rows)]
    hexc = [[''] * cols for _ in range(rows)]
    for y in range(rows):
        for x in range(cols):
            v = px[x, y]
            hexc[y][x] = '#%02x%02x%02x' % (v, v, v)
            c = min(255, max(0, f * (v - 128) + 128))
            lum[y][x] = (lin(c) ** (1 / gamma)) * 255  # r=g=b so luminance weights sum to 1
    if edge:
        t = [r[:] for r in lum]
        for y in range(1, rows - 1):
            for x in range(1, cols - 1):
                dx = t[y][x + 1] - t[y][x - 1]; dy = t[y + 1][x] - t[y - 1][x]
                lum[y][x] = min(255, max(0, t[y][x] * 0.6 + (dx * dx + dy * dy) ** 0.5 * 0.5))
    flat = [v for r in lum for v in r]; lo, hi = min(flat), max(flat)
    if hi > lo:
        lum = [[min(255, max(0, (v - lo) / (hi - lo) * 255)) for v in r] for r in lum]
    n = len(DENSE)
    for y in range(rows):  # Floyd-Steinberg, as upstream
        for x in range(cols):
            o = lum[y][x]; nv = min(n - 1, max(0, round(o / 255 * (n - 1)))) / (n - 1) * 255
            lum[y][x] = nv; e = o - nv
            if x + 1 < cols: lum[y][x + 1] = min(255, max(0, lum[y][x + 1] + e * 7 / 16))
            if y + 1 < rows:
                if x > 0: lum[y + 1][x - 1] = min(255, max(0, lum[y + 1][x - 1] + e * 3 / 16))
                lum[y + 1][x] = min(255, max(0, lum[y + 1][x] + e * 5 / 16))
                if x + 1 < cols: lum[y + 1][x + 1] = min(255, max(0, lum[y + 1][x + 1] + e / 16))
    lines = [''.join(DENSE[min(n - 1, max(0, round(v / 255 * (n - 1))))] for v in r) for r in lum]
    return lines, hexc

if __name__ == '__main__':
    lines, colors = convert(sys.argv[1])
    assert len(lines) == 75 and all(len(l) == 150 for l in lines) and len(colors) == 75
    cfg = json.load(open(sys.argv[2]))
    w = next(w for w in cfg['widgets'] if w['widgetId'] == 'ascii-art')
    w['config']['asciiText'], w['config']['asciiColors'] = lines, colors
    json.dump(cfg, open(sys.argv[3], 'w'), indent=2, ensure_ascii=False)
