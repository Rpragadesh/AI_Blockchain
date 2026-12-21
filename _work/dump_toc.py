import pymupdf
d = pymupdf.open(r"P:\AI_Blockchain\_work\ModelSentinel_Final_Report.pdf")
out=[]
for i in [6,7,8,9]:
    out.append(f"--- page {i+1} ---\n"+d[i].get_text()[:1600].replace("\n"," | "))
open(r"P:\AI_Blockchain\_work\toc_dump.txt","w",encoding="utf-8").write("\n".join(out))
