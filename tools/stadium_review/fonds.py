"""Dessine les fonds lointains des stades : ce qu'aucune image d'époque ne montre.

Les carreaux de sol se raccordent sur leurs quatre bords. La caméra du jeu regarde toujours vers
le bas, de 15 à 65 degrés : elle voit donc surtout ce qui s'étend sous le stade, rarement l'horizon.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw

K = 2                                                   # dessin deux fois plus grand, puis réduit


def bruit(h, w, echelle, graine, pente=2.2):
    """Nuage de valeurs entre 0 et 1, sans raccord visible ; `echelle` : taille des taches, en pixels."""
    hasard = np.random.default_rng(graine)
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    f = np.hypot(fy, fx)
    spectre = np.fft.rfft2(hasard.standard_normal((h, w))) / (1 + (f * echelle) ** pente)
    spectre[0, 0] = 0
    v = np.fft.irfft2(spectre, (h, w))
    rang = np.argsort(np.argsort(v.ravel())).reshape(h, w)
    return (rang / (h * w - 1)).astype(np.float32)


def rampe(v, *paliers):
    """Couleur d'une valeur : paliers (seuil, (r, v, b)) croissants."""
    x = [p[0] for p in paliers]
    return np.dstack([np.interp(v, x, [p[1][i] for p in paliers]) for i in range(3)]).astype(np.float32)


def peinture(image, rayon=4):
    """Filtre de Kuwahara : aplats aux bords nets, comme des coups de pinceau. L'image se raccorde encore."""
    m = rayon * 2
    im = cv2.copyMakeBorder(image.astype(np.float32), m, m, m, m, cv2.BORDER_WRAP)
    n = rayon + 1
    gris = im.mean(2)
    moyenne = cv2.boxFilter(im, -1, (n, n))
    carre = cv2.boxFilter(gris * gris, -1, (n, n)) - cv2.boxFilter(gris, -1, (n, n)) ** 2
    d = rayon // 2
    choix, mieux = None, None
    for dy in (-d, d):
        for dx in (-d, d):
            c, e = np.roll(moyenne, (dy, dx), (0, 1)), np.roll(carre, (dy, dx), (0, 1))
            if choix is None:
                choix, mieux = c.copy(), e.copy()
            else:
                ou = e < mieux
                choix[ou], mieux[ou] = c[ou], e[ou]
    return choix[m:-m, m:-m]


def opaque(rgb):
    return np.dstack([rgb, np.full(rgb.shape[:2], 255, np.float32)])


class Carreau:
    """Toile dont les dessins débordent d'un bord à l'autre."""

    def __init__(self, fond):
        self.h, self.w = fond.shape[:2]
        self.im = Image.fromarray(np.clip(fond[..., :3], 0, 255).astype(np.uint8)).resize((self.w * K, self.h * K), Image.BICUBIC).convert('RGB')

    def pose(self, calque, x, y):
        """Colle un dessin RGBA (déjà à l'échelle K) centré en (x, y), avec ses copies de l'autre côté."""
        x, y = int(x * K - calque.width / 2), int(y * K - calque.height / 2)
        for dx in (-self.w * K, 0, self.w * K):
            for dy in (-self.h * K, 0, self.h * K):
                a, b = x + dx, y + dy
                if a < self.w * K and b < self.h * K and a + calque.width > 0 and b + calque.height > 0:
                    self.im.paste(calque, (a, b), calque)

    def fini(self):
        return opaque(np.asarray(self.im.resize((self.w, self.h), Image.LANCZOS), np.float32))


