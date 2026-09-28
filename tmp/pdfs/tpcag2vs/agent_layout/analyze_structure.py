from __future__ import annotations

import collections
import json
from pathlib import Path

import pdfplumber
from pypdf import PdfReader
from pypdf.generic import ContentStream, IndirectObject


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
OUT = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs\agent_layout")


def deref(obj):
    return obj.get_object() if hasattr(obj, "get_object") else obj


def obj_key(obj):
    if isinstance(obj, IndirectObject):
        return f"{obj.idnum}:{obj.generation}"
    return None


reader = PdfReader(SOURCE)
fonts = {}
images = {}
pages = []

with pdfplumber.open(SOURCE) as plumb:
    for page_no, (page, ppage) in enumerate(zip(reader.pages, plumb.pages), 1):
        resources = deref(page.get("/Resources", {}))
        page_fonts = []
        for resource_name, font_ref in deref(resources.get("/Font", {})).items():
            key = obj_key(font_ref) or f"direct:{resource_name}:{page_no}"
            font = deref(font_ref)
            descriptor = deref(font.get("/FontDescriptor", {}))
            descendants = deref(font.get("/DescendantFonts", []))
            descendant = deref(descendants[0]) if descendants else {}
            if not descriptor and descendant:
                descriptor = deref(descendant.get("/FontDescriptor", {}))
            embedded = []
            for fontfile in ("/FontFile", "/FontFile2", "/FontFile3"):
                stream_ref = descriptor.get(fontfile) if descriptor else None
                if stream_ref:
                    stream = deref(stream_ref)
                    embedded.append(
                        {
                            "slot": fontfile,
                            "subtype": str(stream.get("/Subtype")),
                            "length": len(stream.get_data()),
                            "stream_key": obj_key(stream_ref),
                        }
                    )
            rec = {
                "resource_names": [],
                "basefont": str(font.get("/BaseFont")),
                "subtype": str(font.get("/Subtype")),
                "encoding": str(font.get("/Encoding")),
                "to_unicode": bool(font.get("/ToUnicode")),
                "descendant_basefont": str(descendant.get("/BaseFont")) if descendant else None,
                "descendant_subtype": str(descendant.get("/Subtype")) if descendant else None,
                "embedded": embedded,
                "pages": [],
            }
            if key not in fonts:
                fonts[key] = rec
            fonts[key]["resource_names"].append(str(resource_name))
            fonts[key]["pages"].append(page_no)
            page_fonts.append({"resource": str(resource_name), "key": key})

        page_images = []
        for resource_name, xobj_ref in deref(resources.get("/XObject", {})).items():
            xobj = deref(xobj_ref)
            if str(xobj.get("/Subtype")) != "/Image":
                continue
            key = obj_key(xobj_ref) or f"direct:{resource_name}:{page_no}"
            rec = {
                "width": int(xobj.get("/Width", 0)),
                "height": int(xobj.get("/Height", 0)),
                "color_space": str(xobj.get("/ColorSpace")),
                "bits": int(xobj.get("/BitsPerComponent", 0)),
                "filter": str(xobj.get("/Filter")),
                "has_smask": bool(xobj.get("/SMask")),
                "length_decoded": None,
                "pages": [],
                "resource_names": [],
            }
            if key not in images:
                images[key] = rec
            images[key]["pages"].append(page_no)
            images[key]["resource_names"].append(str(resource_name))
            page_images.append({"resource": str(resource_name), "key": key})

        op_counts = collections.Counter()
        content_ref = page.get("/Contents")
        stream_count = len(deref(content_ref)) if isinstance(deref(content_ref), list) else int(bool(content_ref))
        try:
            cs = ContentStream(content_ref, reader)
            for _, operator in cs.operations:
                try:
                    name = operator.decode("ascii")
                except Exception:
                    name = repr(operator)
                op_counts[name] += 1
        except Exception as exc:
            op_counts[f"ERROR:{type(exc).__name__}"] += 1

        annotations = collections.Counter()
        for annot_ref in deref(page.get("/Annots", [])):
            annot = deref(annot_ref)
            annotations[str(annot.get("/Subtype"))] += 1

        chars = ppage.chars
        text_bbox = None
        if chars:
            text_bbox = [
                round(min(float(c["x0"]) for c in chars), 3),
                round(min(float(c["top"]) for c in chars), 3),
                round(max(float(c["x1"]) for c in chars), 3),
                round(max(float(c["bottom"]) for c in chars), 3),
            ]

        pages.append(
            {
                "page": page_no,
                "mediabox": [float(v) for v in page.mediabox],
                "cropbox": [float(v) for v in page.cropbox],
                "rotate": int(page.get("/Rotate", 0)),
                "content_streams": stream_count,
                "operations": dict(op_counts),
                "fonts": page_fonts,
                "images": page_images,
                "plumber_images": [
                    {
                        "x0": round(float(i["x0"]), 3),
                        "top": round(float(i["top"]), 3),
                        "x1": round(float(i["x1"]), 3),
                        "bottom": round(float(i["bottom"]), 3),
                        "srcsize": i.get("srcsize"),
                        "bits": i.get("bits"),
                    }
                    for i in ppage.images
                ],
                "char_count": len(chars),
                "text_bbox": text_bbox,
                "rect_count": len(ppage.rects),
                "line_count": len(ppage.lines),
                "curve_count": len(ppage.curves),
                "annotations": dict(annotations),
            }
        )

data = {
    "metadata": {k: str(v) for k, v in (reader.metadata or {}).items()},
    "acroform": bool(reader.trailer["/Root"].get("/AcroForm")),
    "tagged": bool(reader.trailer["/Root"].get("/StructTreeRoot")),
    "fonts": fonts,
    "images": images,
    "pages": pages,
}
(OUT / "structure.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

print(f"pages={len(pages)} fonts={len(fonts)} images={len(images)}")
print("font summary:")
for key, rec in fonts.items():
    print(key, rec["basefont"], rec["subtype"], rec["embedded"], f"pages={rec['pages'][0]}-{rec['pages'][-1]}")
print("page content profiles:")
for rec in pages:
    ops = rec["operations"]
    print(
        rec["page"],
        f"chars={rec['char_count']}",
        f"BT={ops.get('BT', 0)}",
        f"ET={ops.get('ET', 0)}",
        f"Do={ops.get('Do', 0)}",
        f"paths={sum(ops.get(k, 0) for k in ('m','l','c','v','y','re'))}",
        f"streams={rec['content_streams']}",
        f"plumb_images={len(rec['plumber_images'])}",
        f"annots={rec['annotations']}",
    )
