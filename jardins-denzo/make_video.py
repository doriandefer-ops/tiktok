#!/usr/bin/env python3
"""Vidéo TikTok 9:16 pour le restaurant Les Jardins d'Enzo (Francarville).

    pip install edge-tts numpy pillow soundfile   # + ffmpeg
    python3 make_video.py --voix femme     # ou homme, ou remy (voix Microsoft)
    # -> jardins-denzo-femme.mp4 et jardins-denzo-femme-sans-musique.mp4

Voix femme/homme : voix/*.flac, générées avec VoxCPM2 (Apache 2.0, torch 2.8 ; 2.16 plante) à partir d'une
simple description, sans imiter une vraie personne. voix/*.json = début de chaque mot, en secondes.

Photos : © Les Jardins d'Enzo, téléchargées depuis leur site (accord du restaurant requis avant publication).
"""
import argparse
import asyncio
import json
import os
import ssl
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".cache"
BASE = "https://lesjardinsdenzo.fr/wp-content/uploads/"
W, H, FPS, SR = 1080, 1920, 30, 48000
VOIX = "fr-FR-RemyMultilingualNeural"
ORANGE, BRUN, BLANC = (255, 164, 84), (74, 40, 16), (255, 255, 255)
CA = "/root/.ccr/ca-bundle.crt"
SSL = ssl.create_default_context(cafile=CA) if os.path.exists(CA) else ssl.create_default_context()
INTER = subprocess.run(["fc-match", "-f", "%{file}", "Inter:style=Black"],
                       capture_output=True, text=True).stdout

# (phrase lue, mots en couleur, [(photo, centre x départ, centre x arrivée), ...])
SEGMENTS = [
    ("À trente minutes de Toulouse, tu peux manger au bord d'un lac.", {"lac"},
     [("2022/10/GOLF-9.jpg", .36, .62), ("2022/10/GOLF-4-rotated.jpg", .30, .48)]),
    ("Ça s'appelle Les Jardins d'Enzo.", {"jardins", "d'enzo"},
     [("2022/12/PHOTO-2-TERRASSES.jpg", .5, .5)]),
    ("Ici, la spécialité, c'est le canard.", {"canard"},
     [("2022/12/PLAT.jpg", .30, .55)]),
    ("Mais il y a aussi des tapas, des grillades à la braise, et du coulant au chocolat.",
     {"tapas", "braise", "chocolat"},
     [("2023/05/ASSORTIMENT-DE-TAPAS.jpg", .38, .55),
      ("2023/05/314412473_610514534206755_3637004583860928705_n.jpg", .62, .48),
      ("2023/05/COEUR-COULANT-AU-CHOCOLAT.jpg", .42, .55)]),
    ("L'hiver, tu t'installes au coin du feu.", {"feu"},
     [("2023/02/ESPACE-HIVER-2.jpeg", .40, .62), ("2021/09/PHOTO-BAR-4.jpg", .45, .66)]),
    ("L'été, c'est terrasse et piscine.", {"terrasse", "piscine"},
     [("2021/09/TERRASSES.jpg", .55, .42), ("2022/07/COFFRET-JOURNEE.jpeg", .42, .60)]),
    ("Et après le repas, tu fais un golf.", {"golf"},
     [("2022/10/GOLF-3-rotated.jpg", .45, .66)]),
    ("C'est sur réservation. Envoie ça à la personne que tu veux y emmener.", set(), None),
]
# Photo de la piscine en meilleure définition (Tourisme Occitanie, © Le Jardin d'Enzo)
REMPLACE = {"2022/07/COFFRET-JOURNEE.jpeg":
            "https://www.hit-occitanie.com/media/hit/ois/RESMID031V502XRL/images/2-116.jpg"}


def police(taille):
    return ImageFont.truetype(INTER, taille)


def photo(ref):
    CACHE.mkdir(exist_ok=True)
    url = REMPLACE.get(ref, BASE + ref)
    f = CACHE / ref.replace("/", "_")
    if not f.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, context=SSL, timeout=60) as r:
            f.write_bytes(r.read())
    im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    r = max(H * 1.10 / im.height, W * 1.10 / im.width)
    return im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)


def voix(texte, i):
    """Retourne l'audio et l'horodatage de chaque mot."""
    import edge_tts
    import edge_tts.communicate
    edge_tts.communicate._SSL_CTX = SSL
    mp3, wav, mots = CACHE / f"v{i}.mp3", CACHE / f"v{i}.wav", []

    async def go():
        c = edge_tts.Communicate(texte, VOIX, rate="+10%", boundary="WordBoundary",
                                 proxy=os.environ.get("HTTPS_PROXY"))
        with open(mp3, "wb") as f:
            async for m in c.stream():
                if m["type"] == "audio":
                    f.write(m["data"])
                elif m["type"] == "WordBoundary":
                    mots.append((m["offset"] / 1e7, m["duration"] / 1e7))
    asyncio.run(go())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ar", str(SR), "-ac", "1", wav], check=True)
    a = sf.read(wav, dtype="float32")[0]
    debut = max(0, mots[0][0] - .04)
    fin = mots[-1][0] + mots[-1][1] + .16
    return a[int(debut * SR):int(fin * SR)], [o - debut for o, _ in mots]


