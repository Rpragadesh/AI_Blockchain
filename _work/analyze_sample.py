import pymupdf

src = r"C:\Users\praga\Downloads\Final Report_Vathana (1).pdf"
d = pymupdf.open(src)

pages = [0, 1, 2, 4, 9, 19, 24, 27, 29, 32, 35, 37]
for pi in pages:
    p = d[pi]
    print(f"\n===== PAGE {pi+1} size={p.rect.width:.0f}x{p.rect.height:.0f} =====")
    dd = p.get_text("dict")
    for b in dd["blocks"]:
        if "lines" not in b:
            continue
        for line in b["lines"]:
            text = "".join(s["text"] for s in line["spans"]).strip()
            if not text:
                continue
            s = line["spans"][0]
            print(f"  x={line['bbox'][0]:6.1f} y={line['bbox'][1]:6.1f} size={s['size']:4.1f} font={s['font'][:28]:28s} | {text[:90]}")
