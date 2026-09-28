from __future__ import annotations

import json
import sys
from pathlib import Path


WORK = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs")
sys.path.insert(0, str(WORK / "pydeps"))

import pymupdf  # noqa: E402


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")


def serializable_span(span: dict) -> dict:
    return {
        "text": span.get("text", ""),
        "bbox": [round(float(v), 3) for v in span.get("bbox", ())],
        "origin": [round(float(v), 3) for v in span.get("origin", ())],
        "font": span.get("font", ""),
        "size": round(float(span.get("size", 0)), 3),
        "flags": int(span.get("flags", 0)),
        "char_flags": int(span.get("char_flags", 0)),
        "color": int(span.get("color", 0)),
        "alpha": int(span.get("alpha", 255)),
        "ascender": round(float(span.get("ascender", 0)), 3),
        "descender": round(float(span.get("descender", 0)), 3),
    }


def main() -> None:
    document = pymupdf.open(SOURCE)
    pages = []
    for page_index, page in enumerate(document, start=1):
        data = page.get_text("dict", sort=False)
        blocks = []
        for block_index, block in enumerate(data.get("blocks", [])):
            item = {
                "id": f"p{page_index:02d}_b{block_index:03d}",
                "number": int(block.get("number", block_index)),
                "type": int(block.get("type", -1)),
                "bbox": [round(float(v), 3) for v in block.get("bbox", ())],
            }
            if item["type"] == 0:
                lines = []
                for line in block.get("lines", []):
                    lines.append(
                        {
                            "bbox": [round(float(v), 3) for v in line.get("bbox", ())],
                            "wmode": int(line.get("wmode", 0)),
                            "dir": [round(float(v), 3) for v in line.get("dir", ())],
                            "spans": [serializable_span(span) for span in line.get("spans", [])],
                        }
                    )
                item["lines"] = lines
                item["text"] = "\n".join(
                    "".join(span.get("text", "") for span in line.get("spans", []))
                    for line in block.get("lines", [])
                )
            else:
                item.update(
                    {
                        "width": int(block.get("width", 0)),
                        "height": int(block.get("height", 0)),
                        "ext": block.get("ext", ""),
                        "colorspace": int(block.get("colorspace", 0)),
                        "xres": int(block.get("xres", 0)),
                        "yres": int(block.get("yres", 0)),
                    }
                )
            blocks.append(item)
        pages.append(
            {
                "page": page_index,
                "rect": [round(float(v), 3) for v in page.rect],
                "rotation": page.rotation,
                "blocks": blocks,
            }
        )

    (WORK / "pymupdf_blocks.json").write_text(
        json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    compact = []
    for page in pages:
        compact.append(f"===== PAGE {page['page']:02d} =====")
        for block in page["blocks"]:
            if block["type"] == 0 and block.get("text", "").strip():
                compact.append(f"[{block['id']}] bbox={block['bbox']}")
                compact.append(block["text"])
                compact.append("")
    (WORK / "blocks_readable.txt").write_text("\n".join(compact), encoding="utf-8")


if __name__ == "__main__":
    main()
