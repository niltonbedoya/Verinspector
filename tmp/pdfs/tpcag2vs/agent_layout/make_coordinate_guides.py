from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


SOURCE = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs\target_images")
OUT = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs\agent_layout\coordinate_guides")
OUT.mkdir(parents=True, exist_ok=True)

targets = [
    "p12_img01_xref58.png",
    "p16_img01_xref70.jpeg",
    "p28_img01_xref104.png",
    "p31_img01_xref112.jpeg",
    "p31_img02_xref114.jpeg",
    "p34_img01_xref1372.png",
    "p36_img01_xref130.jpeg",
    "p47_img01_xref162.png",
    "p52_img01_xref176.png",
    "p56_img01_xref188.png",
    "p64_img01_xref216.jpeg",
]

font = ImageFont.load_default()
for name in targets:
    src = Image.open(SOURCE / name).convert("RGB")
    w, h = src.size
    margin = 42
    canvas = Image.new("RGB", (w + margin * 2, h + margin * 2), "white")
    canvas.paste(src, (margin, margin))
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for x in range(0, w + 1, 50):
        cx = margin + x
        draw.line((cx, margin, cx, margin + h), fill=(255, 0, 255, 55), width=1)
        draw.text((cx + 2, 4), str(x), fill=(0, 0, 0, 255), font=font)
        draw.text((cx + 2, margin + h + 5), str(x), fill=(0, 0, 0, 255), font=font)
    for y in range(0, h + 1, 50):
        cy = margin + y
        draw.line((margin, cy, margin + w, cy), fill=(0, 160, 255, 55), width=1)
        draw.text((3, cy + 2), str(y), fill=(0, 0, 0, 255), font=font)
        draw.text((margin + w + 5, cy + 2), str(y), fill=(0, 0, 0, 255), font=font)
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    canvas.save(OUT / f"guide_{Path(name).stem}.jpg", quality=94)
    print(name, w, h)
