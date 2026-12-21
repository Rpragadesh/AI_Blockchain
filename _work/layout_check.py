import pymupdf, io
d = pymupdf.open(r"P:\AI_Blockchain\_work\ModelSentinel_Final_Report.pdf")
out = io.StringIO()
for pi in list(range(0,12)) + [22,34,41,43]:
    p = d[pi]
    out.write(f"\n===== PAGE {pi+1} size={p.rect.width:.0f}x{p.rect.height:.0f} =====\n")
    for b in p.get_text("dict")["blocks"]:
        if "lines" not in b: continue
        for line in b["lines"]:
            text = "".join(s["text"] for s in line["spans"]).strip()
            if not text: continue
            s = line["spans"][0]
            out.write(f"  x={line['bbox'][0]:6.1f} y={line['bbox'][1]:6.1f} size={s['size']:4.1f} font={s['font'][:26]:26s} | {text[:110]}\n")
open(r"P:\AI_Blockchain\_work\layout_check.txt","w",encoding="utf-8").write(out.getvalue())
print("done")
