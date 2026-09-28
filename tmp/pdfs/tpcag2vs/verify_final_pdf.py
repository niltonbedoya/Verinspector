from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path


WORK = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs")
sys.path.insert(0, str(WORK / "pydeps"))

import pymupdf  # noqa: E402


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
FINAL = Path(r"D:\ABAIFolder\Verinspector\output\pdf\TPCAG2VS_es.pdf")


def link_signature(document: pymupdf.Document) -> list[int]:
    return [len(page.get_links()) for page in document]


def widget_signature(document: pymupdf.Document) -> list[int]:
    return [sum(1 for _widget in (page.widgets() or ())) for page in document]


def main() -> None:
    source = pymupdf.open(SOURCE)
    final = pymupdf.open(FINAL)

    assert final.page_count == source.page_count == 64
    source_sizes = [(round(page.rect.width, 3), round(page.rect.height, 3)) for page in source]
    final_sizes = [(round(page.rect.width, 3), round(page.rect.height, 3)) for page in final]
    assert final_sizes == source_sizes
    assert link_signature(final) == link_signature(source)
    assert widget_signature(final) == widget_signature(source)
    assert final.get_page_labels() == source.get_page_labels()
    assert len(final.get_toc(simple=False)) == len(source.get_toc(simple=False)) == 15

    metadata = final.metadata or {}
    assert "Guía" in metadata.get("title", "")
    assert "estructuras de vía" in metadata.get("keywords", "").lower()
    assert final.language.lower().startswith("es")

    page_text = [page.get_text() for page in final]
    text = "\n".join(page_text)
    normalized_text = re.sub(r"\s+", " ", text.replace("\xad", "")).strip()
    for marker in ("�", "Ã", "Â"):
        assert marker not in text
    assert "Estructuras de vía" in normalized_text
    assert "Supervivencia al proceso de refusión" in normalized_text
    assert "evaluación basada en el rendimiento" in normalized_text
    assert "Los ensayos de fiabilidad provocan fallos a propósito" in normalized_text
    assert "HATS²²" not in text
    assert "El barril era grueso" not in text
    assert text.count("á") + text.count("é") + text.count("í") + text.count("ó") + text.count("ú") > 600

    blank_pages = []
    for page_number, page in enumerate(final, start=1):
        if not page.get_text().strip() and not page.get_images(full=True) and not page.get_drawings():
            blank_pages.append(page_number)
    assert not blank_pages

    translations: dict[str, str] = {}
    for path in (
        WORK / "translations_01_20.json",
        WORK / "translations_21_44.json",
        WORK / "translations_45_64.json",
    ):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        overlap = set(translations).intersection(data)
        assert not overlap
        translations.update(data)
    assert len(translations) == 328
    assert not any(any(marker in value for marker in ("�", "Ã", "Â")) for value in translations.values())

    fonts = Counter()
    for page in final:
        for font in page.get_fonts(full=True):
            fonts[str(font[3])] += 1
    assert any("Arial" in name for name in fonts)

    report = {
        "pages": final.page_count,
        "page_size_points": list(final_sizes[0]),
        "bookmarks": len(final.get_toc(simple=False)),
        "links": sum(link_signature(final)),
        "widgets": sum(widget_signature(final)),
        "characters": len(text),
        "accented_lowercase": sum(text.count(char) for char in "áéíóú"),
        "translation_units": len(translations),
        "blank_pages": blank_pages,
        "metadata_title": metadata.get("title"),
        "language": final.language,
        "file_size_bytes": FINAL.stat().st_size,
        "font_names": sorted(fonts),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
