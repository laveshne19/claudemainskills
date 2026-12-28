"""Premium black product reel, 1080x1920, 30 fps. Usage:
  python3 reel_build.py spec.json out.mp4            full render with voice and music
  python3 reel_build.py spec.json sheet.jpg sheet    contact sheet, two frames per scene, for checking
spec: {"product": png or white background photo, "brand", "name", "price", "mrp", "site", "bulk_contact", "music_style": 1-31,
 "scenes": [ one per voice line, each with "vo": wav path and a "type":
   {"type":"clip","heading","sub","clip": mp4,"start":0.0,"speed":0.8}      hand shot in a rounded window
   {"type":"hero","big":"10,000 mAh","label":"Capacity"}                      product arrives with name and main number
   {"type":"specs","heading","specs":[["15W","Magnetic wireless"],...]}       product with up to 3 specs appearing one by one
   {"type":"features","heading","features":["...", ...]}                      product with up to 5 feature lines
   {"type":"photo","heading","sub","image": lifestyle photo}                  real photo with a slow zoom
   {"type":"end"} ]}                                                          logo, price, discount, bulk contact"""
import sys, os, json, subprocess, re
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.signal import resample_poly
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'photo'))
import photo_post as pp

W, H, FPS = 1080, 1920, 30
INK, SOFT, LINE, TEAL, BGC = (245, 245, 247), (166, 166, 174), (60, 60, 66), (22, 196, 170), (22, 23, 27)
def font(wt, sz): return ImageFont.truetype(pp.FD % wt, sz)
def cl(x): return 0.0 if x < 0 else 1.0 if x > 1 else x
def ease(x): x = cl(x); return x * x * (3 - 2 * x)
def pr(t, s, d): return ease((t - s) / d)
def mix(c, a): return tuple(int(c[i] * a + BGC[i] * (1 - a)) for i in range(3))

def make_bg():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - 880) / (H * 0.40)) ** 2)
    g = np.clip(1 - r, 0, 1) ** 1.5
    a = np.stack([7 + 58 * g, 7 + 60 * g, 9 + 66 * g], 2) + np.random.default_rng(5).normal(0, 1.2, (H, W, 1))
    im = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    lg = pp.logo(54); im.paste(lg, ((W - lg.width) // 2, 84), lg)
    return im

_m = Image.new('RGB', (8, 8)); _d = ImageDraw.Draw(_m)
def fit(s, wt, sz, maxw, minsz=30):
    while sz > minsz and _d.textlength(s, font=font(wt, sz)) > maxw: sz -= 2
    return font(wt, sz)
def text(d, xy, s, f, col, a=1.0, dy=0, anchor='mm'):
    if a > 0.02 and s: d.text((xy[0], xy[1] + dy * (1 - a)), s, font=f, fill=mix(col, a), anchor=anchor)
def head(d, sc, t):
    h = sc.get('heading', ''); s = sc.get('sub', '')
    text(d, (W / 2, 300), h, fit(h, 'SemiBold', 92, W - 120, 50), INK, pr(t, 0.05, 0.5), 30)
    text(d, (W / 2, 400), s, fit(s, 'Regular', 46, W - 140, 30), SOFT, pr(t, 0.3, 0.5), 24)

_pc = {}
def product_layer(im, bw, bh):
    k = (id(im), bw, bh)
    if k in _pc: return _pc[k]
    s = min(bw / im.width, bh / im.height, 1.7); p = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    pad = 110; rh = min(int(p.height * 0.2), 120)
    L = Image.new('RGBA', (p.width + 2 * pad, p.height + pad + rh + 20), (0, 0, 0, 0))
    halo = Image.new('L', L.size, 0); halo.paste(p.getchannel('A'), (pad, pad))
    hl = Image.new('RGBA', L.size, (150, 160, 175, 0)); hl.putalpha(halo.filter(ImageFilter.GaussianBlur(36)).point(lambda v: v * 90 // 255))
    L.alpha_composite(hl)
    ref = p.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, p.width, rh))
    fade = np.linspace(0.20, 0, rh)[:, None] * np.ones((1, p.width))
    ref.putalpha(Image.fromarray((np.asarray(ref.getchannel('A')).astype(float) * fade).astype('uint8')))
    L.alpha_composite(ref, (pad, pad + p.height + 4)); L.alpha_composite(p, (pad, pad))
    _pc[k] = (L, pad, p.width, p.height); return _pc[k]
def product(base, im, box, a=1.0, scale=1.0, dy=0):
    if a <= 0.02: return
    L, pad, pw, ph = product_layer(im, box[2] - box[0], box[3] - box[1])
    if abs(scale - 1) > 0.004: L2 = L.resize((int(L.width * scale), int(L.height * scale)), Image.BILINEAR); pad2 = pad * scale; pw, ph = pw * scale, ph * scale
    else: L2, pad2 = L, pad
    if a < 0.98:
        L2 = L2.copy(); L2.putalpha(L2.getchannel('A').point(lambda v: int(v * a)))
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    base.paste(L2, (int(cx - pw / 2 - pad2), int(cy - ph / 2 - pad2 + dy)), L2)

VW, VH = 660, 1144
def load_clip(path, start):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', path, '-vf',
        f'scale={VW}:{VH}:force_original_aspect_ratio=increase,crop={VW}:{VH},unsharp=5:5:0.7:5:5:0.0,fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, VH, VW, 3)
    m = Image.new('L', (VW, VH), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, VW - 1, VH - 1), 44, fill=255)
    out = []
    for x in a:
        f = Image.fromarray(x).convert('RGBA'); f.putalpha(m); ImageDraw.Draw(f).rounded_rectangle((1, 1, VW - 2, VH - 2), 44, outline=(255, 255, 255, 60), width=3); out.append(f)
    return out
def cover(path, w, h):
    im = Image.open(path).convert('RGB'); s = max(w / im.width, h / im.height) * 1.08
    return im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)

