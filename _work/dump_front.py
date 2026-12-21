import pymupdf, io, sys
src = r"C:\Users\praga\Downloads\Final Report_Vathana (1).pdf"
d = pymupdf.open(src)
out = io.StringIO()
for pi in [5,6,7,8]:
    p = d[pi]
    out.write(f"\n===== PAGE {pi+1} size={p.rect.width:.0f}x{p.rect.height:.0f} =====\n")
    for b in p.get_text("dict")["blocks"]:
        if "lines" not in b: continue
        for line in b["lines"]:
            text = "".join(s["text"] for s in line["spans"]).strip()
            if not text: continue
            s = line["spans"][0]
            out.write(f"  x={line['bbox'][0]:6.1f} y={line['bbox'][1]:6.1f} size={s['size']:4.1f} font={s['font'][:24]:24s} | {text[:100]}\n")
open(r"P:\AI_Blockchain\_work\sample_front.txt","w",encoding="utf-8").write(out.getvalue())
print("done")
