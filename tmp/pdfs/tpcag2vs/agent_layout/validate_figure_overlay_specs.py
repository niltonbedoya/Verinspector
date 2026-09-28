from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image


SPEC = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs\figure_overlay_specs.json")
data = json.loads(SPEC.read_text(encoding="utf-8"))
assert data["coordinate_system"].startswith("pixel coordinates")
assert len(data["images"]) == 11

ids = set()
total = 0
for image_spec in data["images"]:
    path = Path(image_spec["path"])
    assert path.exists(), path
    with Image.open(path) as image:
        assert image.size == (image_spec["width"], image_spec["height"]), (path, image.size)
    width, height = image_spec["width"], image_spec["height"]
    for zone in image_spec["zones"]:
        total += 1
        assert zone["id"] not in ids, zone["id"]
        ids.add(zone["id"])
        assert set(("source_text", "rectangle", "text_es", "font_size_px", "bold", "italic", "color", "align")) <= set(zone)
        x0, y0, x1, y1 = zone["rectangle"]
        assert all(isinstance(value, int) for value in zone["rectangle"]), zone
        assert 0 <= x0 < x1 <= width, (path.name, zone["id"], zone["rectangle"], width)
        assert 0 <= y0 < y1 <= height, (path.name, zone["id"], zone["rectangle"], height)
        assert zone["font_size_px"] > 0
        assert isinstance(zone["bold"], bool) and isinstance(zone["italic"], bool)
        assert re.fullmatch(r"#[0-9A-F]{6}", zone["color"]), zone["color"]
        assert zone["align"] in {"left", "center", "right"}
        if "rotation" in zone:
            assert zone["rotation"] in {-90, 0, 90}
        assert zone["text_es"].strip()

ad = next(item for item in data["images"] if item["page"] == 64)
assert len(ad["zones"]) == 8
assert {zone["id"] for zone in ad["zones"]} == {
    "p64_title",
    "p64_subtitle",
    "p64_bullet1",
    "p64_bullet2",
    "p64_bullet3",
    "p64_bullet4",
    "p64_bullet5",
    "p64_bullet6",
}
print(f"valid images={len(data['images'])} zones={total} unique_ids={len(ids)}")
