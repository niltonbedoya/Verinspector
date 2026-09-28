from __future__ import annotations

import json
from pathlib import Path

import pdfplumber
from PIL import Image, ImageDraw
from pypdf import PdfReader


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
WORK = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs")


def extract_layout() -> None:
    pages = []
    with pdfplumber.open(SOURCE) as pdf:
        for index, page in enumerate(pdf.pages, start=1):
            words = page.extract_words(
                x_tolerance=1,
                y_tolerance=2,
                keep_blank_chars=False,
                use_text_flow=True,
                extra_attrs=["fontname", "size"],
            )
            text = page.extract_text(x_tolerance=1, y_tolerance=3) or ""
            font_counts: dict[str, int] = {}
            for ch in page.chars:
                key = f"{ch.get('fontname', '?')}|{float(ch.get('size', 0)):.2f}"
                font_counts[key] = font_counts.get(key, 0) + 1
            pages.append(
                {
                    "page": index,
                    "width": float(page.width),
                    "height": float(page.height),
                    "text": text,
                    "word_count": len(words),
                    "words": words,
                    "font_counts": dict(sorted(font_counts.items(), key=lambda item: -item[1])),
                    "image_count": len(page.images),
                    "rect_count": len(page.rects),
                    "curve_count": len(page.curves),
                    "line_count": len(page.lines),
                }
            )

    (WORK / "layout.json").write_text(
        json.dumps(pages, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (WORK / "extracted_text.txt").write_text(
        "\n\n".join(f"===== PAGE {p['page']:02d} =====\n{p['text']}" for p in pages),
        encoding="utf-8",
    )

    summary = {
        "pages": len(pages),
        "total_words": sum(p["word_count"] for p in pages),
        "pages_with_no_text": [p["page"] for p in pages if not p["text"].strip()],
        "per_page": [
            {
                "page": p["page"],
                "words": p["word_count"],
                "images": p["image_count"],
                "fonts": list(p["font_counts"].items())[:5],
            }
            for p in pages
        ],
    }
    (WORK / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def make_contact_sheets() -> None:
    page_files = sorted(WORK.glob("page-*.jpg"))
    thumb_width = 216
    columns = 4
    rows_per_sheet = 4
    margin = 20
    label_height = 28

    for sheet_index in range(0, len(page_files), columns * rows_per_sheet):
        batch = page_files[sheet_index : sheet_index + columns * rows_per_sheet]
        first = Image.open(batch[0]).convert("RGB")
        ratio = thumb_width / first.width
        thumb_height = round(first.height * ratio)
        sheet = Image.new(
            "RGB",
            (
                columns * thumb_width + (columns + 1) * margin,
                rows_per_sheet * (thumb_height + label_height) + (rows_per_sheet + 1) * margin,
            ),
            "white",
        )
        draw = ImageDraw.Draw(sheet)
        for offset, path in enumerate(batch):
            image = Image.open(path).convert("RGB")
            image.thumbnail((thumb_width, thumb_height), Image.Resampling.LANCZOS)
            col = offset % columns
            row = offset // columns
            x = margin + col * (thumb_width + margin)
            y = margin + row * (thumb_height + label_height + margin)
            sheet.paste(image, (x, y + label_height))
            page_number = sheet_index + offset + 1
            draw.text((x, y + 5), f"Página {page_number}", fill="black")
        out = WORK / f"contact_{sheet_index // (columns * rows_per_sheet) + 1:02d}.jpg"
        sheet.save(out, quality=92)


def inspect_forms() -> None:
    reader = PdfReader(SOURCE)
    fields = reader.get_fields() or {}
    annotation_counts = []
    for page in reader.pages:
        annots = page.get("/Annots", [])
        if hasattr(annots, "get_object"):
            annots = annots.get_object()
        annotation_counts.append(len(annots))
    data = {
        "field_names": sorted(fields),
        "page_annotation_counts": annotation_counts,
    }
    (WORK / "forms.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    extract_layout()
    make_contact_sheets()
    inspect_forms()
