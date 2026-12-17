"""make_social_banners.py -- site logo (image.webp) se social cover/banner images banata hai (brand/).

Run: python scripts/make_social_banners.py
Output: brand/banner-youtube-2048x1152.png, brand/cover-1500x500.png (X/LinkedIn), brand/cover-facebook-1640x624.png
Text sirf asli tathya: naam, website, kya milta hai. Koi daawa/ranking nahi.
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'brand')
NAVY, BLUE, WHITE, GOLD = (13, 34, 87), (26, 86, 219), (255, 255, 255), (250, 204, 21)
FONT_B = r'C:\Windows\Fonts\segoeuib.ttf' if os.name == 'nt' else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_R = r'C:\Windows\Fonts\arial.ttf' if os.name == 'nt' else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


def banner(w, h, safe_w, safe_h, name):
    """w x h banner banao: logo + naam + tagline + website, sab safe_w x safe_h ke beech; brand/<name> me save."""
    img = Image.new('RGB', (w, h), NAVY)
    d = ImageDraw.Draw(img)
    for y in range(h):  # soft vertical gradient navy -> blue
        t = y / h
        d.line([(0, y), (w, y)], fill=tuple(int(NAVY[i] + (BLUE[i] - NAVY[i]) * t * 0.6) for i in range(3)))
    x0, y0 = (w - safe_w) // 2, (h - safe_h) // 2
    logo_s = int(safe_h * 0.86)
    logo = Image.open(os.path.join(ROOT, 'image.webp')).convert('RGBA').resize((logo_s, logo_s), Image.LANCZOS)
    mask = Image.new('L', (logo_s, logo_s), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, logo_s, logo_s], fill=255)
    circle = Image.new('RGBA', (logo_s, logo_s), WHITE + (255,))
    circle.paste(logo, (0, 0), logo)
    img.paste(circle, (x0, y0 + (safe_h - logo_s) // 2), mask)
    tx = x0 + logo_s + int(safe_h * 0.12)
    tw = x0 + safe_w - tx

    def fit(text, path, size):
        """Sabse bada font size jisme text max width me aa jaye."""
        while size > 10:
            f = ImageFont.truetype(path, size)
            if d.textlength(text, font=f) <= tw:
                return f
            size -= 2
        return ImageFont.truetype(path, size)
    lines = [('Top Sarkari Jobs', fit('Top Sarkari Jobs', FONT_B, int(safe_h * 0.30)), WHITE),
             ('Sarkari Naukri | Result | Admit Card | Answer Key | Yojana',
              fit('Sarkari Naukri | Result | Admit Card | Answer Key | Yojana', FONT_R, int(safe_h * 0.11)), WHITE),
             ('www.topsarkarijobs.com', fit('www.topsarkarijobs.com', FONT_B, int(safe_h * 0.14)), GOLD)]
    total = sum(f.size * 1.25 for _, f, _ in lines)
    y = y0 + (safe_h - total) / 2
    for text, f, col in lines:
        d.text((tx, y), text, font=f, fill=col)
        y += f.size * 1.25
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name), optimize=True)
    print('wrote', name)


if __name__ == '__main__':
    banner(2048, 1152, 1235, 338, 'banner-youtube-2048x1152.png')   # YouTube all-devices safe area 1235x338
    banner(1500, 500, 1100, 300, 'cover-1500x500.png')              # X / LinkedIn
    banner(1640, 624, 1300, 380, 'cover-facebook-1640x624.png')
