from __future__ import annotations

import collections
from pathlib import Path

from pypdf import PdfReader
from pypdf.generic import IndirectObject


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
reader = PdfReader(SOURCE)
root = reader.trailer["/Root"]
struct = root.get("/StructTreeRoot")
print("Catalog keys:", sorted(map(str, root.keys())))
if not struct:
    raise SystemExit("No StructTreeRoot")
struct = struct.get_object()
print("StructTreeRoot keys:", sorted(map(str, struct.keys())))
print("RoleMap:", struct.get("/RoleMap"))

page_ids = {page.indirect_reference.idnum: index for index, page in enumerate(reader.pages, 1)}
counts = collections.Counter()
page_counts = collections.defaultdict(collections.Counter)
max_depth = 0
sample = []
visited = set()


def resolve(obj):
    return obj.get_object() if hasattr(obj, "get_object") else obj


def walk(node, depth=0, inherited_page=None):
    global max_depth
    max_depth = max(max_depth, depth)
    ref_id = None
    if isinstance(node, IndirectObject):
        ref_id = (node.idnum, node.generation)
        if ref_id in visited:
            return
        visited.add(ref_id)
    node = resolve(node)
    if isinstance(node, int):
        counts["MCID"] += 1
        if inherited_page:
            page_counts[inherited_page]["MCID"] += 1
        return
    if isinstance(node, list):
        for child in node:
            walk(child, depth, inherited_page)
        return
    if not hasattr(node, "get"):
        counts[type(node).__name__] += 1
        return

    page = inherited_page
    page_ref = node.get("/Pg")
    if isinstance(page_ref, IndirectObject):
        page = page_ids.get(page_ref.idnum, page)
    kind = str(node.get("/S") or node.get("/Type") or "dict")
    counts[kind] += 1
    if page:
        page_counts[page][kind] += 1
    if len(sample) < 100:
        sample.append(
            {
                "depth": depth,
                "kind": kind,
                "page": page,
                "title": str(node.get("/T") or ""),
                "alt": str(node.get("/Alt") or ""),
                "actual": str(node.get("/ActualText") or ""),
                "lang": str(node.get("/Lang") or ""),
            }
        )
    child = node.get("/K")
    if child is not None:
        walk(child, depth + 1, page)


walk(struct.get("/K"), 0, None)
print("Counts:", counts)
print("Max depth:", max_depth)
print("Page counts:")
for page_no in range(1, len(reader.pages) + 1):
    if page_counts[page_no]:
        print(page_no, dict(page_counts[page_no]))
print("Sample:")
for row in sample:
    print(row)
