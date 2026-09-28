from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw


SPEC = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs\figure_overlay_specs.json")
OUT = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs\agent_layout\spec_guides")
OUT.mkdir(parents=True, exist_ok=True)
data = json.loads(SPEC.read_text(encoding="utf-8"))

for image_spec in data["images"]:
    source = Path(image_spec["path"])
    image = Image.open(source).convert("RGB")
    draw = ImageDraw.Draw(image)
    for zone in image_spec["zones"]:
        draw.rectangle(zone["rectangle"], outline=(255, 0, 255), width=1)
    target = OUT / f"zones_{source.stem}.png"
    image.save(target)
    print(target)