def s_clip(b, d, sc, t, D, S):
    head(d, sc, t); fr = sc['_frames']; i = min(len(fr) - 1, int(t * FPS * sc.get('speed', 0.8)))
    a = pr(t, 0.1, 0.5); f = fr[i]
    if a < 0.98: f = f.copy(); f.putalpha(f.getchannel('A').point(lambda v: int(v * a)))
    b.paste(f, ((W - VW) // 2, int(558 + 30 * (1 - a))), f)
def s_hero(b, d, sc, t, D, S):
    text(d, (W / 2, 290), S.get('brand', ''), font('Medium', 44), SOFT, pr(t, 0.05, 0.5), 24)
    text(d, (W / 2, 392), S['name'], fit(S['name'], 'SemiBold', 110, W - 120, 56), INK, pr(t, 0.2, 0.6), 30)
    a = pr(t, 0.3, 0.8); product(b, S['_prod'], (180, 500, 900, 1290), a, 0.94 + 0.06 * a + 0.01 * np.sin(t * 0.9), 0)
    big = sc.get('big', ''); m = re.match(r'^([\d,]+)(.*)$', big); a2 = pr(t, 1.2, 0.6)
    if m and a2 > 0:
        n = int(m.group(1).replace(',', '')); big = f'{int(round(n * pr(t, 1.2, 1.1))):,}' + m.group(2)
    text(d, (W / 2, 1470), big, fit(big, 'SemiBold', 150, W - 120, 70), INK, a2, 30)
    text(d, (W / 2, 1586), sc.get('label', ''), font('Regular', 46), SOFT, pr(t, 1.6, 0.5), 20)
def s_specs(b, d, sc, t, D, S):
    head(d, sc, t); a = pr(t, 0.1, 0.6); product(b, S['_prod'], (240, 480, 840, 1060), a, 0.96 + 0.04 * a)
    sp = sc.get('specs', [])[:3]; step = max(0.8, (D - 1.6) / max(1, len(sp)))
    for k, (big, small) in enumerate(sp):
        y = 1230 + k * 160; ak = pr(t, 0.7 + k * step, 0.5)
        text(d, (W / 2, y), big, fit(big, 'SemiBold', 84, W - 160, 50), INK, ak, 26)
        text(d, (W / 2, y + 66), small, font('Regular', 38), SOFT, ak, 26)
        if k and ak > 0.5: d.line((W / 2 - 60, y - 62, W / 2 + 60, y - 62), fill=LINE, width=2)
def s_features(b, d, sc, t, D, S):
    head(d, sc, t); a = pr(t, 0.1, 0.6); product(b, S['_prod'], (300, 470, 780, 960), a, 0.96 + 0.04 * a)
    fs = sc.get('features', [])[:5]; step = max(0.6, (D - 1.6) / max(1, len(fs)))
    for k, ftxt in enumerate(fs):
        y = 1110 + k * 112; ak = pr(t, 0.6 + k * step, 0.5); f = fit(ftxt, 'Medium', 50, 760, 34)
        if ak > 0.02: d.ellipse((150, y - 9 + 22 * (1 - ak), 168, y + 9 + 22 * (1 - ak)), fill=mix(TEAL, ak))
        text(d, (200, y), ftxt, f, INK, ak, 22, 'lm')
def s_photo(b, d, sc, t, D, S):
    head(d, sc, t); im = sc['_img']; w, h = 960, 1200; z = 1 + 0.06 * (t / max(D, 0.1))
    cw, ch = int(w * 1.08 / z), int(h * 1.08 / z); x0, y0 = (im.width - cw) // 2, (im.height - ch) // 2
    f = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.BILINEAR)
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 48, fill=int(255 * pr(t, 0.1, 0.5)))
    b.paste(f, ((W - w) // 2, 520), m)
def s_end(b, d, sc, t, D, S):
    a = pr(t, 0.05, 0.6); product(b, S['_prod'], (300, 250, 780, 720), a, 0.96 + 0.04 * a)
    text(d, (W / 2, 850), S.get('brand', ''), font('Medium', 40), SOFT, pr(t, 0.3, 0.5), 20)
    text(d, (W / 2, 930), S['name'], fit(S['name'], 'SemiBold', 84, W - 120, 50), INK, pr(t, 0.4, 0.5), 24)
    price, mrp = float(S['price']), float(S.get('mrp') or 0); ap = pr(t, 0.8, 0.5)
    text(d, (W / 2, 1080), pp.rupee(price), font('Bold', 150), INK, ap, 28)
    if mrp > price and ap > 0.02:
        f2 = font('Regular', 44); s2 = 'MRP ' + pp.rupee(mrp); w2 = _d.textlength(s2, font=f2)
        f3 = font('Bold', 44); s3 = f'{int(round((mrp - price) / mrp * 100))}% OFF'; w3 = _d.textlength(s3, font=f3) + 56
        x = W / 2 - (w2 + 30 + w3) / 2; y = 1210; am = pr(t, 1.2, 0.5)
        text(d, (x, y), s2, f2, SOFT, am, 0, 'lm')
        wm = _d.textlength('MRP ', font=f2); q = pr(t, 1.6, 0.4)
        if q > 0: d.line((x + wm, y + 2, x + wm + (w2 - wm) * q, y + 2), fill=SOFT, width=4)
        if am > 0.02:
            x3 = x + w2 + 30; d.rounded_rectangle((x3, y - 38, x3 + w3, y + 40), 39, fill=mix(TEAL, am)); text(d, (x3 + w3 / 2, y + 2), s3, f3, (6, 22, 20), 1)
    ab = pr(t, 2.2, 0.6)
    if ab > 0.02: d.line((200, 1330, W - 200, 1330), fill=mix(LINE, ab), width=2)
    text(d, (W / 2, 1410), 'Bulk orders, dealers and retailers', font('SemiBold', 50), INK, ab, 20)
    text(d, (W / 2, 1478), 'Contact us directly for special pricing', font('Regular', 42), SOFT, ab, 20)
    text(d, (W / 2, 1580), S.get('bulk_contact', ''), font('SemiBold', 56), TEAL, pr(t, 2.6, 0.5), 20)
    text(d, (W / 2, 1664), S.get('site', ''), font('Medium', 42), TEAL, pr(t, 2.9, 0.5), 20)
DRAW = {'clip': s_clip, 'hero': s_hero, 'specs': s_specs, 'features': s_features, 'photo': s_photo, 'end': s_end}

def main():
    S = json.load(open(sys.argv[1])); out = sys.argv[2]; base_dir = os.path.dirname(os.path.abspath(sys.argv[1]))
    P = lambda p: p if os.path.isabs(p) else os.path.join(base_dir, p)
    S['_prod'] = pp.load_product(P(S['product'])); BG = make_bg(); sc = S['scenes']; vo = []
    for s in sc:
        a, sr = sf.read(P(s['vo'])); vo.append((a if a.ndim == 1 else a.mean(1), sr))
        if s['type'] == 'clip': s['_frames'] = load_clip(P(s['clip']), s.get('start', 0.0))
        if s['type'] == 'photo': s['_img'] = cover(P(s['image']), 960, 1200)
    dur = [len(a) / sr + (3.4 if s['type'] == 'end' else 0.5) for (a, sr), s in zip(vo, sc)]
    for i, s in enumerate(sc):
        if s['type'] == 'end': dur[i] = max(dur[i], 5.2)
    start = [sum(dur[:i]) for i in range(len(sc))]; total = sum(dur)
    def frame(T):
        i = max(k for k in range(len(sc)) if start[k] <= T + 1e-6); t = T - start[i]
        b = BG.copy(); d = ImageDraw.Draw(b); DRAW[sc[i]['type']](b, d, sc[i], t, dur[i], S); return b, i, t
    if len(sys.argv) > 3 and sys.argv[3] == 'sheet':
        ts = [x for i in range(len(sc)) for x in (start[i] + dur[i] * 0.45, start[i] + dur[i] - 0.1)]
        ims = [frame(T)[0].resize((270, 480)) for T in ts]; n = len(ims); cols = min(n, 8); rows = (n + cols - 1) // cols
        sh = Image.new('RGB', (270 * cols, 480 * rows)); [sh.paste(im, (270 * (k % cols), 480 * (k // cols))) for k, im in enumerate(ims)]
        sh.save(out, quality=88); print('scenes', [round(x, 2) for x in start], 'total', round(total, 2)); return
    v = out + '.v.mp4'; aw = out + '.a.wav'; mus = out + '.m.wav'
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', v], stdin=subprocess.PIPE)
    prev = None; last = None; cur = -1
    for n in range(int(total * FPS)):
        b, i, t = frame(n / FPS)
        if i != cur: prev, cur = last, i
        if prev is not None and t < 0.3: b = Image.blend(prev, b, ease(t / 0.3))
        else: last = b
        ff.stdin.write(b.tobytes())
    ff.stdin.close(); ff.wait()
    subprocess.run(['python3', '/home/user/claudemainskills/skills/wan-video/scripts/reel-music.py', str(round(total + 0.5, 2)), mus, str(S.get('music_style', 1))], check=True, capture_output=True)
    m, sr = sf.read(mus); m = m if m.ndim == 1 else m.mean(1); n = int(total * sr); m = m[:n] / (np.abs(m).max() + 1e-9); voice = np.zeros(n)
    for (a, vsr), st in zip(vo, start):
        a = resample_poly(a, sr, vsr); a = a / (np.abs(a).max() + 1e-9) * 0.9; i0 = int((st + 0.2) * sr); a = a[:max(0, n - i0)]; voice[i0:i0 + len(a)] += a
    fade = np.ones(n); k = int(sr * 1.5); fade[-k:] = np.linspace(1, 0, k); fade[:int(sr * 0.5)] = np.linspace(0, 1, int(sr * 0.5))
    mx = voice + 0.14 * m * fade; mx = mx / max(1.0, np.abs(mx).max()) * 0.97; sf.write(aw, np.stack([mx, mx], 1), sr)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', v, '-i', aw, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    for f in (v, aw, mus): os.remove(f)
    print('done', out, round(total, 2))
if __name__ == '__main__': main()
