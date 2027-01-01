"""Puts the letters for exported videos into render/letters.blood. Needs Python with Pillow, numpy and scipy, and Inter's variable font from github.com/google/fonts (ofl/inter).

    python tools/font.py Inter.ttf
"""
import sys, zlib, base64, struct, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt as far

EM, FINE, SPREAD = 40, 8, 6
chars = [chr(c) for c in range(32, 127)] + [chr(c) for c in range(0xA1, 0x180) if c != 0xAD] + list('–—‘’“”„•…€→')
font = ImageFont.truetype(sys.argv[1], EM * FINE)
font.set_variation_by_axes([24, 620])
head, pixels = b'', b''
for c in chars:
    l, t, r, b = font.getbbox(c, anchor='ls')
    wide = font.getlength(c) / FINE
    if r <= l or b <= t:
        head += struct.pack('<HHhhHHI', ord(c), round(wide * 64), 0, 0, 0, 0, len(pixels)); continue
    x0, y0 = l // FINE - SPREAD, t // FINE - SPREAD
    w, h = -(-r // FINE) + SPREAD - x0, -(-b // FINE) + SPREAD - y0
    im = Image.new('L', (w * FINE, h * FINE)); ImageDraw.Draw(im).text((-x0 * FINE, -y0 * FINE), c, font=font, fill=255, anchor='ls')
    on = np.asarray(im) > 127
    d = (np.where(on, far(on) - 0.5, 0.5 - far(~on))) / FINE
    d = d.reshape(h, FINE, w, FINE).mean((1, 3))
    head += struct.pack('<HHhhHHI', ord(c), round(wide * 64), x0, y0, w, h, len(pixels))
    pixels += np.clip(np.round(128 + d * 127 / SPREAD), 0, 255).astype(np.uint8).tobytes()
z = zlib.compressobj(9, zlib.DEFLATED, -15); all_ = struct.pack('<I', len(chars)) + head + pixels
text = base64.b64encode(z.compress(all_) + z.flush()).decode()
with open('render/letters.blood', 'w', encoding='utf-8', newline='\n') as f:
    f.write('/// Made by tools/font.py from Inter, (c) The Inter Project Authors, SIL Open Font License 1.1 (docs/FONT-LICENSE.txt). Don\'t change it by hand.\nnamespace render\n\npriv const LETTERS: str = "' + text + '"\n')
print(len(chars), 'letters', len(all_), 'bytes,', len(text), 'as text')
