from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

from PIL import Image, ImageStat


WORK = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs")
sys.path.insert(0, str(WORK / "pydeps"))

import pymupdf  # noqa: E402


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
EMBEDDED_FONTS_DIR = WORK / "agent_layout" / "fonts"
WINDOWS_FONTS_DIR = Path(r"C:\Windows\Fonts")
EDITED_IMAGES = {
    14: WORK / "edited_images" / "p14_es.png",
    20: WORK / "edited_images" / "p20_es.png",
    58: WORK / "edited_images" / "p58_es.png",
}

DEFAULT_ZONE_PADDING_PX = {
    12: 5.0,
    16: 4.0,
    28: 4.0,
    31: 4.0,
    34: 4.0,
    36: 4.0,
    47: 4.0,
    52: 2.0,
    56: 4.0,
    64: 4.0,
}

ZONE_PADDING_OVERRIDES = {
    "p12_middle_question": 13.0,
    "p12_right_subheader": 8.0,
    "p12_right_question": 7.0,
    "p16_x_axis": 0.0,
    "p28_x_axis": 0.0,
    "p34_slice1": 8.0,
    "p34_slice2": 8.0,
    "p47_value_in": 0.0,
    "p56_right_header": 8.0,
    "p56_resistance_right": 8.0,
}

ZONE_TARGET_OVERRIDES = {
    "p28_x_axis": [319, 329, 436, 356],
}

ZONE_COVER_OVERRIDES = {
    "p16_title": [130, 0, 635, 60],
    "p28_title": [70, 0, 730, 62],
    "p31a_bar_left": [25, 384, 198, 417],
    "p31a_bar_right": [407, 384, 625, 417],
    "p31b_reflow": [218, 2, 552, 62],
    "p31b_left_fork": [138, 181, 209, 211],
    "p31b_reliability": [269, 174, 396, 224],
    "p31b_robustness": [588, 168, 738, 221],
    "p34_left_sub": [48, 94, 255, 140],
    "p34_middle_sub": [270, 94, 505, 140],
    "p34_right_sub": [530, 94, 735, 140],
    "p34_slice1": [58, 202, 132, 229],
    "p34_total_points": [275, 280, 495, 338],
    "p34_contact_points": [42, 328, 267, 360],
    "p34_unobserved": [38, 351, 266, 382],
    "p34_panel_count": [515, 328, 740, 360],
    "p34_sample_rate": [540, 351, 730, 382],
    "p36_isotropic": [42, 166, 140, 212],
    "p36_below_ratio": [10, 260, 148, 312],
    "p36_above_ratio": [10, 355, 152, 412],
    "p36_copper_multiple": [360, 300, 535, 345],
    "p36_above": [0, 328, 145, 372],
    "p36_title": [55, 0, 690, 44],
    "p36_subtitle1": [125, 39, 625, 74],
    "p36_subtitle2": [30, 67, 720, 106],
    "p47_title": [110, 0, 650, 45],
    "p47_subtitle": [125, 39, 630, 96],
    "p47_conclusion": [180, 436, 590, 466],
    "p56_title": [3, 0, 747, 43],
    "p56_subtitle": [105, 36, 650, 83],
    "p56_left_header": [75, 87, 335, 117],
    "p56_right_header": [465, 87, 710, 117],
    "p56_resistance_right": [487, 182, 650, 206],
}

PAGE_FILL_OVERRIDES = {
    16: "#FFFFFF",
    28: "#FFFFFF",
    36: "#FFFFFF",
    64: "#000000",
}