def voix_fichier(nom):
    """Découpe une prise unique (voix/nom.flac) en segments, avec l'horodatage de chaque mot."""
    a, sr = sf.read(ROOT / "voix" / f"{nom}.flac", dtype="float32")
    assert sr == SR
    temps = json.loads((ROOT / "voix" / f"{nom}.json").read_text())
    out, i, debut = [], 0, 0.0
    for texte, _, _ in SEGMENTS:
        n = len(texte.split())
        fin = temps[i + n] - .06 if i + n < len(temps) else len(a) / sr
        out.append((a[int(debut * SR):int(fin * SR)], [max(0, x - debut) for x in temps[i:i + n]]))
        i, debut = i + n, fin
    assert i == len(temps)
    return out


def musique(duree):
    """Petite boucle de guitare chaleureuse en majeur, synthétisée (aucun droit d'auteur)."""
    rng = np.random.default_rng(3)
    out = np.zeros(int((duree + 3) * SR))
    accords = [(130.81, 261.63, 329.63, 392.0), (110.0, 220.0, 261.63, 329.63),
               (87.31, 220.0, 261.63, 349.23), (98.0, 246.94, 293.66, 392.0)]

    def corde(f, t0, g, d=1.6):
        p = int(SR / f)
        n = int(d * SR)
        x = np.zeros(n)
        b = np.convolve(rng.uniform(-1, 1, p), np.ones(9) / 9, "same")
        for k in range(0, n, p):                      # Karplus-Strong, période par période
            m = min(p, n - k)
            x[k:k + m] = b[:m]
            b = .996 * (.5 * b + .5 * np.roll(b, 1))
        s = int(t0 * SR)
        m = min(n, len(out) - s)
        if m > 0:
            out[s:s + m] += g * x[:m] * np.minimum(1, (n - np.arange(m)) / (.2 * SR))
    pas = 60 / 104 / 2
    for k in range(int(duree / pas) + 1):
        a = accords[(k // 8) % 4]
        t = k * pas
        if k % 8 in (0, 3, 6):
            corde(a[0], t, 1.0)
        corde(a[1 + [0, 1, 2, 1, 2, 1, 0, 2][k % 8]], t, .7)
        if k % 4 == 2:                                # petit shaker
            n = int(.05 * SR)
            s = int(t * SR)
            out[s:s + n] += .06 * rng.normal(size=n) * np.exp(-np.arange(n) / (.012 * SR))
    out = out[:int(duree * SR)]
    out[-int(1.2 * SR):] *= np.linspace(1, 0, int(1.2 * SR))
    return out / np.abs(out).max()


def groupes(texte, temps):
    """Découpe la phrase en groupes courts de sous-titres calés sur la voix."""
    mots = texte.split()
    assert len(mots) == len(temps), (texte, len(mots), len(temps))
    g, cur, t0 = [], [], 0
    for m, t in zip(mots, temps):
        if not cur:
            t0 = t
        cur.append(m)
        if len(" ".join(cur)) >= 13 or m[-1] in ",.":
            g.append((t0, cur))
            cur = []
    if cur:
        g.append((t0, cur))
    return g


def sous_titre(mots, accents, taille=92):
    f = police(taille)
    lignes, cur = [], []
    for m in mots:
        if cur and f.getlength(" ".join(cur + [m])) > 860:
            lignes.append(cur)
            cur = []
        cur.append(m)
    lignes.append(cur)
    im = Image.new("RGBA", (W, 460))
    ombre = Image.new("RGBA", im.size)
    for cible, est_ombre in ((ombre, True), (im, False)):
        d = ImageDraw.Draw(cible)
        for k, l in enumerate(lignes):
            x = (W - f.getlength(" ".join(l))) / 2
            y = 230 + (k - (len(lignes) - 1) / 2) * taille * 1.12
            for m in l:
                net = m.lower().strip(",.")
                c = (0, 0, 0, 230) if est_ombre else (ORANGE if net in accents else BLANC)
                d.text((x, y), m.rstrip(",."), font=f, fill=c, anchor="lm", stroke_width=8 if est_ombre else 0)
                x += f.getlength(m + " ")
    return Image.alpha_composite(ombre.filter(ImageFilter.GaussianBlur(7)), im)


def degrade():
    """Voile sombre en haut et derrière les sous-titres."""
    y = np.linspace(0, 1, H)
    a = 95 * np.clip(1 - y / .18, 0, 1) + 125 * np.exp(-((y - .68) / .16) ** 2)
    v = np.zeros((H, W, 4), np.uint8)
    v[..., 3] = a[:, None]
    return Image.fromarray(v)


def carte_fin():
    im = Image.new("RGB", (W, H), (227, 137, 67))
    ref = "2022/12/loogo.jpg"
    photo(ref)
    logo = ImageOps.grayscale(Image.open(CACHE / ref.replace("/", "_")).convert("RGB")).crop((20, 160, 377, 440))
    logo = logo.resize((785, 616), Image.LANCZOS)
    a = np.asarray(logo, float)
    masque = Image.fromarray((np.clip((a.max() - a - 12) / (a.max() - a.min() - 24), 0, 1) * 255).astype(np.uint8))
    im.paste(BRUN, ((W - 785) // 2, 250), masque)
    d = ImageDraw.Draw(im)
    for y, t, s, c in ((960, "Les Jardins", 128, BLANC), (1090, "d'Enzo", 128, BLANC),
                       (1225, "Francarville, à 30 min de Toulouse", 46, BRUN),
                       (1390, "06 30 54 63 19", 92, BRUN), (1480, "Sur réservation", 50, BRUN)):
        d.text((W / 2, y), t, font=police(s), fill=c, anchor="mm")
    return im


def fenetre(im, cx, zoom):
    w, h = W / zoom, H / zoom
    x = min(max(cx * im.width - w / 2, 0), im.width - w)
    y = (im.height - h) / 2
    return im.transform((W, H), Image.AFFINE, (w / W, 0, x, 0, h / H, y), Image.BICUBIC)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voix", choices=["femme", "homme", "remy"], default="femme")
    choix = ap.parse_args().voix
    CACHE.mkdir(exist_ok=True)
    prises = None if choix == "remy" else voix_fichier(choix)
    plans, titres, sons, t = [], [], [], 0.0
    for i, (texte, accents, photos) in enumerate(SEGMENTS):
        a, temps = prises[i] if prises else voix(texte, i)
        d = len(a) / SR + (.9 if photos is None else 0 if prises else .06)
        g = groupes(texte, temps)
        if photos:
            # change de photo au début d'un groupe de mots quand il y en a plusieurs
            coupes = [0.0] + [min((x for x, _ in g), key=lambda x: abs(x - d * k / len(photos)))
                              for k in range(1, len(photos))] + [d]
            if len(photos) == 3:   # tapas / grillades / chocolat : calé sur les mots
                mots = texte.split()
                coupes = [0.0, temps[mots.index("grillades")] - .1, temps[mots.index("coulant")] - .1, d]
            for k, (p, x0, x1) in enumerate(photos):
                plans.append((t + coupes[k], t + coupes[k + 1], photo(p), x0, x1))
            for k, (t0, mots) in enumerate(g):
                fin = g[k + 1][0] if k + 1 < len(g) else d
                titres.append((t + (t0 if k else 0), t + fin, sous_titre(mots, accents)))
        else:
            plans.append((t, t + d, None, 0, 0))
        sons.append(np.pad(a, (0, int(d * SR) - len(a))))
        t = t + int(d * SR) / SR
    v = np.concatenate(sons)
    v = v / np.abs(v).max()
    m = musique(len(v) / SR)
    for nom, x in (("avec", v * .9 + m * .16), ("sans", v * .9)):
        sf.write(CACHE / f"{choix}-{nom}.wav", x / max(1, np.abs(x).max()) * .95, SR)

    voile, fin = degrade(), carte_fin()
    muet = CACHE / f"{choix}-muet.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "19", "-pix_fmt", "yuv420p", muet], stdin=subprocess.PIPE)
    for n in range(int(len(v) / SR * FPS)):
        t = n / FPS
        a, b, im, x0, x1 = next((p for p in reversed(plans) if p[0] <= t))
        if im is None:
            f = fin
        else:
            p = (t - a) / (b - a)
            punch = .05 * max(0, 1 - (t - a) / .25) ** 2       # léger coup de zoom à la coupe
            f = fenetre(im, x0 + (x1 - x0) * p, 1 + .05 * p + punch)
            f.paste(voile, (0, 0), voile)
            for a, b, s in titres:
                if a <= t < b:
                    e = min(1, (t - a) / .12)
                    if e < 1:
                        z = .86 + .14 * e
                        s2 = s.resize((int(W * z), int(460 * z)), Image.BICUBIC)
                    else:
                        s2 = s
                    f.paste(s2, ((W - s2.width) // 2, 1300 - s2.height // 2), s2)
        ff.stdin.write(f.tobytes())
    ff.stdin.close()
    assert ff.wait() == 0
    for son, nom in (("avec", f"jardins-denzo-{choix}.mp4"), ("sans", f"jardins-denzo-{choix}-sans-musique.mp4")):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", muet, "-i", CACHE / f"{choix}-{son}.wav",
                        "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5", "-ar", "48000", "-c:a", "aac",
                        "-b:a", "192k", "-shortest", "-movflags", "+faststart", ROOT / nom], check=True)
        print(nom)


if __name__ == "__main__":
    main()
