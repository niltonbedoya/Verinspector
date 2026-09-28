from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ContentStream, NameObject


SOURCE = Path(r"C:\Users\NILTO\Desktop\roberto\TPCAG2VS.pdf")
OUT = Path(r"D:\ABAIFolder\Verinspector\tmp\pdfs\tpcag2vs\agent_layout\stripped_sample.pdf")
PAGES = [1, 2, 3, 4, 7, 9, 12, 20, 63, 64]


reader = PdfReader(SOURCE)
writer = PdfWriter()
for page_no in PAGES:
    page = reader.pages[page_no - 1]
    content = ContentStream(page.get("/Contents"), reader)
    filtered = []
    in_text = 0
    for operands, operator in content.operations:
        if operator == b"BT":
            in_text += 1
            continue
        if operator == b"ET":
            in_text = max(0, in_text - 1)
            continue
        if not in_text:
            filtered.append((operands, operator))
    content.operations = filtered
    page[NameObject("/Contents")] = content
    writer.add_page(page)
writer.add_metadata({"/Title": "Temporary text stripping test"})
with OUT.open("wb") as stream:
    writer.write(stream)
print(OUT)
