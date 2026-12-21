import pymupdf

src = r"C:\Users\praga\Downloads\Final Report_Vathana (1).pdf"
out = r"P:\AI_Blockchain\_work\sample_report_full.txt"

d = pymupdf.open(src)
with open(out, "w", encoding="utf-8") as f:
    f.write(f"PAGES {d.page_count}\n")
    for i, p in enumerate(d):
        f.write(f"\n===== PAGE {i+1} =====\n")
        f.write(p.get_text())
print("done", d.page_count)