def toile(l, h):
    im = Image.new('RGBA', (int(l * K), int(h * K)), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def rond(d, x, y, rx, ry, c):
    d.ellipse(((x - rx) * K, (y - ry) * K, (x + rx) * K, (y + ry) * K), fill=c)


def voile(im, couleur, part):
    """Brume : rapproche le dessin d'une couleur sans toucher à sa transparence."""
    a = np.asarray(im, np.float32).copy()
    a[..., :3] = a[..., :3] * (1 - part) + np.array(couleur) * part
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def nuage(hasard, l, h, tons=((255, 255, 255), (226, 242, 254), (178, 218, 247)), plat=True, visage=None):
    """Cumulus en boules ; `plat` : base droite, sinon vu de dessus. Trois tons, du soleil à l'ombre."""
    n = int(8 + l / 40)
    x = np.linspace(0, 1, n) + hasard.uniform(-.02, .02, n)
    bosse = np.sin(np.pi * np.clip(x, .04, .96)) ** .7
    r = (.13 + .13 * bosse) * hasard.uniform(.75, 1.25, n)
    y = -.5 * bosse * hasard.uniform(.3, 1, n) if plat else hasard.uniform(-.3, .3, n) * bosse
    # Une seconde rangée remplit le corps.
    x, y, r = np.r_[x, x[1:-1:2]], np.r_[y, np.zeros(len(x[1:-1:2]))], np.r_[r, r[1:-1:2] * .9]
    x, y, r = x * l, y * h, r * h
    # Le dessin entier, ombre comprise, tient dans la toile.
    g, d_, b, f = (x - r).min(), (x + r * 1.1).max(), (y - r * 1.1).min(), (y + r * 1.2).max()
    k = min(l / (d_ - g), h / (f - b)) * .98
    x, y, r = (x - g) * k + (l - (d_ - g) * k) / 2, (y - b) * k + (h - (f - b) * k) / 2, r * k
    im, d = toile(l, h)
    for decale, part, c in ((.18, 1.0, tons[2]), (.0, .97, tons[1]), (-.14, .74, tons[0])):
        for a, b, q in zip(x, y, r):
            rond(d, a + decale * q * .5, b + decale * q, q * part, q * part, (*c, 255))
    if plat:
        a = np.asarray(im).copy()
        bas = (y + r * .55).max() * K
        a[..., 3] = (a[..., 3] * np.clip((bas - np.arange(a.shape[0])) / 6, 0, 1)[:, None]).astype(np.uint8)
        im = Image.fromarray(a, 'RGBA')
        d = ImageDraw.Draw(im)
    if visage:
        x, y, r = l * .5, h * .58, h * .2
        for s in (-1, 1):
            rond(d, x + s * r * .62, y, r * .15, r * .22, (*visage, 255))
            rond(d, x + s * r * 1.05, y + r * .34, r * .24, r * .14, (255, 190, 208, 255))
        d.arc(((x - r * .36) * K, (y - r * .05) * K, (x + r * .36) * K, (y + r * .5) * K), 20, 160, fill=(*visage, 255), width=int(r * .12 * K))
    return im


def palme(d, x, y, angle, l, large, clair, sombre, nervure, dents=20, courbe=.25):
    """Une feuille de palmier : nervure courbe et folioles fines, éclairées d'un seul côté."""
    t = np.linspace(0, 1, dents)
    a = angle + courbe * t ** 1.4
    px = x + np.cumsum(np.r_[0, np.cos(a[1:])]) * l / (dents - 1)
    py = y + np.cumsum(np.r_[0, np.sin(a[1:])]) * l / (dents - 1)
    pas = l / (dents - 1)
    for cote, teinte in ((1, sombre), (-1, clair)):
        for i in range(2, dents):
            r = large * (1.1 - .55 * t[i]) * min(1, (i - 1) / 4)
            b = a[i] + cote * (1.05 - .62 * t[i])
            u, v = np.cos(a[i]) * pas * .62, np.sin(a[i]) * pas * .62
            q = [(px[i] - u, py[i] - v), (px[i] + u, py[i] + v),
                 (px[i] + np.cos(b) * r * .6 + u * .5, py[i] + np.sin(b) * r * .6 + v * .5), (px[i] + np.cos(b) * r, py[i] + np.sin(b) * r)]
            d.polygon([(m * K, n * K) for m, n in q], fill=(*teinte, 255))
    d.line([(u * K, v * K) for u, v in zip(px, py)], fill=(*nervure, 255), width=max(1, int(large * .05 * K)))


def teintes(base, clair=1.22, sombre=.74):
    b = np.array(base, float)
    c = lambda v: tuple(int(x) for x in np.clip(v, 0, 255))
    return c(b * clair + 8), c(b * sombre), c(b * .58)


def couronne(hasard, taille, base, feuilles=11):
    """Cime de palmier vue de dessus."""
    im, d = toile(taille, taille)
    clair, sombre, nervure = teintes(base)
    m = taille / 2
    for anneau, (part, k) in enumerate(((1.0, .84), (.72, 1.0))):
        for i in range(feuilles - 3 * anneau):
            a = (i + .5 * anneau) * 2 * np.pi / (feuilles - 3 * anneau) + hasard.uniform(-.16, .16)
            f = lambda c: tuple(int(v * k) for v in c)
            palme(d, m, m, a, m * .8 * part * hasard.uniform(.84, 1), m * .3, f(clair), f(sombre), f(nervure), courbe=hasard.uniform(-.35, .35))
    rond(d, m, m, m * .07, m * .07, (*nervure, 255))
    return im


def bouquet(hasard, l, h, base, feuilles=15):
    """Touffe de palmes qui retombent, vue de face ; le pied est au milieu du bas."""
    im, d = toile(l, h)
    clair, sombre, nervure = teintes(base)
    for i in range(feuilles):
        # Les plus basses d'abord, les plus droites devant.
        t = (1 - i / (feuilles - 1)) * (1 if i % 2 else -1)
        k = .62 + .5 * i / (feuilles - 1)
        f = lambda c: tuple(int(min(255, v * k)) for v in c)
        a = -np.pi / 2 + t * hasard.uniform(.7, 1.0) + .12 * np.cos(i * 1.7)
        palme(d, l / 2 + t * l * .04, h * .99, a, min(h * .9, l * .5) * hasard.uniform(.7, 1), h * .15, f(clair), f(sombre), f(nervure),
              dents=30, courbe=(np.sign(t) or (1 if hasard.random() < .5 else -1)) * hasard.uniform(.6, 1.2))
    return im


def tronc(hasard, l, h, base, lien=(236, 224, 190)):
    """Tronc noueux avec ses liens de corde."""
    im, d = toile(l, h)
    clair, sombre, nervure = teintes(base)
    y = np.linspace(0, h, 40)
    milieu = l * .5 + l * .1 * np.sin(y / h * 5 + hasard.uniform(0, 6))
    r = l * (.2 + .05 * np.sin(y / h * 11 + 1)) * (1 + .25 * (y / h) ** 3)
    bande = lambda a, b: [(u * K, v * K) for u, v in zip(milieu + a * r, y)] + [(u * K, v * K) for u, v in list(zip(milieu + b * r, y))[::-1]]
    d.polygon(bande(-1, 1), fill=(*[int(v) for v in base], 255))
    d.polygon(bande(-1, -.45), fill=(*clair, 255))
    d.polygon(bande(.4, 1), fill=(*sombre, 255))
    for i in range(7):
        j = hasard.integers(2, 34)
        d.line([((milieu[j + q] + (hasard.uniform(-.4, .5)) * r[j]) * K, y[j + q] * K) for q in range(4)], fill=(*nervure, 255), width=int(l * .018 * K))
    for part in (.3, .62):
        j = int(part * 39)
        for q in range(4):
            v = y[j] + q * l * .07
            d.line(((milieu[j] - r[j] * 1.08) * K, (v + l * .03) * K, (milieu[j] + r[j] * 1.08) * K, v * K), fill=(*(lien if q % 2 else tuple(int(u * .8) for u in lien)), 255), width=int(l * .06 * K))
    return im


def flou(im, r):
    a = np.asarray(im, np.float32)
    a = np.dstack([a[..., :3] * a[..., 3:] / 255, a[..., 3:]])
    a = cv2.GaussianBlur(a, (0, 0), r * K)
    a[..., :3] *= 255 / np.maximum(a[..., 3:], 1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def semis(hasard, n, h, w, ecart):
    """Places régulières mais pas alignées, à `ecart` pixels au moins, d'un bord à l'autre."""
    pris = []
    for _ in range(n * 60):
        if len(pris) == n:
            break
        x, y = hasard.uniform(0, w), hasard.uniform(0, h)
        if all(np.hypot(min(abs(x - a), w - abs(x - a)), min(abs(y - b), h - abs(y - b))) > ecart for a, b in pris):
            pris.append((x, y))
    return pris


def mer_de_nuages(graine=7, c=1024):
    """Sain Ballotin : sous la mare suspendue, des nuages en boules et de grands nénuphars sur une eau claire."""
    hasard = np.random.default_rng(graine)
    v = bruit(c, c, 260, graine)
    eau = rampe(v, (0, (70, 196, 246)), (.45, (104, 214, 250)), (.75, (126, 232, 236)), (1, (176, 214, 255)))
    fines = bruit(c, c, 46, graine + 1)
    eau += ((fines > .8) * 1.0)[..., None] * np.array([16, 12, 6])
    t = Carreau(peinture(eau, 6))
    # Reflets en arcs, comme ceux de la mare.
    for x, y in semis(hasard, 26, c, c, 120):
        r = hasard.uniform(26, 60)
        im, d = toile(r * 2.4, r * 2.4)
        a = hasard.integers(0, 360)
        for q, e in ((1, 110), (.72, 90)):
            d.arc((r * (1.2 - q) * K, r * (1.2 - q) * K, r * (1.2 + q) * K, r * (1.2 + q) * K), a, a + e, fill=(206, 244, 255, 150), width=int(3 * K))
        t.pose(im, x, y)
    for x, y in semis(hasard, 20, c, c, 150):
        r = hasard.uniform(36, 80)
        im, d = toile(r * 2.3, r * 2.3)
        m = r * 1.15
        rond(d, m + r * .08, m + r * .12, r, r, (38, 150, 206, 90))
        rond(d, m, m, r, r, (40, 236, 232, 255))
        rond(d, m, m, r * .74, r * .74, (46, 172, 160, 255))
        rond(d, m - r * .08, m - r * .09, r * .54, r * .5, (66, 190, 174, 255))
        a = hasard.uniform(0, 6.3)
        d.polygon([(u * K, w * K) for u, w in ((m, m), (m + np.cos(a) * r * 1.1, m + np.sin(a) * r * 1.1), (m + np.cos(a + .42) * r * 1.1, m + np.sin(a + .42) * r * 1.1))], fill=(96, 210, 246, 255))
        if hasard.random() < .5:
            for g in range(5):
                b = g * 1.2566 + .3
                rond(d, m + np.cos(b) * r * .24, m + np.sin(b) * r * .24, r * .2, r * .2, (255, 226, 238, 255))
            rond(d, m, m, r * .13, r * .13, (255, 250, 236, 255))
        t.pose(im, x, y)
    # Nuages : les plus bas pâles et bleutés, les plus hauts blancs, avec leur ombre sur l'eau.
    for rang, (n, l0, l1, tons, ecart) in enumerate(((8, 240, 360, ((198, 232, 252), (176, 220, 250), (150, 204, 246)), 190),
                                                     (7, 280, 440, ((244, 250, 255), (216, 236, 254), (178, 214, 248)), 240),
                                                     (4, 250, 380, ((255, 255, 255), (255, 232, 242), (222, 212, 250)), 300))):
        for x, y in semis(hasard, n, c, c, ecart):
            l = hasard.uniform(l0, l1)
            im = nuage(hasard, l, l * .72, tons, plat=False)
            ombre = np.asarray(im).copy()
            ombre[..., :3] = (58, 160, 222)
            ombre[..., 3] = (ombre[..., 3] * .3).astype(np.uint8)
            t.pose(flou(Image.fromarray(ombre, 'RGBA'), 5), x + 26, y + 46)
            t.pose(im, x, y)
    for x, y in semis(hasard, 90, c, c, 40):
        im, d = toile(12, 12)
        rond(d, 6, 6, 4, 2.6, (255, 214, 228, 255))
        t.pose(im, x, y)
    return t.fini()


def sous_bois(graine=5, c=1024):
    """Forêt Sadida : des cimes de palmiers qui sortent de la brume, loin sous la clairière."""
    hasard = np.random.default_rng(graine)
    v = bruit(c, c, 240, graine)
    sol = rampe(v, (0, (96, 142, 112)), (.35, (140, 182, 150)), (.7, (196, 216, 206)), (1, (232, 232, 240)))
    t = Carreau(peinture(sol, 8))
    brume = np.array([206, 222, 214])
    verts = [(70, 122, 84), (92, 146, 86), (58, 108, 92), (118, 160, 92), (80, 132, 108)]
    for n, t0, t1, loin, ecart in ((34, 120, 190, .62, 96), (24, 170, 260, .4, 140), (15, 230, 330, .2, 205)):
        for x, y in semis(hasard, n, c, c, ecart):
            l = hasard.uniform(t0, t1)
            im = couronne(hasard, l, verts[hasard.integers(len(verts))], feuilles=int(hasard.integers(9, 13)))
            ombre = np.asarray(im).copy()
            ombre[..., :3] = (46, 84, 74)
            ombre[..., 3] = (ombre[..., 3] * .34 * (1 - loin)).astype(np.uint8)
            t.pose(flou(Image.fromarray(ombre, 'RGBA'), 5), x + 14, y + 26)
            t.pose(voile(im, brume, loin), x, y)
        # Une nappe de brume entre deux étages.
        a = np.asarray(t.im.resize((c, c), Image.LANCZOS), np.float32)
        m = np.clip((bruit(c, c, 200, graine + n) - .58) / .42, 0, 1)[..., None] * .8
        a = a * (1 - m) + np.array([232, 234, 240]) * m
        t = Carreau(a)
    return t.fini()


def mer_glacee(graine=11, c=1024):
    """Frigost : mer bleu vif en longues touches, plaques de banquise aux bords turquoise."""
    hasard = np.random.default_rng(graine)
    # Touches couchées : un bruit étiré en largeur.
    v = cv2.resize(bruit(c, c // 4, 60, graine), (c, c), interpolation=cv2.INTER_CUBIC)
    v = .7 * v + .3 * bruit(c, c, 300, graine + 1)
    eau = rampe(v, (.1, (18, 92, 196)), (.4, (34, 122, 222)), (.62, (62, 148, 232)), (.9, (110, 182, 242)))
    t = Carreau(peinture(eau, 6))
    for n, r0, r1, ecart in ((9, 60, 120, 230), (20, 22, 46, 90), (40, 6, 15, 40)):
        for x, y in semis(hasard, n, c, c, ecart):
            r = hasard.uniform(r0, r1)
            k = int(hasard.integers(7, 11))
            a = np.sort(hasard.uniform(0, 2 * np.pi / k * .7, k) + np.arange(k) * 2 * np.pi / k)
            q = np.stack([np.cos(a) * r * hasard.uniform(.78, 1.1, k), np.sin(a) * r * .8 * hasard.uniform(.78, 1.1, k)], 1)
            im, d = toile(r * 2.6, r * 2.6)
            m = r * 1.3
            for dy, e, couleur in ((r * .26, 1.06, (28, 104, 206, 150)), (r * .14, 1.0, (74, 196, 226, 255)), (r * .07, 1.0, (166, 226, 244, 255)), (0, 1.0, (250, 253, 255, 255))):
                d.polygon([((m + u * e) * K, (m + w * e + dy) * K) for u, w in q], fill=couleur)
            d.polygon([((m + u * .62 - r * .1) * K, (m + w * .5 - r * .1) * K) for u, w in q], fill=(228, 242, 252, 255))
            t.pose(im, x, y)
    return t.fini()


def prairie(graine=9, c=1024):
    """Bonta : l'herbe sombre des alentours, ses allées dallées et ses massifs."""
    hasard = np.random.default_rng(graine)
    v = .6 * bruit(c, c, 190, graine) + .4 * bruit(c, c, 30, graine + 1)
    herbe = rampe(v, (.15, (34, 72, 22)), (.45, (52, 98, 28)), (.7, (72, 120, 32)), (.95, (104, 146, 42)))
    t = Carreau(peinture(herbe, 6))
    for x, y in semis(hasard, 34, c, c, 74):
        im, d = toile(90, 70)
        for _ in range(int(hasard.integers(3, 7))):
            a, b, r = hasard.uniform(20, 70), hasard.uniform(18, 52), hasard.uniform(7, 15)
            rond(d, a + 2, b + 4, r, r * .8, (36, 62, 22, 255))
            rond(d, a, b, r, r * .78, (172, 156, 104, 255))
            rond(d, a - 1, b - 2, r * .8, r * .56, (202, 186, 130, 255))
        t.pose(im, x, y)
    for x, y in semis(hasard, 26, c, c, 110):
        r = hasard.uniform(26, 52)
        base = [(52, 104, 34), (70, 124, 40), (40, 90, 46)][hasard.integers(3)]
        clair, sombre, fonce = teintes(base)
        im = nuage(hasard, r * 2.4, r * 2, (clair, base, fonce), plat=False)
        t.pose(im, x, y)
    return t.fini()
