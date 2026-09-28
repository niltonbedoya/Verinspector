from __future__ import annotations

import collections
from pathlib import Path

from pypdf import PdfReader
from pypdf.generic import ContentStream, IndirectObject


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
reader = PdfReader(SOURCE)


def resolve(obj):
    return obj.get_object() if hasattr(obj, "get_object") else obj


seen = {}
for page_no, page in enumerate(reader.pages, 1):
    resources = resolve(page.get("/Resources", {}))
    xobjects = resolve(resources.get("/XObject", {}))
    invocations = collections.Counter()
    try:
        content = ContentStream(page.get("/Contents"), reader)
        for operands, operator in content.operations:
            if operator == b"Do":
                invocations[str(operands[0])] += 1
    except Exception:
        pass
    rows = []
    for name, ref in xobjects.items():
        obj = resolve(ref)
        key = (
            getattr(ref, "idnum", None),
            getattr(ref, "generation", None),
        )
        subtype = str(obj.get("/Subtype"))
        row = {
            "name": str(name),
            "key": key,
            "subtype": subtype,
            "calls": invocations[str(name)],
            "bbox": list(obj.get("/BBox", [])),
            "matrix": list(obj.get("/Matrix", [])),
            "width": obj.get("/Width"),
            "height": obj.get("/Height"),
            "filter": str(obj.get("/Filter")),
        }
        rows.append(row)
        if key not in seen:
            seen[key] = dict(row, pages=[])
        seen[key]["pages"].append(page_no)
    if rows:
        print(f"page {page_no}")
        for row in rows:
            print(" ", row)

print("UNIQUE")
for key, row in seen.items():
    print(key, row)
