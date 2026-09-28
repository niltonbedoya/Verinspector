from __future__ import annotations

import argparse
import html
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path


WORK = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs")
sys.path.insert(0, str(WORK / "pydeps"))

import pymupdf  # noqa: E402


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
UNITS_PATH = WORK / "translation_units.json"
BLOCKS_PATH = WORK / "pymupdf_blocks.json"
FONTS_DIR = Path(r"C:\Windows\Fonts")
EMBEDDED_FONTS_DIR = WORK / "agent_layout" / "fonts"


CUSTOM_FLOW_REGIONS: dict[str, list[tuple[float, float, float, float]]] = {
    # Text wrapping around portraits or large typographic pull quotes.
    "p04_b001": [(162.15, 121.70, 389.90, 210.15), (35.05, 209.15, 389.90, 223.15)],
    "p04_b006": [(163.55, 469.20, 389.90, 548.05), (35.05, 547.15, 389.90, 638.00)],
    "p11_b002": [(38.65, 109.10, 227.35, 214.35), (38.65, 214.10, 402.05, 319.35)],
    "p22_b004": [(173.75, 267.35, 399.10, 432.45), (35.70, 432.25, 399.10, 477.55)],
    "p53_b002": [(35.70, 79.10, 219.15, 304.35), (35.70, 304.15, 392.85, 319.35)],
}


CUSTOM_INSERT_RECTS: dict[str, tuple[float, float, float, float]] = {
    "p16_b003": (36.0, 585.20, 396.0, 613.0),
    "p37_b005": (36.0, 450.45, 396.0, 473.0),
    "p38_b001": (36.0, 566.60, 396.0, 595.0),
    "p47_b004": (36.0, 279.15, 396.0, 302.0),
    "p63_b004": (40.0, 549.90, 395.0, 615.0),
}


SPECIAL_MERGES = (
    {
        "page": 22,
        "block_ids": ("p22_b007", "p22_b008", "p22_b009", "p22_b010"),
        "unit_ids": (
            "p22_b007_r00",
            "p22_b008_r00",
            "p22_b009_r00",
            "p22_b010_r00",
        ),
        "rect": (36.70, 222.50, 164.30, 429.00),
        "font_size": 17.4,
        "bold": True,
        "italic": False,
        "color": 1137234,
        "family": "ArialNarrowES",
        "line_height": 1.16,
    },
    {
        "page": 52,
        "block_ids": ("p52_b004", "p52_b005"),
        "unit_ids": ("p52_b004_r00", "p52_b005_r00"),
        "rect": (36.0, 574.10, 396.0, 603.0),
        "font_size": 9.0,
        "bold": False,
        "italic": True,
        "color": 2301728,
        "family": "ArialES",
        "line_height": 1.22,
    },
    {
        "page": 54,
        "block_ids": ("p54_b004", "p54_b005"),
        "unit_ids": ("p54_b004_r00", "p54_b005_r00"),
        "rect": (36.0, 589.15, 396.0, 615.0),
        "font_size": 9.0,
        "bold": False,
        "italic": True,
        "color": 2301728,
        "family": "ArialES",
        "line_height": 1.20,
    },
)

SPECIAL_MEMBER_BLOCK_IDS = {
    block_id for special in SPECIAL_MERGES for block_id in special["block_ids"]
}