ZONE_FILL_OVERRIDES = {
    # Page 12: three uniform coloured panels.
    "p12_title": "#FFFFFF",
    "p12_footer": "#FFFFFF",
    "p12_left_header": "#155149",
    "p12_middle_header": "#163844",
    "p12_right_header": "#9A411F",
    "p12_left_subheader": "#1E756C",
    "p12_left_asks": "#1E756C",
    "p12_left_question": "#1E756C",
    "p12_left_test": "#1E756C",
    "p12_left_method": "#1E756C",
    "p12_middle_subheader": "#204E5E",
    "p12_middle_asks": "#204E5E",
    "p12_middle_question": "#204E5E",
    "p12_middle_test": "#204E5E",
    "p12_middle_method": "#204E5E",
    "p12_middle_condition": "#204E5E",
    "p12_right_subheader": "#C9582E",
    "p12_right_asks": "#C9582E",
    "p12_right_question": "#C9582E",
    "p12_right_test": "#C9582E",
    "p12_right_method": "#C9582E",
    "p12_right_condition": "#C9582E",
    # Page 31: clean white infographic and coloured timeline labels.
    "p31a_title": "#FFFFFF",
    "p31a_subtitle": "#FFFFFF",
    "p31a_phase1": "#FFFFFF",
    "p31a_phase1_method": "#FFFFFF",
    "p31a_phase2": "#FFFFFF",
    "p31a_phase2_method": "#FFFFFF",
    "p31a_peak": "#FFFFFF",
    "p31a_left_note": "#FFFFFF",
    "p31a_right_note": "#FFFFFF",
    "p31a_bar_left": "#F9E8D9",
    "p31a_bar_right": "#F9E8D9",
    "p31a_total": "#FFFFFF",
    "p31b_reflow": "#969B94",
    "p31b_left_fork": "#879A90",
    "p31b_reliability": "#C6C4AD",
    "p31b_robustness": "#C6C4AD",
    # Page 34 is white except for the two labels drawn on the copper ring.
    "p34_title": "#FFFFFF",
    "p34_subtitle": "#FFFFFF",
    "p34_left_heading": "#FFFFFF",
    "p34_middle_heading": "#FFFFFF",
    "p34_right_heading": "#FFFFFF",
    "p34_left_sub": "#FFFFFF",
    "p34_middle_sub": "#FFFFFF",
    "p34_right_sub": "#FFFFFF",
    "p34_total_points": "#FFFFFF",
    "p34_contact_points": "#FFFFFF",
    "p34_unobserved": "#FFFFFF",
    "p34_panel_count": "#FFFFFF",
    "p34_sample_rate": "#FFFFFF",
    "p34_conclusion": "#FFFFFF",
    "p47_title": "#FFFFFF",
    "p47_subtitle": "#FFFFFF",
    "p47_value_in": "#EFEEEB",
    "p47_conclusion": "#EFEEEB",
    "p56_title": "#FFFFFF",
    "p56_subtitle": "#FFFFFF",
    "p56_left_header": "#237C73",
    "p56_right_header": "#CD582E",
}


