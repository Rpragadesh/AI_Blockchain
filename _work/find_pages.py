import pymupdf, json

PDF = r"P:\AI_Blockchain\_work\ModelSentinel_Final_Report.pdf"
doc = pymupdf.open(PDF)
print("PAGES:", doc.page_count)


def roman(n):
    vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
            (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
            (5, "V"), (4, "IV"), (1, "I")]
    out = []
    for v, s in vals:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


body_start = None
for i in range(doc.page_count):
    t = doc[i].get_text()
    if "CHAPTER 1" in t and "INTRODUCTION" in t:
        body_start = i
        break
if body_start is None:
    raise SystemExit("body start not found")
print("BODY START INDEX (0-based):", body_start, "=> front pages:", body_start)

targets = {
    "ch1": "CHAPTER 1",
    "ch2": "CHAPTER 2",
    "ch3": "CHAPTER 3",
    "ch4": "CHAPTER 4",
    "ch5": "CHAPTER 5",
    "ch6": "CHAPTER 6",
    "ch7": "CHAPTER 7",
    "s1_1": "1.1 INTRODUCTION",
    "s1_2": "1.2 INTRODUCTION TO MODELSENTINEL",
    "s1_2_1": "1.2.1 Behavioural",
    "s1_3": "1.3 ARCHITECTURE OVERVIEW",
    "s2_9": "2.9 Research Gap",
    "s3_1": "3.1 FEASIBILITY STUDY",
    "s3_2": "3.2 EXISTING SYSTEM",
    "s3_3": "3.3 PROPOSED SYSTEM",
    "s3_4": "3.4 ADVANTAGES",
    "s4_1": "4.1 ACTIVITY DIAGRAM",
    "s4_2": "4.2 COLLABORATION DIAGRAM",
    "s5_1": "5.1 Flask Dashboard Module",
    "s5_2": "5.2 Machine Learning Pipeline Module",
    "s5_3": "5.3 Fingerprint Engine Module",
    "s5_4": "5.4 Comparison and Anomaly Detection Module",
    "s5_5": "5.5 Smart Contract Module",
    "s5_6": "5.6 Audit Database Module",
    "s5_7": "5.7 Reporting Module",
    "s5_8": "5.8 Deployment and Execution",
    "s6_1": "6.1 Introduction",
    "s6_2": "6.2 Requirements",
    "s6_3": "6.3 Server-Side Script",
    "s6_4": "6.4 Programming Language",
    "s6_5": "6.5 Testing and Results",
    "s7_1": "7.1 CONCLUSION",
    "refs": "REFERENCES",
    "fig1": "Fig. 1.1",
    "fig2": "Fig. 1.2",
    "fig3": "Fig. 1.3",
    "fig4": "Fig. 1.4",
    "fig5": "Fig. 4.1",
    "fig6": "Fig. 4.2",
    "fig7": "Fig. 5.1",
    "fig8": "Fig. 6.5.1",
    "tab1": "Table 2.1",
    "tab2": "Table 3.1",
    "tab3": "Table 5.1",
    "tab4": "Table 5.2",
    "tab5": "Table 5.3",
    "tab6": "Table 6.1",
    "tab7": "Table 6.2",
    "tab8": "Table 6.3",
    "tab9": "Table 6.4",
    "tab10": "Table 6.5",
    "tab11": "Table 6.6",
}

page_map = {}
missing = []
for key, needle in targets.items():
    found = None
    for i in range(body_start, doc.page_count):
        if needle in doc[i].get_text():
            found = i
            break
    if found is None:
        missing.append((key, needle))
    else:
        page_map[key] = found - body_start + 1

# Front matter roman page numbers
front_first = {
    "p_abs": "Keywords:",
    "p_tam": "\u0b87\u0baf\u0ba8\u0bcd\u0ba4\u0bbf\u0bb0",
}
front_last = {
    "p_lof": "LIST OF FIGURES",
    "p_lot": "LIST OF TABLES",
}
for key, needle in front_first.items():
    for i in range(0, body_start):
        if needle in doc[i].get_text():
            page_map[key] = roman(i + 1)
            break
for key, needle in front_last.items():
    found = None
    for i in range(0, body_start):
        if needle in doc[i].get_text():
            found = i
    if found is not None:
        page_map[key] = roman(found + 1)
for key in list(front_first) + list(front_last):
    if key not in page_map:
        missing.append((key, front_first.get(key, front_last.get(key))))

print("\nPAGE MAP:")
for k in list(targets) + list(front_first) + list(front_last):
    print(f"  {k:6s} -> {page_map.get(k, 'MISSING')}")
print("MISSING:", missing)

with open(r"P:\AI_Blockchain\_work\page_map.json", "w", encoding="utf-8") as fh:
    json.dump(page_map, fh, indent=2)
print("WROTE page_map.json")
