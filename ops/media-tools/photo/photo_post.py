"""Premium black product post for Instagram, 1440x1800 (the largest size Instagram keeps).
Usage: python3 photo_post.py spec.json out.jpg
spec: {"image": path, "brand": "boAt", "name": "Airdopes 101v2", "tagline": "Thirty five hours of music.",
       "specs": [["35 hr", "Playback"], ["13 mm", "Drivers"], ["ENx", "Dual mic calls"]],
       "features": ["BEAST Mode for gaming", "ASAP Charge", "IPX4 splash resistant", "Bluetooth v5.4"],
       "price": 999, "mrp": 3990, "site": "nalandaenterprises.com", "bulk_contact": "WhatsApp <WHATSAPP_NUMBER>"}
The image may be a transparent PNG or an ordinary photo on a plain white background (the white is removed)."""
import sys, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

W, H = 1440, 1800
TEAL = (22, 196, 170)
HERE = os.path.dirname(os.path.abspath(__file__))
FD = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
def font(wt, sz): return ImageFont.truetype(FD % wt, sz)
def rupee(n): return '₹' + f'{int(round(float(n))):,}'
def fit(d, s, wt, sz, maxw, minsz=28):
    while sz > minsz and d.textlength(s, font=font(wt, sz)) > maxw: sz -= 2
    return font(wt, sz)

def logo(height):
    im = Image.open(os.path.join(HERE, 'logo.png')).convert('RGBA'); a = np.asarray(im).copy()
    a[a[..., :3].min(axis=2) > 235, 3] = 0
    im = Image.fromarray(a); im = im.crop(im.getbbox())
    return im.resize((int(im.width * height / im.height), height), Image.LANCZOS)

def background():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.60)) ** 2 + ((yy - 800) / (H * 0.40)) ** 2)
    g = np.clip(1 - r, 0, 1) ** 1.5
    a = np.stack([7 + 62 * g, 7 + 64 * g, 9 + 70 * g], 2) + np.random.default_rng(5).normal(0, 1.2, (H, W, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))

def load_product(path):
    im = Image.open(path).convert('RGBA'); a = np.asarray(im).copy()
    if (a[..., 3] < 20).mean() < 0.08:  # ordinary photo: drop the white that touches the border
        white = a[..., :3].min(axis=2) > 238
        lab, _ = ndimage.label(white)
        edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
        bg = np.isin(lab, list(edge))
        alpha = np.where(bg, 0, 255).astype('uint8')
        alpha = np.asarray(Image.fromarray(alpha).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2)))
        a[..., 3] = alpha
    im = Image.fromarray(a); ys, xs = np.where(a[..., 3] > 20)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))

def place(base, im, box):
    x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0
    s = min(bw / im.width, bh / im.height, 1.6)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    px, py = x0 + (bw - im.width) // 2, y0 + (bh - im.height) // 2; cy = py + im.height
    halo = Image.new('L', (W, H), 0); halo.paste(im.getchannel('A'), (px, py))  # rim light so black products stand out
    base.paste(Image.new('RGB', (W, H), (150, 160, 175)), (0, 0), halo.filter(ImageFilter.GaussianBlur(40)).point(lambda v: v * 95 // 255))
    rh = min(int(im.height * 0.22), 150)
    ref = im.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, im.width, rh))
    fade = np.linspace(0.20, 0, rh)[:, None] * np.ones((1, im.width))
    ref.putalpha(Image.fromarray((np.asarray(ref.getchannel('A')).astype(float) * fade).astype('uint8')))
    base.paste(ref.filter(ImageFilter.GaussianBlur(1.5)), (px, cy + 4), ref)
    base.paste(im, (px, py), im)

