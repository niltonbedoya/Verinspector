from __future__ import annotations

import json
import sys
from pathlib import Path


WORK = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs")
sys.path.insert(0, str(WORK / "pydeps"))

import pymupdf  # noqa: E402


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
TARGET_PAGES = (1, 12, 14, 16, 20, 28, 31, 34, 36, 47, 52, 56, 58, 64)


def main() -> None:
    out_dir = WORK / "target_images"
    out_dir.mkdir(parents=True, exist_ok=True)
    document = pymupdf.open(SOURCE)
    manifest = []
    for page_number in TARGET_PAGES:
        page = document[page_number - 1]
        infos = page.get_image_info(xrefs=True)
        for image_index, info in enumerate(infos, start=1):
            xref = int(info.get("xref", 0))
            if xref <= 0:
                continue
            extracted = document.extract_image(xref)
            extension = extracted["ext"]
            path = out_dir / f"p{page_number:02d}_img{image_index:02d}_xref{xref}.{extension}"
            path.write_bytes(extracted["image"])
            manifest.append(
                {
                    "page": page_number,
                    "image_index": image_index,
                    "xref": xref,
                    "bbox": [round(float(value), 3) for value in info["bbox"]],
                    "width": int(info["width"]),
                    "height": int(info["height"]),
                    "path": str(path),
                }
            )
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
