"""Cut the characters out of the supplied sheets and match captures."""

from pathlib import Path

import cv2
import numpy as np

root = Path(__file__).resolve().parents[2] / "assets/site/restoration"
# Exact field sheet crop regions excluding adjacent players
frames = {
    11: (2, 670, 33, 145, 320),
    12: (2, 551, 2, 138, 350),
    61: (1, 444, 8, 145, 343),
    131: (3, 480, 392, 95, 300),
    62: (1, 300, 45, 164, 305),
    71: (1, 735, 55, 119, 296),
    72: (1, 610, 46, 124, 305),
    101: (1, 458, 390, 128, 305),
    102: (1, 298, 355, 160, 341),
    111: (1, 697, 365, 145, 331),
    112: (1, 600, 390, 134, 306),
    81: (2, 460, 40, 104, 311),
    82: (2, 340, 50, 122, 301),
    31: (2, 440, 378, 137, 323),
    21: (2, 705, 382, 111, 312),
    22: (2, 555, 360, 163, 335),
    41: (3, 705, 389, 117, 302),
    51: (3, 686, 15, 129, 335),
    52: (3, 574, 15, 117, 333),
    121: (3, 474, 62, 93, 288),
    122: (3, 299, 8, 175, 342),
    132: (3, 349, 383, 132, 309),
}
feet = {501: 275, 505: 340, 506: 308, 509: 273, 511: 241, 516: 265, 92: 253}


def silhouette(m, *, detached_wings=False):
    _, labels, stats, _ = cv2.connectedComponentsWithStats(m.astype("uint8"), 8)
    if len(stats) < 2:
        raise ValueError("No character detected")
    a = (labels == np.argmax(stats[1:, 4]) + 1).astype("uint8")
    if detached_wings:
        # The lower Eniripsa wing floats a few pixels off the shoulder.
        # Include detached equipment above the waist, leaving the shadow out.
        for idx, (x, y, w, h, area) in enumerate(stats[1:], 1):
            if y + h < m.shape[0] * 0.62 and area > 25:
                a[labels == idx] = 1
    cv2.drawContours(
        a, cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0], -1, 1, -1
    )
    return a.astype(bool)


def source(id):
    if id in frames:
        n, x, y, w, h = frames[id]
        a = cv2.imread(str(root / f"field-classes-{n}.webp"))[
            y : y + h, x : x + w, ::-1
        ].copy()
        mask = a.min(2) < 247
        mask[-85:] = (a[-85:].min(2) < 105) | (np.ptp(a[-85:], axis=2) > 27)
        # Separate close hair tufts on the original sheets.
        # Diagonal cuts in the white gaps, in the coordinates of each crop.
        yy, xx = np.indices((h, w))
        if id == 62:
            mask[(yy < 65) & (xx > 125 + 0.53 * yy)] = False
        if id == 61:
            mask[(yy > 79) & (xx < 0.80 * (yy - 79)) & (yy < 121)] = False
        if id == 11:
            mask[(yy > 68) & (xx < 21)] = False
        if id == 12:
            mask[(yy < 85) & (xx > 104 + 0.36 * yy)] = False
        if id == 112:
            mask[(yy < 37) & (xx > 85) & (yy < 9.6 + 0.6 * (xx - 90))] = False
            mask[(yy < 38) & (xx > 121) & (yy < 29 + 1.2 * (xx - 121))] = False
            mask[(yy < 50) & (xx > 128)] = False
        if id == 111:
            mask[(yy > 45) & ((xx < 20) | (xx < 31) & (yy > 41.2 + 0.6 * xx))] = False
            mask[(yy > 33) & (xx < 13)] = False
            mask[(yy > 61) & (xx < 32)] = False
        if id == 31:
            mask[(yy < 57) & (xx > 126)] = False
        if id == 22:
            mask[(yy > 56) & (xx < 14)] = False
            mask[(yy < 70) & (xx > 135 + 0.8 * (yy - 35))] = False
        if id == 52:
            mask[(yy < 80) & (xx > 112)] = False
        mask = cv2.morphologyEx(
            mask.astype("uint8"), cv2.MORPH_CLOSE, np.ones((3, 3), "uint8")
        )
    else:
        file = "roublard-2" if id == 92 else f"hero-{id}"
        a = cv2.imread(str(root / "field-references" / f"{file}.png"))[
            :, :, ::-1
        ].copy()
        h, w = a.shape[:2]
        bg = a[:, :4].mean(1)
        if id in (505, 509, 92):
            bg = a[:, -5:].mean(1)
        mask = np.max(abs(a.astype(float) - bg[:, None]), axis=2) > 24
        y = feet[id]
        mask[y:] = False
        if id == 505:
            mask[:13, :54] = False
            mask[88:164, 163:] = False
        if id == 509:
            mask[40:70, 111:] = False
        yy, xx = np.indices((h, w))
        mask[(yy > y - 55) & ((xx < w * 0.30) | (xx > w * 0.75))] = False
        mask[(yy > y - 34) & (a.min(2) > 145)] = False
        # Bound the part of the ground marker intersecting the studs.
        foot = {
            501: (50, 96, 226),
            505: (87, 153, 279),
            506: (53, 115, 238),
            509: (48, 97, 225),
            511: (49, 94, 189),
            516: (65, 116, 209),
            92: (64, 115, 209),
        }
        l, r, t = foot[id]
        mask[t:, :l] = False
        mask[t:, r:] = False
        mask[y - 21 :] &= a[y - 21 :].min(2) < 72
        mask = cv2.morphologyEx(
            mask.astype("uint8"), cv2.MORPH_CLOSE, np.ones((3, 3), "uint8")
        )
    return a, silhouette(mask)
