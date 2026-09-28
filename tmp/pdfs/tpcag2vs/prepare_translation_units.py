from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path


WORK = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs")
SOURCE = WORK / "pymupdf_blocks.json"


def repair_mojibake(text: str) -> str:
    """Undo the UTF-8-as-Windows-1252 artifacts present in the PDF maps."""
    for _ in range(2):
        if not any(marker in text for marker in ("Â", "â", "Î", "Ï")):
            break
        try:
            candidate = text.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            break
        before = sum(text.count(marker) for marker in ("Â", "â", "Î", "Ï"))
        after = sum(candidate.count(marker) for marker in ("Â", "â", "Î", "Ï"))
        if after >= before:
            break
        text = candidate
    return unicodedata.normalize("NFKC", text).replace("\u00a0", " ")


def span_style(span: dict) -> tuple[str, float, int]:
    font = span.get("font", "")
    lower = font.lower()
    flags = int(span.get("flags", 0))
    if "bold" in lower or "semibold" in lower or flags & 16:
        weight = "bold"
    else:
        weight = "normal"
    if "italic" in lower or lower.endswith("it") or flags & 2:
        posture = "italic"
    else:
        posture = "roman"
    size = round(float(span.get("size", 0)), 1)
    color = int(span.get("color", 0))
    return f"{weight}_{posture}", size, color


def line_style(line: dict) -> tuple[str, float, int]:
    spans = [span for span in line.get("spans", []) if span.get("text", "").strip()]
    if not spans:
        return "normal_roman", 11.0, 0
    weighted = Counter()
    for span in spans:
        weighted[span_style(span)] += max(1, len(span.get("text", "").strip()))
    return weighted.most_common(1)[0][0]


def clean_line(line: dict) -> str:
    text = "".join(span.get("text", "") for span in line.get("spans", []))
    return repair_mojibake(text).strip()


def join_soft_wrapped(lines: list[str]) -> str:
    result = ""
    for current in lines:
        current = re.sub(r"\s+", " ", current.strip())
        if not current:
            continue
        if not result:
            result = current
            continue
        if result.endswith("\u00ad"):
            result = result[:-1] + current.lstrip()
        elif result.endswith("-") and current[:1].islower():
            # InDesign exports visible hyphens for some discretionary word breaks.
            result = result[:-1] + current.lstrip()
        else:
            result += " " + current
    return result.replace("\u00ad", "")


def is_page_number(text: str, bbox: list[float]) -> bool:
    return bool(re.fullmatch(r"\d{1,3}", text.strip())) and bbox[1] > 600


def build_runs(block: dict) -> list[dict]:
    lines = [line for line in block.get("lines", []) if clean_line(line)]
    if not lines:
        return []

    runs: list[dict] = []
    current_lines: list[str] = []
    current_style: tuple[str, float, int] | None = None
    previous_bottom: float | None = None
    typical_size = max(1.0, float(line_style(lines[0])[1]))

    def flush() -> None:
        nonlocal current_lines, current_style
        if not current_lines or current_style is None:
            return
        style, size, color = current_style
        runs.append(
            {
                "text": join_soft_wrapped(current_lines),
                "style": style,
                "size": size,
                "color": color,
            }
        )
        current_lines = []

    for line in lines:
        style = line_style(line)
        top = float(line["bbox"][1])
        bottom = float(line["bbox"][3])
        gap = 0.0 if previous_bottom is None else top - previous_bottom
        style_changed = current_style is not None and style != current_style
        paragraph_gap = previous_bottom is not None and gap > max(2.8, typical_size * 0.36)
        if style_changed or paragraph_gap:
            flush()
            current_style = style
            typical_size = max(1.0, float(style[1]))
        elif current_style is None:
            current_style = style
            typical_size = max(1.0, float(style[1]))
        current_lines.append(clean_line(line))
        previous_bottom = bottom
    flush()
    return runs


def main() -> None:
    pages = json.loads(SOURCE.read_text(encoding="utf-8"))
    units = []
    readable = []
    for page in pages:
        for block in page["blocks"]:
            if block.get("type") != 0:
                continue
            runs = build_runs(block)
            if not runs:
                continue
            full_text = "\n".join(run["text"] for run in runs)
            if is_page_number(full_text, block["bbox"]):
                continue
            for run_index, run in enumerate(runs):
                run_id = f"{block['id']}_r{run_index:02d}"
                unit = {
                    "id": run_id,
                    "page": page["page"],
                    "block_id": block["id"],
                    "bbox": block["bbox"],
                    "style": run["style"],
                    "size": run["size"],
                    "color": run["color"],
                    "source": run["text"],
                    "translation": "",
                }
                units.append(unit)
                readable.append(
                    f"[{run_id}] page={page['page']} style={run['style']} size={run['size']}\n{run['text']}\n"
                )

    (WORK / "translation_units.json").write_text(
        json.dumps(units, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (WORK / "translation_units.txt").write_text("\n".join(readable), encoding="utf-8")
    for start_page, end_page in ((1, 20), (21, 44), (45, 64)):
        subset = [unit for unit in units if start_page <= unit["page"] <= end_page]
        (WORK / f"units_{start_page:02d}_{end_page:02d}.json").write_text(
            json.dumps(subset, ensure_ascii=False, indent=2), encoding="utf-8-sig"
        )
    stats = {
        "units": len(units),
        "source_words": sum(len(unit["source"].split()) for unit in units),
        "pages": sorted({unit["page"] for unit in units}),
    }
    (WORK / "translation_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
