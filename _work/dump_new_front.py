import pymupdf
d = pymupdf.open(r"P:\AI_Blockchain\_work\ModelSentinel_Final_Report.pdf")
for i in range(min(14, d.page_count)):
    t = d[i].get_text()
    print(f"--- page {i+1} ---")
    print(t[:600].replace("\n"," | "))