GLOBAL_CSS = r"""
@font-face { font-family: ArialES; src: url(arial.ttf); }
@font-face { font-family: ArialES; src: url(arialbd.ttf); font-weight: bold; }
@font-face { font-family: ArialES; src: url(ariali.ttf); font-style: italic; }
@font-face { font-family: ArialES; src: url(arialbi.ttf); font-style: italic; font-weight: bold; }
@font-face { font-family: ArialNarrowES; src: url(ARIALN.TTF); }
@font-face { font-family: ArialNarrowES; src: url(ARIALNB.TTF); font-weight: bold; }
@font-face { font-family: ArialNarrowES; src: url(ARIALNI.TTF); font-style: italic; }
@font-face { font-family: ArialNarrowES; src: url(ARIALNBI.TTF); font-style: italic; font-weight: bold; }
* { margin: 0; padding: 0; }
body { font-family: ArialES; }
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--translations",
        type=Path,
        action="append",
        default=[],
        help="JSON mapping unit IDs to translated strings; may be repeated.",
    )
    parser.add_argument(
        "--source-text",
        action="store_true",
        help="Reinsert the English source text to test layout mechanics.",
    )
    parser.add_argument(
        "--scale-low",
        type=float,
        default=0.68,
        help="Minimum automatic scaling accepted by insert_htmlbox.",
    )
    parser.add_argument("--log", type=Path, default=WORK / "build_log.json")
    return parser.parse_args()


def load_translations(paths: list[Path]) -> dict[str, str]:
    translations: dict[str, str] = {}
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise TypeError(f"Translation file must contain an object: {path}")
        duplicate = set(translations).intersection(data)
        if duplicate:
            raise ValueError(f"Duplicate translation IDs in {path}: {sorted(duplicate)[:5]}")
        translations.update({str(key): str(value) for key, value in data.items()})
    return translations


def color_hex(value: int) -> str:
    red = (value >> 16) & 0xFF
    green = (value >> 8) & 0xFF
    blue = value & 0xFF
    return f"#{red:02x}{green:02x}{blue:02x}"


def original_block_map() -> tuple[dict[str, dict], dict[int, tuple[float, float]]]:
    pages = json.loads(BLOCKS_PATH.read_text(encoding="utf-8"))
    blocks: dict[str, dict] = {}
    page_sizes: dict[int, tuple[float, float]] = {}
    for page in pages:
        page_sizes[int(page["page"])] = (float(page["rect"][2]), float(page["rect"][3]))
        for block in page["blocks"]:
            if block.get("type") == 0:
                blocks[block["id"]] = block
    return blocks, page_sizes


def choose_alignment(block: dict, page_width: float, units: list[dict]) -> str:
    bbox = block["bbox"]
    width = float(bbox[2]) - float(bbox[0])
    center = (float(bbox[0]) + float(bbox[2])) / 2
    char_count = sum(len(unit["source"]) for unit in units)
    max_size = max(float(unit["size"]) for unit in units)
    if char_count <= 220 and abs(center - page_width / 2) < 28 and (
        max_size >= 12 or width < page_width * 0.72
    ):
        return "center"
    if char_count >= 150 and max_size <= 16:
        return "justify"
    return "left"


def estimate_line_height(block: dict, units: list[dict]) -> float:
    origins = []
    sizes = []
    for line in block.get("lines", []):
        spans = [span for span in line.get("spans", []) if span.get("text", "").strip()]
        if not spans:
            continue
        origins.append(float(spans[0]["origin"][1]))
        sizes.append(float(spans[0]["size"]))
    if len(origins) >= 2:
        deltas = [b - a for a, b in zip(origins, origins[1:]) if 0 < b - a < 40]
        body_size = statistics.median(sizes) if sizes else 11.0
        if deltas and body_size:
            ratio = statistics.median(deltas) / body_size
            return min(1.55, max(1.05, ratio))
    max_size = max(float(unit["size"]) for unit in units)
    return 1.12 if max_size >= 20 else 1.32


def run_html(unit: dict, translation: str, use_narrow: bool, font_scale: float = 1.0) -> str:
    style_name = unit["style"]
    weight = "bold" if style_name.startswith("bold") else "normal"
    posture = "italic" if style_name.endswith("italic") else "normal"
    family = "ArialNarrowES" if use_narrow else "ArialES"
    escaped = html.escape(translation).replace("\n", "<br>")
    return (
        f'<div style="font-family:{family}; font-size:{float(unit["size"]) * font_scale:.2f}pt; '
        f'font-weight:{weight}; font-style:{posture}; color:{color_hex(int(unit["color"]))};">'
        f"{escaped}</div>"
    )


def block_html(
    block: dict,
    units: list[dict],
    translations: dict[str, str],
    source_text: bool,
    page_width: float,
    font_scale: float = 1.0,
) -> str:
    alignment = choose_alignment(block, page_width, units)
    line_height = estimate_line_height(block, units)
    max_size = max(float(unit["size"]) for unit in units)
    use_narrow = max_size >= 14
    parts = []
    for index, unit in enumerate(units):
        value = unit["source"] if source_text else translations[unit["id"]]
        parts.append(run_html(unit, value, use_narrow, font_scale=font_scale))
        if index < len(units) - 1:
            parts.append('<div style="height:0.14em"></div>')
    return (
        f'<div style="text-align:{alignment}; line-height:{line_height:.3f}; '
        'hyphens:none; overflow-wrap:normal;">'
        + "".join(parts)
        + "</div>"
    )


def story_fits(markup: str, regions: list[pymupdf.Rect], archive: pymupdf.Archive) -> bool:
    story = pymupdf.Story(markup, user_css=GLOBAL_CSS, archive=archive)
    more = True
    for region in regions:
        more, _filled = story.place(region)
        if not more:
            return True
    return not more


def insert_multi_region_story(
    page: pymupdf.Page,
    regions: list[pymupdf.Rect],
    block: dict,
    block_units: list[dict],
    translations: dict[str, str],
    source_text: bool,
    page_width: float,
    archive: pymupdf.Archive,
    scale_low: float,
) -> float:
    def markup_at(scale: float) -> str:
        return block_html(
            block,
            block_units,
            translations,
            source_text,
            page_width,
            font_scale=scale,
        )

    if story_fits(markup_at(1.0), regions, archive):
        chosen_scale = 1.0
    else:
        if not story_fits(markup_at(scale_low), regions, archive):
            raise ValueError(f"Text does not fit custom regions for {block['id']} at scale {scale_low}")
        low = scale_low
        high = 1.0
        for _ in range(12):
            middle = (low + high) / 2
            if story_fits(markup_at(middle), regions, archive):
                low = middle
            else:
                high = middle
        chosen_scale = low

    story = pymupdf.Story(markup_at(chosen_scale), user_css=GLOBAL_CSS, archive=archive)

    def rect_function(rect_number: int, _filled: pymupdf.Rect):
        if rect_number >= len(regions):
            raise RuntimeError(f"Unexpected overflow while drawing {block['id']}")
        media_box = page.rect if rect_number == 0 else None
        return media_box, regions[rect_number], None

    overlay_document = story.write_with_links(rect_function)
    page.show_pdf_page(page.rect, overlay_document, 0, overlay=True)
    overlay_document.close()
    return chosen_scale


def smart_join(values: list[str]) -> str:
    result = ""
    for value in values:
        value = value.strip()
        if not value:
            continue
        if not result:
            result = value
        elif value[0] in ".,;:!?²%)]}":
            result += value
        else:
            result += " " + value
    return result


def insert_special_merge(
    page: pymupdf.Page,
    special: dict,
    translations: dict[str, str],
    source_text: bool,
    source_units: dict[str, dict],
    archive: pymupdf.Archive,
    scale_low: float,
) -> tuple[float, float, str]:
    if source_text:
        values = [source_units[unit_id]["source"] for unit_id in special["unit_ids"]]
    else:
        values = [translations[unit_id] for unit_id in special["unit_ids"]]
    value = smart_join(values)
    weight = "bold" if special["bold"] else "normal"
    posture = "italic" if special["italic"] else "normal"
    markup = (
        f'<div style="font-family:{special["family"]}; font-size:{special["font_size"]:.2f}pt; '
        f'font-weight:{weight}; font-style:{posture}; color:{color_hex(special["color"])}; '
        f'text-align:center; line-height:{special["line_height"]:.3f};">'
        f"{html.escape(value)}</div>"
    )
    spare_height, scale = page.insert_htmlbox(
        pymupdf.Rect(special["rect"]),
        markup,
        css=GLOBAL_CSS,
        scale_low=scale_low,
        archive=archive,
        overlay=True,
    )
    if spare_height < 0:
        raise ValueError(f"Special merged text does not fit: {special['block_ids']}")
    return spare_height, scale, value


def main() -> None:
    args = parse_args()
    units = json.loads(UNITS_PATH.read_text(encoding="utf-8"))
    source_units = {unit["id"]: unit for unit in units}
    translations = load_translations(args.translations)
    if not args.source_text:
        expected = {unit["id"] for unit in units}
        missing = expected - set(translations)
        extra = set(translations) - expected
        if missing or extra:
            raise ValueError(
                f"Translation coverage mismatch: {len(missing)} missing, {len(extra)} extra; "
                f"examples missing={sorted(missing)[:8]}, extra={sorted(extra)[:8]}"
            )

    blocks, page_sizes = original_block_map()
    grouped: dict[int, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for unit in units:
        grouped[int(unit["page"])][unit["block_id"]].append(unit)
    for page_groups in grouped.values():
        for block_units in page_groups.values():
            block_units.sort(key=lambda unit: unit["id"])

    document = pymupdf.open(SOURCE)
    archive = pymupdf.Archive(str(EMBEDDED_FONTS_DIR))
    archive.add(str(FONTS_DIR))
    build_log = []
    for page_number, page in enumerate(document, start=1):
        page_groups = grouped.get(page_number, {})
        if not page_groups:
            continue
        for block_id in page_groups:
            rect = pymupdf.Rect(blocks[block_id]["bbox"])
            rect.x0 -= 0.25
            rect.y0 -= 0.20
            rect.x1 += 0.25
            rect.y1 += 0.20
            page.add_redact_annot(rect, fill=None, cross_out=False)
        page.apply_redactions(images=0, graphics=0, text=0)

        page_width = page_sizes[page_number][0]
        for special in SPECIAL_MERGES:
            if special["page"] != page_number:
                continue
            spare_height, scale, merged_value = insert_special_merge(
                page,
                special,
                translations,
                args.source_text,
                source_units,
                archive,
                args.scale_low,
            )
            build_log.append(
                {
                    "page": page_number,
                    "block_id": "+".join(special["block_ids"]),
                    "bbox": list(special["rect"]),
                    "scale": round(float(scale), 4),
                    "spare_height": round(float(spare_height), 3),
                    "alignment": "center",
                    "source_chars": sum(
                        len(source_units[unit_id]["source"]) for unit_id in special["unit_ids"]
                    ),
                    "translated_chars": len(merged_value),
                }
            )
        for block_id, block_units in page_groups.items():
            if block_id in SPECIAL_MEMBER_BLOCK_IDS:
                continue
            block = blocks[block_id]
            if block_id in CUSTOM_FLOW_REGIONS:
                regions = [pymupdf.Rect(values) for values in CUSTOM_FLOW_REGIONS[block_id]]
                scale = insert_multi_region_story(
                    page,
                    regions,
                    block,
                    block_units,
                    translations,
                    args.source_text,
                    page_width,
                    archive,
                    args.scale_low,
                )
                spare_height = 0.0
                rect = pymupdf.Rect(block["bbox"])
            else:
                rect = pymupdf.Rect(CUSTOM_INSERT_RECTS.get(block_id, block["bbox"]))
                if page_number in (2, 3) and choose_alignment(block, page_width, block_units) == "center":
                    rect.x0 = 36.0
                    rect.x1 = 396.0
                # A fraction of a point prevents glyph ascenders from being clipped.
                rect.x0 -= 0.15
                rect.y0 -= 0.35
                rect.x1 += 0.15
                rect.y1 += 0.45
                markup = block_html(block, block_units, translations, args.source_text, page_width)
                spare_height, scale = page.insert_htmlbox(
                    rect,
                    markup,
                    css=GLOBAL_CSS,
                    scale_low=args.scale_low,
                    archive=archive,
                    overlay=True,
                )
            build_log.append(
                {
                    "page": page_number,
                    "block_id": block_id,
                    "bbox": [round(float(value), 3) for value in rect],
                    "scale": round(float(scale), 4),
                    "spare_height": round(float(spare_height), 3),
                    "alignment": choose_alignment(block, page_width, block_units),
                    "source_chars": sum(len(unit["source"]) for unit in block_units),
                    "translated_chars": sum(
                        len(unit["source"] if args.source_text else translations[unit["id"]])
                        for unit in block_units
                    ),
                }
            )

    metadata = dict(document.metadata or {})
    if not args.source_text:
        metadata.update(
            {
                "title": "Guía del ensamblador de circuitos impresos sobre estructuras de vía: supervivencia al proceso de refusión, fiabilidad y robustez",
                "subject": "Guía para evaluar estructuras de vía complejas con mayor precisión y confianza.",
                "keywords": "estructuras de vía; refusión; supervivencia; fiabilidad; robustez; PCB; microsección; cadena en margarita; HATS²",
            }
        )
        document.set_metadata(metadata)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    document.save(args.output, garbage=4, deflate=True, clean=True)
    args.log.write_text(json.dumps(build_log, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