def build(spec):
    base = background(); im = load_product(spec['image'])
    ink, soft, line = (245, 245, 247), (166, 166, 174), (60, 60, 66)
    lg = logo(62); base.paste(lg, ((W - lg.width) // 2, 70), lg); d = ImageDraw.Draw(base)
    d.text((W / 2, 176), 'NALANDA ENTERPRISES', font=font('Medium', 24), fill=soft, anchor='mm')
    d.text((W / 2, 262), spec.get('brand', ''), font=font('Medium', 42), fill=soft, anchor='mm')
    d.text((W / 2, 356), spec['name'], font=fit(d, spec['name'], 'SemiBold', 118, W - 200, 60), fill=ink, anchor='mm')
    d.text((W / 2, 452), spec.get('tagline', ''), font=fit(d, spec.get('tagline', ''), 'Regular', 46, W - 220, 32), fill=soft, anchor='mm')
    place(base, im, (270, 520, W - 270, 1040)); d = ImageDraw.Draw(base)
    specs = spec.get('specs', [])[:3]; y = 1175
    if specs:
        cw = (W - 240) / len(specs)
        for k, (big, small) in enumerate(specs):
            cx = 120 + cw * (k + 0.5)
            d.text((cx, y), big, font=fit(d, big, 'SemiBold', 64, cw - 40, 40), fill=ink, anchor='mm')
            d.text((cx, y + 56), small, font=fit(d, small, 'Regular', 30, cw - 30, 22), fill=soft, anchor='mm')
            if k: d.line((120 + cw * k, y - 38, 120 + cw * k, y + 76), fill=line, width=2)
    feats = spec.get('features', [])[:4]
    for k, ftxt in enumerate(feats):
        col, row = k % 2, k // 2; x = 150 + col * 600; yy = 1318 + row * 58
        d.ellipse((x, yy - 7, x + 14, yy + 7), fill=TEAL)
        d.text((x + 34, yy), ftxt, font=fit(d, ftxt, 'Regular', 34, 530, 24), fill=(214, 214, 220), anchor='lm')
    # price row: big price, struck MRP, discount pill
    y = 1520; price, mrp = float(spec['price']), float(spec.get('mrp') or 0); show = mrp > price
    f1 = font('Bold', 104); s1 = rupee(price); w1 = d.textlength(s1, font=f1)
    f2 = font('Regular', 40); s2 = ('MRP ' + rupee(mrp)) if show else ''; w2 = d.textlength(s2, font=f2) if show else 0
    f3 = font('Bold', 42); s3 = f'{int(round((mrp - price) / mrp * 100))}% OFF' if show else ''; w3 = (d.textlength(s3, font=f3) + 56) if show else 0
    total = w1 + ((32 + w2 + 32 + w3) if show else 0); x = W / 2 - total / 2
    d.text((x, y), s1, font=f1, fill=ink, anchor='lm')
    if show:
        x2 = x + w1 + 32; d.text((x2, y + 8), s2, font=f2, fill=soft, anchor='lm')
        wm = d.textlength('MRP ', font=f2); d.line((x2 + wm, y + 10, x2 + w2, y + 10), fill=soft, width=3)
        x3 = x2 + w2 + 32; d.rounded_rectangle((x3, y - 36, x3 + w3, y + 40), 38, fill=TEAL)
        d.text((x3 + w3 / 2, y + 2), s3, font=f3, fill=(6, 22, 20), anchor='mm')
    d.line((240, 1612, W - 240, 1612), fill=line, width=2)
    b1 = 'Bulk orders, dealers and retailers: contact us directly for special pricing'
    d.text((W / 2, 1656), b1, font=fit(d, b1, 'Medium', 32, W - 160, 24), fill=(214, 214, 220), anchor='mm')
    b2 = spec.get('bulk_contact', '') + '   ·   ' + spec.get('site', 'nalandaenterprises.com') if spec.get('bulk_contact') else spec.get('site', 'nalandaenterprises.com')
    d.text((W / 2, 1716), b2, font=font('SemiBold', 34), fill=TEAL, anchor='mm')
    return base

if __name__ == '__main__':
    build(json.load(open(sys.argv[1]))).save(sys.argv[2], quality=95, subsampling=0)
    print('saved', sys.argv[2])
