"""Ảnh dòng "nét viết" tất định cho test tương đương VietOCR (chỉ vẽ nét bằng PIL, không font, không ảnh thật)."""
from __future__ import annotations

import random

from PIL import Image, ImageDraw


def synth_line(seed: int, strokes: int = 6, width: int = 260, height: int = 48):
    rng = random.Random(seed)
    img = Image.new("RGB", (width, height), (250, 250, 246))
    d = ImageDraw.Draw(img)
    x = 8
    for _ in range(strokes):
        pts = [(x + rng.randint(0, 8), rng.randint(10, height - 10))]
        for _ in range(rng.randint(2, 5)):
            pts.append((pts[-1][0] + rng.randint(3, 12), rng.randint(8, height - 8)))
        d.line(pts, fill=(30, 40, 150), width=3)
        x = pts[-1][0] + rng.randint(6, 16)
        if x > width - 30:
            break
    for k in range(8, width - 8, 9):   # dải chấm in sẵn
        d.point((k, height - 9), fill=(20, 20, 20))
    return img


SEEDS = (1, 2, 3, 5, 8, 13)
