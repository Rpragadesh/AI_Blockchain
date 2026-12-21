import pymupdf, io
d = pymupdf.open(r"P:\AI_Blockchain\_work\ModelSentinel_Final_Report.pdf")
out=[]
for i in range(6, 13):
    t = d[i].get_text()
    out.append(f"--- page {i+1} ---\n"+t[:900].replace("\n"," | "))
open(r"P:\AI_Blockchain\_work\front_dump.txt","w",encoding="utf-8").write("\n".join(out))