FONT_CSS = r"""
@font-face { font-family: ArialES; src: url(arial.ttf); }
@font-face { font-family: ArialES; src: url(arialbd.ttf); font-weight: bold; }
@font-face { font-family: ArialES; src: url(ariali.ttf); font-style: italic; }
@font-face { font-family: ArialES; src: url(arialbi.ttf); font-style: italic; font-weight: bold; }
@font-face { font-family: ArialNarrowES; src: url(ARIALN.TTF); }
@font-face { font-family: ArialNarrowES; src: url(ARIALNB.TTF); font-weight: bold; }
* { margin: 0; padding: 0; }
body { font-family: ArialES; }
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--overlay-spec", type=Path, required=True)
    parser.add_argument("--toc", type=Path)
    parser.add_argument("--log", type=Path, default=WORK / "finalize_log.json")
    return parser.parse_args()


def archive_with_fonts() -> pymupdf.Archive:
    archive = pymupdf.Archive(str(EMBEDDED_FONTS_DIR))
    archive.add(str(WINDOWS_FONTS_DIR))
    return archive


def largest_image_info(page: pymupdf.Page) -> dict:
    infos = [info for info in page.get_image_info(xrefs=True) if int(info.get("xref", 0)) > 0]
    if not infos:
        raise ValueError(f"No replaceable image found on page {page.number + 1}")
    return max(
        infos,
        key=lambda info: float(pymupdf.Rect(info["bbox"]).get_area()),
    )


def replace_localized_images(document: pymupdf.Document, log: list[dict]) -> None:
    for page_number, image_path in EDITED_IMAGES.items():
        page = document[page_number - 1]
        info = largest_image_info(page)
        xref = int(info["xref"])
        page.replace_image(xref, filename=str(image_path))
        log.append(
            {
                "action": "replace_image",
                "page": page_number,
                "xref": xref,
                "path": str(image_path),
                "bbox": [round(float(value), 3) for value in info["bbox"]],
            }
        )


def insert_cover_banner(page: pymupdf.Page, archive: pymupdf.Archive, log: list[dict]) -> None:
    blue = (0.074052, 0.679484, 0.868528)
    page.draw_rect(pymupdf.Rect(0, 14.40, 432, 105.80), color=None, fill=blue, overlay=True)
    markup = (
        '<div style="font-family:ArialNarrowES; font-weight:bold; font-size:23pt; '
        'line-height:1.02; text-align:left; color:#111111;">'
        'LA GUÍA DEL ENSAMBLADOR<br>'
        '<span style="color:#ffffff;">DE CIRCUITOS IMPRESOS SOBRE...</span>'
        "</div>"
    )
    spare, scale = page.insert_htmlbox(
        pymupdf.Rect(30, 28, 418, 100),
        markup,
        css=FONT_CSS,
        archive=archive,
        scale_low=0.78,
        overlay=True,
    )
    if spare < 0:
        raise ValueError("Spanish cover banner did not fit")
    log.append({"action": "cover_banner", "page": 1, "scale": round(float(scale), 4)})


def normalize_overlay_entries(data: object) -> list[dict]:
    if isinstance(data, list):
        return data
    if not isinstance(data, dict):
        raise TypeError("Overlay specification must be a list or object")
    for key in ("images", "figures", "entries", "overlays"):
        if isinstance(data.get(key), list):
            return data[key]
    entries = []
    for value in data.values():
        if isinstance(value, dict) and any(name in value for name in ("zones", "overlays", "labels")):
            entries.append(value)
    return entries


def page_image_entry(document: pymupdf.Document, page_number: int, image_index: int) -> dict:
    page = document[page_number - 1]
    infos = [info for info in page.get_image_info(xrefs=True) if int(info.get("xref", 0)) > 0]
    infos.sort(
        key=lambda info: (
            float(pymupdf.Rect(info["bbox"]).y0),
            float(pymupdf.Rect(info["bbox"]).x0),
        )
    )
    if not 1 <= image_index <= len(infos):
        raise IndexError(f"Image index {image_index} unavailable on page {page_number}")
    return infos[image_index - 1]


def median_background(path: Path, pixel_rect: list[float]) -> tuple[float, float, float]:
    with Image.open(path) as opened:
        image = opened.convert("RGB")
        x0, y0, x1, y1 = pixel_rect
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(image.width, max(x0 + 1, int(x1)))
        y1 = min(image.height, max(y0 + 1, int(y1)))
        crop = image.crop((x0, y0, x1, y1))
        median = ImageStat.Stat(crop).median
    return tuple(float(channel) / 255.0 for channel in median[:3])


def rgb_from_hex(value: str) -> tuple[float, float, float]:
    value = value.strip().lstrip("#")
    if len(value) != 6:
        raise ValueError(f"Bad RGB hex value: {value!r}")
    return tuple(int(value[index : index + 2], 16) / 255.0 for index in (0, 2, 4))


def page_rect_from_pixels(
    image_bbox: pymupdf.Rect,
    pixel_rect: list[float],
    image_width: int,
    image_height: int,
) -> pymupdf.Rect:
    scale_x = image_bbox.width / image_width
    scale_y = image_bbox.height / image_height
    x0, y0, x1, y1 = pixel_rect
    return pymupdf.Rect(
        image_bbox.x0 + x0 * scale_x,
        image_bbox.y0 + y0 * scale_y,
        image_bbox.x0 + x1 * scale_x,
        image_bbox.y0 + y1 * scale_y,
    )


def apply_figure_overlays(
    document: pymupdf.Document,
    spec_path: Path,
    archive: pymupdf.Archive,
    log: list[dict],
) -> None:
    data = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    entries = normalize_overlay_entries(data)
    if not entries:
        raise ValueError("No figure overlay entries found")
    implicit_image_indices: dict[int, int] = {}
    for entry in entries:
        page_number = int(entry.get("page") or entry.get("page_number"))
        if "image_index" in entry:
            image_index = int(entry["image_index"])
        else:
            image_index = implicit_image_indices.get(page_number, 0) + 1
            implicit_image_indices[page_number] = image_index
        image_path = Path(entry.get("path") or entry.get("image_path"))
        with Image.open(image_path) as source_image:
            image_width, image_height = source_image.size
        page = document[page_number - 1]
        image_info = page_image_entry(document, page_number, image_index)
        image_bbox = pymupdf.Rect(image_info["bbox"])
        zones = entry.get("zones") or entry.get("overlays") or entry.get("labels") or []
        for zone_index, zone in enumerate(zones, start=1):
            pixel_rect = zone.get("rectangle") or zone.get("rect") or zone.get("bbox")
            if pixel_rect is None:
                raise KeyError(f"Missing rectangle on page {page_number}, zone {zone_index}")
            zone_id = str(zone.get("id", ""))
            target_pixels = ZONE_TARGET_OVERRIDES.get(zone_id, pixel_rect)
            target_rect = page_rect_from_pixels(
                image_bbox, target_pixels, image_width, image_height
            )
            pad = float(
                zone.get(
                    "pad_px",
                    ZONE_PADDING_OVERRIDES.get(
                        zone_id, DEFAULT_ZONE_PADDING_PX.get(page_number, 3.0)
                    ),
                )
            )
            override = ZONE_COVER_OVERRIDES.get(zone_id)
            if override:
                cover_pixels = [float(value) for value in override]
            else:
                cover_pixels = [
                    max(0.0, float(pixel_rect[0]) - pad),
                    max(0.0, float(pixel_rect[1]) - pad),
                    min(float(image_width), float(pixel_rect[2]) + pad),
                    min(float(image_height), float(pixel_rect[3]) + pad),
                ]
            cover_rect = page_rect_from_pixels(
                image_bbox, cover_pixels, image_width, image_height
            )
            background = (
                zone.get("background")
                or zone.get("fill")
                or ZONE_FILL_OVERRIDES.get(zone_id)
                or PAGE_FILL_OVERRIDES.get(page_number)
            )
            fill = rgb_from_hex(background) if background else median_background(image_path, pixel_rect)
            page.draw_rect(cover_rect, color=None, fill=fill, overlay=True)

            text_value = str(zone.get("text_es") or zone.get("text") or "")
            if not text_value:
                continue
            pixel_font_size = float(zone.get("font_size_px") or zone.get("font_size") or 16)
            font_size = pixel_font_size * image_bbox.width / image_width
            weight = "bold" if bool(zone.get("bold", False)) else "normal"
            posture = "italic" if bool(zone.get("italic", False)) else "normal"
            align = str(zone.get("align", "center")).lower()
            if align not in ("left", "center", "right", "justify"):
                align = "center"
            text_color = str(zone.get("color", "#111111"))
            family = "ArialNarrowES" if bool(zone.get("condensed", False)) else "ArialES"
            markup = (
                f'<div style="font-family:{family}; font-size:{font_size:.3f}pt; '
                f'font-weight:{weight}; font-style:{posture}; color:{text_color}; '
                f'text-align:{align}; line-height:{float(zone.get("line_height", 1.08)):.3f};">'
                f'{html.escape(text_value).replace(chr(10), "<br>")}</div>'
            )
            spare_height, scale = page.insert_htmlbox(
                target_rect,
                markup,
                css=FONT_CSS,
                archive=archive,
                scale_low=float(zone.get("scale_low", 0.62)),
                rotate=int(zone.get("rotation", 0)),
                overlay=True,
            )
            if spare_height < 0:
                raise ValueError(
                    f"Figure label did not fit: page {page_number}, image {image_index}, zone {zone_index}"
                )
            log.append(
                {
                    "action": "figure_label",
                    "page": page_number,
                    "image_index": image_index,
                    "zone": zone_index,
                    "text": text_value,
                    "scale": round(float(scale), 4),
                    "rect": [round(float(value), 3) for value in target_rect],
                }
            )


def apply_toc_and_metadata(document: pymupdf.Document, toc_path: Path | None) -> None:
    if toc_path and toc_path.exists():
        data = json.loads(toc_path.read_text(encoding="utf-8-sig"))
        toc = data.get("toc_es") or data.get("toc") or data.get("bookmarks")
        if toc:
            document.set_toc(toc)
        metadata = data.get("metadata_es") or {}
        if metadata:
            current = dict(document.metadata or {})
            current.update({key: str(value) for key, value in metadata.items()})
            document.set_metadata(current)
    document.set_language("es-ES")
    if document.xref_xml_metadata() > 0:
        document.del_xml_metadata()


def restore_source_links(document: pymupdf.Document, log: list[dict]) -> None:
    source = pymupdf.open(SOURCE)
    if source.page_count != document.page_count:
        raise ValueError("Cannot restore links: source and translated page counts differ")
    restored = 0
    for page_number in range(document.page_count):
        page = document[page_number]
        for current in list(page.get_links()):
            page.delete_link(current)
        for original in source[page_number].get_links():
            kind = int(original.get("kind", 0))
            link: dict[str, object] = {
                "from": pymupdf.Rect(original["from"]),
            }
            if kind == pymupdf.LINK_URI:
                link.update({"kind": pymupdf.LINK_URI, "uri": original["uri"]})
            elif kind == pymupdf.LINK_GOTO:
                link.update(
                    {
                        "kind": pymupdf.LINK_GOTO,
                        "page": int(original["page"]),
                        "to": pymupdf.Point(original.get("to", (0, 0))),
                        "zoom": float(original.get("zoom", 0.0)),
                    }
                )
            elif kind == pymupdf.LINK_NAMED and str(original.get("page", "")).isdigit():
                link.update(
                    {
                        "kind": pymupdf.LINK_GOTO,
                        "page": int(original["page"]) - 1,
                        "to": pymupdf.Point(0, 0),
                        "zoom": 0.0,
                    }
                )
            else:
                raise ValueError(
                    f"Unsupported source link on page {page_number + 1}: {original}"
                )
            page.insert_link(link)
            restored += 1
    log.append({"action": "restore_links", "count": restored})


def main() -> None:
    args = parse_args()
    document = pymupdf.open(args.input)
    archive = archive_with_fonts()
    log: list[dict] = []

    replace_localized_images(document, log)
    insert_cover_banner(document[0], archive, log)
    apply_figure_overlays(document, args.overlay_spec, archive, log)
    apply_toc_and_metadata(document, args.toc)
    restore_source_links(document, log)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    document.save(args.output, garbage=4, deflate=True, clean=True)
    args.log.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
