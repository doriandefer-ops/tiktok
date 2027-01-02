"""Génère planche.png : silhouettes, échelle (1 m = 300 px) et palettes. Requiert Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
S, W, H, SOL = 2, 1920, 1080, 800
im = Image.new("RGB", (W*S, H*S), "#efe7d6"); d = ImageDraw.Draw(im)
def police(t):
    for f in ("DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"):
        try: return ImageFont.truetype(f, t*S)
        except OSError: pass
    return ImageFont.load_default(t*S)
sc = lambda pts: [(x*S, y*S) for x, y in pts]
def trait(pts, l, c):
    d.line(sc(pts), fill=c, width=int(l*S), joint="curve")
    for x, y in pts: rond(x, y, l/2, c)
def rond(x, y, r, c, ry=None):
    ry = ry or r; d.ellipse([(x-r)*S, (y-ry)*S, (x+r)*S, (y+ry)*S], fill=c)
def poly(pts, c): d.polygon(sc(pts), fill=c)
def texte(x, y, t, n, c="#2a2522"): d.text((x*S, y*S), t, font=police(n), fill=c, anchor="ma")
for m in (0.5, 1, 1.5, 2):
    y = SOL - m*300; d.line(sc([(40, y), (W-40, y)]), fill="#d3c8b2", width=S)
    d.text((44*S, (y-20)*S), f"{m} m", font=police(13), fill="#8d8270")
d.line(sc([(40, SOL), (W-40, SOL)]), fill="#2a2522", width=3*S)

def corps(x, t, larg, c, peau, ecart=26, jambe=26):
    """t : taille en m. Renvoie (y tête, y épaules, y hanches, rayon tête)."""
    h = t*300; r = max(24, h*.072); yt = SOL-h+r; ye = yt+r+18; yh = SOL-h*.47
    trait([(x-larg*.25, yh), (x-ecart, SOL-10)], jambe, c); trait([(x+larg*.25, yh), (x+ecart, SOL-10)], jambe, c)
    poly([(x-larg/2, ye), (x+larg/2, ye), (x+larg*.38, yh+12), (x-larg*.38, yh+12)], c)
    trait([(x, yt+r-4), (x, ye+6)], r*.8, peau); rond(x, yt, r*.88, peau, r)
    return yt, ye, yh, r
def ysaure(x, p):
    t, e, h, r = corps(x, 1.60, 112, p[1], p[3], 44, 36)
    trait([(x-50, e+14), (x-76, e+74), (x-58, e+128)], 26, p[3]); trait([(x+50, e+14), (x+84, e+70), (x+92, e+124)], 26, p[3])
    trait([(x+92, SOL-20), (x+92, e+60)], 9, p[2]); poly([(x+52, e+10), (x+132, e+10), (x+132, e+62), (x+52, e+62)], p[2])
    poly([(x-r, t+2), (x-r-5, t-18), (x-12, t-r-12), (x+r-4, t-r-3), (x+r+3, t-4), (x+10, t-12)], "#1d1a1a")
    trait([(x-32, e), (x+32, e)], 27, p[0]); poly([(x-28, e-6), (x-118, e+62), (x-140, e+148), (x-106, e+132), (x-96, e+158), (x-76, e+74), (x-16, e+14)], p[0])
def tiago(x, p):
    t, e, h, r = corps(x, 1.86, 82, p[1], p[3], 22, 22)
    poly([(x-46, e-4), (x+46, e-4), (x+40, h), (x+96, SOL-74), (x+30, SOL-96), (x, h+10), (x-30, SOL-96), (x-96, SOL-74), (x-40, h)], p[0])
    poly([(x-13, e), (x+13, e), (x+7, h), (x-7, h)], p[1])
    for s in (-1, 1):
        trait([(x+s*40, e+12), (x+s*70, e+86), (x+s*62, e+160)], 20, p[0]); rond(x+s*62, e+168, 11, p[3]); trait([(x+s*52, e+150), (x+s*100, e+256)], 6, p[2])
    poly([(x-r, t+4), (x-r+2, t-r), (x+6, t-r-14), (x+r+14, t-r+2), (x+r, t), (x+2, t-10)], "#6b4a2f")
def odalie(x, p):
    t, e, h, r = corps(x, 1.50, 90, p[1], p[3], 20, 22)
    poly([(x-24, e-8), (x+24, e-8), (x+70, e+36), (x+92, SOL-96), (x+40, SOL-80), (x-40, SOL-80), (x-92, SOL-96), (x-70, e+36)], p[0])
    trait([(x-60, e+98), (x-102, e+116)], 20, p[3]); trait([(x-102, SOL-4), (x-102, e+30)], 8, p[2]); rond(x-102, e+24, 15, p[2])
    rond(x, t-9, r*.95, "#d9d4c8", r*.72); rond(x+8, t-r-10, 14, "#d9d4c8"); rond(x-2, t+4, r*.72, p[3], r*.78); rond(x, e+14, 8, p[2])
def pim(x, p):
    t, e, h, r = corps(x, 1.22, 62, p[1], p[3], 18, 20)
    poly([(x-38, e-2), (x+38, e-2), (x+46, h+34), (x-46, h+34)], p[0])
    trait([(x-30, e+10), (x-52, e+66)], 17, p[0]); trait([(x+30, e+10), (x+60, e-4), (x+44, t+12)], 17, p[0])
    poly([(x+24, t+2), (x+32, t+14), (x+128, t-18), (x+92, t-98)], p[2]); rond(x+110, t-58, 20, "#2a2522", 42)
    poly([(x-r-2, t+2), (x-r-6, t-20), (x-8, t-r-16), (x+r, t-r+2), (x+r, t-8), (x, t-10)], "#8a4a25")
def hasle(x, p):
    t, e, h, r = corps(x, 1.92, 92, p[0], p[3], 16, 22)
    poly([(x-54, e-2), (x+54, e-2), (x+44, h), (x+54, SOL-22), (x-54, SOL-22), (x-44, h)], p[0])
    poly([(x-34, e+6), (x-38, t-2), (x-12, t+r+4), (x, e+16), (x+12, t+r+4), (x+38, t-2), (x+34, e+6)], p[1]); trait([(x, e+16), (x, SOL-34)], 9, p[1])
    for s in (-1, 1): trait([(x+s*46, e+14), (x+s*58, e+150)], 24, p[0]); rond(x+s*58, e+166, 12, p[3])
    trait([(x+58, SOL-6), (x+58, e+90)], 8, p[2]); trait([(x+42, e-64), (x+42, e+66), (x+58, e+90), (x+74, e+66), (x+74, e-64)], 8, p[2])
    poly([(x-r+2, t-4), (x-r+3, t-r+2), (x, t-r-8), (x+r-3, t-r+2), (x+r-2, t-4), (x, t-16)], "#8f8f92")
def nera(x, p):
    t, e, h, r = corps(x, 1.78, 136, p[0], p[3], 40, 34)
    for s in (-1, 1): trait([(x+s*62, e+14), (x+s*94, e+88), (x+s*80, e+158)], 29, p[3]); trait([(x+s*90, e+106), (x+s*82, e+146)], 32, p[1])
    for a, b in ((-54, 40), (54, -40)): trait([(x+a, e+4), (x+b, h)], 8, p[2])
    trait([(x-52, h+6), (x+52, h+6)], 15, p[2]); d.ellipse([(x+46)*S, (h+2)*S, (x+104)*S, (h+72)*S], outline=p[2], width=10*S)
    rond(x, t-9, r, "#141a1c", r*.75); rond(x, t+3, r*.76, p[3], r*.76); trait([(x-r+2, t-2), (x-46, e+22), (x-42, e+96)], 14, "#141a1c")
P = [("YSAURE KELLEN", "19 ans · 1,60 m", ysaure, ["#d2622a", "#33302f", "#a67a35", "#c98f68"]),
     ("TIAGO VERNES", "21 ans · 1,86 m", tiago, ["#34407f", "#f5efdf", "#b98b3e", "#a8714a"]),
     ("ODALIE BRUN", "68 ans · 1,50 m", odalie, ["#66733f", "#40382f", "#bd9440", "#dcb08f"]),
     ("PIM", "12 ans · 1,22 m", pim, ["#e0ac2e", "#6a4a32", "#a8722f", "#e6b994"]),
     ("CORVIN HASLE", "45 ans · 1,92 m", hasle, ["#696d74", "#7c2427", "#b4b0a4", "#dfbb9d"]),
     ("NÉRA SOLVANE", "30 ans · 1,78 m", nera, ["#1f8581", "#1b2427", "#c7ab77", "#7d5138"])]
texte(W/2, 34, "CONTRE-ONDE — silhouettes, échelle et palettes", 30)
texte(W/2, 78, "Recherche de formes : visages, costumes détaillés et vues tournantes restent à dessiner", 16, "#7a6f5f")
for i, (nom, info, f, pal) in enumerate(P):
    x = 190 + i*308; f(x, pal); texte(x, 826, nom, 21); texte(x, 856, info, 15, "#7a6f5f")
    for j, c in enumerate(pal):
        a = x-112+j*56; d.rectangle([a*S, 896*S, (a+56)*S, 952*S], fill=c); texte(a+28, 960, c[1:].upper(), 10, "#7a6f5f")
im.resize((W, H), Image.LANCZOS).save(Path(__file__).with_name("planche.png"))
