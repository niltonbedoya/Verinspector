from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader
from reportlab.pdfbase.ttfonts import TTFont


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
OUT = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs\agent_layout\fonts")
OUT.mkdir(parents=True, exist_ok=True)


def resolve(obj):
    return obj.get_object() if hasattr(obj, "get_object") else obj


reader = PdfReader(SOURCE)
seen = set()
test_chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 áéíóúüñÁÉÍÓÚÜÑ¿¡€ºª—–'\"()[],:;.²"

for page_no, page in enumerate(reader.pages, 1):
    resources = resolve(page.get("/Resources", {}))
    for res_name, font_ref in resolve(resources.get("/Font", {})).items():
        font = resolve(font_ref)
        descendants = resolve(font.get("/DescendantFonts", []))
        descendant = resolve(descendants[0]) if descendants else {}
        descriptor = resolve(font.get("/FontDescriptor", {}))
        if not descriptor and descendant:
            descriptor = resolve(descendant.get("/FontDescriptor", {}))
        stream_ref = descriptor.get("/FontFile2") if descriptor else None
        if not stream_ref:
            continue
        stream = resolve(stream_ref)
        key = getattr(stream_ref, "idnum", id(stream_ref))
        if key in seen:
            continue
        seen.add(key)
        basefont = str(font.get("/BaseFont") or descendant.get("/BaseFont") or res_name).strip("/")
        safe = basefont.replace("+", "_").replace("/", "_")
        path = OUT / f"{key}_{safe}.ttf"
        path.write_bytes(stream.get_data())
        try:
            parsed = TTFont(f"temp_{key}", str(path))
            cmap = parsed.face.charToGlyph
            available = "".join(ch for ch in test_chars if ord(ch) in cmap)
            missing = "".join(ch for ch in test_chars if ord(ch) not in cmap)
            print(
                f"stream={key} page={page_no} basefont={basefont} bytes={path.stat().st_size} "
                f"glyphs={len(cmap)} available={available!r} missing={missing!r}"
            )
        except Exception as exc:
            print(f"stream={key} page={page_no} basefont={basefont} parse_error={exc!r}")
