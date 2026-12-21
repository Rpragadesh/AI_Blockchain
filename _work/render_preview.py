import pymupdf, os
src = r"P:\AI_Blockchain\_work\ModelSentinel_Final_Report.pdf"
out = r"P:\AI_Blockchain\_work\preview"
os.makedirs(out, exist_ok=True)
d = pymupdf.open(src)
pages = [1,2,3,4,5,6,7,8,9,10,11,23,25,35,42,44]
for p in pages:
    pix = d[p-1].get_pixmap(dpi=100)
    pix.save(os.path.join(out, f"page_{p:02d}.png"))
print("rendered", pages)
