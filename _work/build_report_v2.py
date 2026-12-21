# -*- coding: utf-8 -*-
"""Builds the ModelSentinel project report to match the sample report layout."""
import os
import json
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = r"P:\AI_Blockchain\_work"
FIGS = os.path.join(BASE, "figs")
OUT_DOCX = os.path.join(BASE, "ModelSentinel_Final_Report.docx")
MAP_FILE = os.path.join(BASE, "page_map.json")

PAGE_MAP = {}
if os.path.exists(MAP_FILE):
    with open(MAP_FILE, "r", encoding="utf-8") as fh:
        PAGE_MAP = json.load(fh)


def pg(key, fallback="00"):
    return str(PAGE_MAP.get(key, fallback))


doc = Document()
doc.core_properties.title = ("ModelSentinel: An AI-Based Framework for Detecting Unauthorized "
                             "Machine Learning Model Changes Using Blockchain-Anchored Behavioral Fingerprints")
doc.core_properties.author = "R. Pragadesh"
doc.core_properties.subject = "M.E. Computer Science and Engineering Project Report"

# ------------------------------------------------------------------ page setup
sec = doc.sections[0]
sec.page_width = Inches(8.27)
sec.page_height = Inches(11.69)
sec.left_margin = Inches(1.0)
sec.right_margin = Inches(1.0)
sec.top_margin = Inches(1.0)
sec.bottom_margin = Inches(1.0)
sec.header_distance = Inches(0.5)
sec.footer_distance = Inches(0.5)

# ------------------------------------------------------------------ styles
normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(14)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)

for name in ("List Bullet", "List Number"):
    st = doc.styles[name]
    st.font.name = "Times New Roman"
    st.font.size = Pt(14)
    st.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    st.paragraph_format.line_spacing = 1.5
    st.paragraph_format.space_after = Pt(2)


def style_run(run, size=14, bold=False, italic=False, name="Times New Roman", color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:eastAsia"), name)
    rFonts.set(qn("w:cs"), name)


def body(text, indent=True, after=12, size=14, align="justify", bold=False, italic=False,
         before=0, spacing=1.5, name="Times New Roman"):
    p = doc.add_paragraph()
    p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    r = p.add_run(text)
    style_run(r, size=size, bold=bold, italic=italic, name=name)
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = spacing
    pf.space_after = Pt(after)
    pf.space_before = Pt(before)
    if indent:
        pf.first_line_indent = Inches(0.9)
    return p


def chap_head(num, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("CHAPTER %s" % num)
    style_run(r1, size=18, bold=True)
    r1.add_break()
    r2 = p.add_run(title.upper())
    style_run(r2, size=18, bold=True)
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(34)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    return p


def h_big(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    style_run(r, size=16, bold=True)
    pf = p.paragraph_format
    pf.space_before = Pt(18)
    pf.space_after = Pt(8)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    return p


def h_sec(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    style_run(r, size=14, bold=True)
    pf = p.paragraph_format
    pf.space_before = Pt(16)
    pf.space_after = Pt(6)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    return p


def h_mod(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    style_run(r, size=14, bold=True, italic=True)
    pf = p.paragraph_format
    pf.space_before = Pt(14)
    pf.space_after = Pt(6)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    return p


def h_sub(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    style_run(r, size=14, bold=True, italic=True)
    pf = p.paragraph_format
    pf.space_before = Pt(12)
    pf.space_after = Pt(4)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.keep_with_next = True
    return p


def bullets(items, size=14):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        r = p.add_run(item)
        style_run(r, size=size)
        pf = p.paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        pf.line_spacing = 1.5
        pf.space_after = Pt(2)
        pf.left_indent = Inches(0.55)
        pf.first_line_indent = Inches(-0.25)


def page_break():
    doc.add_page_break()


def set_table_borders(table, none=True):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "none" if none else "single")
        el.set(qn("w:sz"), "0" if none else "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")
        borders.append(el)
    tblPr.append(borders)


def cell_text(cell, text, size=12, bold=False, align="left", italic=False, indent=0.0):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    if indent:
        p.paragraph_format.left_indent = Inches(indent)
    r = p.add_run(text)
    style_run(r, size=size, bold=bold, italic=italic)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE


def plain_table(headers, rows, widths, font_size=12, header_size=12):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, none=True)
    for i, h in enumerate(headers):
        cell_text(table.rows[0].cells[i], h, size=header_size, bold=True, align="center")
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            bold = False
            align = "left"
            indent = 0.0
            if i == 0:
                align = "center"
            if i == len(row) - 1:
                align = "center"
            cell_text(cells[i], str(val), size=font_size, bold=bold, align=align, indent=indent)
    for row in table.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
    return table


def add_table(headers, rows, caption=None, widths=None, font_size=10.5):
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = cp.add_run(caption)
        style_run(rc, size=11, bold=True)
        cp.paragraph_format.space_before = Pt(10)
        cp.paragraph_format.space_after = Pt(4)
        cp.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        style_run(r, size=font_size, bold=True)
        p.paragraph_format.space_after = Pt(2)
    for row_data in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row_data):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i != 0 else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            style_run(r, size=font_size)
            p.paragraph_format.space_after = Pt(2)
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    after = doc.add_paragraph()
    after.paragraph_format.space_after = Pt(2)
    return table


def add_figure(filename, caption, width=6.1):
    path = os.path.join(FIGS, filename)
    if not os.path.exists(path):
        body("[Figure missing: %s]" % filename, align="center", indent=False)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(width))
    cp = doc.add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cp.add_run(caption)
    style_run(r, size=11, bold=True)
    cp.paragraph_format.space_after = Pt(12)


def code_block(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.right_indent = Inches(0.2)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(10)
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr.append(shd)
    lines = text.strip("\n").split("\n")
    for i, line in enumerate(lines):
        r = p.add_run(line)
        style_run(r, size=9, name="Consolas")
        if i < len(lines) - 1:
            r.add_break()


def add_page_field(paragraph):
    run = paragraph.add_run()
    f1 = OxmlElement("w:fldChar")
    f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = " PAGE "
    f2 = OxmlElement("w:fldChar")
    f2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "1"
    f3 = OxmlElement("w:fldChar")
    f3.set(qn("w:fldCharType"), "end")
    run._r.append(f1)
    run._r.append(it)
    run._r.append(f2)
    run._r.append(t)
    run._r.append(f3)
    style_run(run, size=11, name="Arial")


def set_numbering(section, fmt, start=1):
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    pn = OxmlElement("w:pgNumType")
    pn.set(qn("w:fmt"), fmt)
    pn.set(qn("w:start"), str(start))
    sectPr.append(pn)


def front_heading(text, size=14):
    body(text, indent=False, align="center", size=size, bold=True, after=16)


def blank_lines(n, size=14):
    for _ in range(n):
        p = doc.add_paragraph()
        r = p.add_run("")
        style_run(r, size=size)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE


# ================================================================== COVER PAGE
cover_title = [
    "MODELSENTINEL: AN AI-BASED FRAMEWORK",
    "FOR DETECTING UNAUTHORIZED MACHINE",
    "LEARNING MODEL CHANGES USING",
    "BLOCKCHAIN-ANCHORED BEHAVIORAL FINGERPRINTS",
]
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(104)
p.paragraph_format.space_after = Pt(16)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
for i, line in enumerate(cover_title):
    r = p.add_run(line)
    style_run(r, size=17, bold=True)
    if i < len(cover_title) - 1:
        r.add_break()

body("PROJECT REPORT", align="center", indent=False, size=15, bold=True, before=14, after=34, spacing=1.0)
body("Submitted by", align="center", indent=False, size=14, bold=True, italic=True, after=22, spacing=1.0)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.LEFT
p.paragraph_format.left_indent = Inches(1.0)
p.paragraph_format.space_after = Pt(40)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
p.paragraph_format.tab_stops.add_tab_stop(Inches(4.0), WD_TAB_ALIGNMENT.LEFT)
r = p.add_run("R. PRAGADESH\t113325405003")
style_run(r, size=14, bold=True)

body("In partial fulfilment for the award of the degree Of", align="center", indent=False,
     size=14, bold=True, italic=True, after=4, spacing=1.0)
body("MASTER OF ENGINEERING", align="center", indent=False, size=14, bold=True, after=4, spacing=1.0)
body("In", align="center", indent=False, size=14, bold=True, italic=True, after=4, spacing=1.0)
body("COMPUTER SCIENCE AND ENGINEERING", align="center", indent=False, size=14, bold=True, after=4, spacing=1.0)
body("VELAMMAL INSTITUTE OF TECHNOLOGY", align="center", indent=False, size=14, bold=True, after=4, spacing=1.0)
body("CHENNAI 601 204", align="center", indent=False, size=14, bold=True, after=24, spacing=1.0)
body("ANNA UNIVERSITY: CHENNAI 600 025", align="center", indent=False, size=14, bold=True, after=4, spacing=1.0)
body("NOVEMBER 2026", align="center", indent=False, size=14, bold=True, after=0, spacing=1.0)
page_break()

# ================================================================== BONAFIDE CERTIFICATE
front_heading("BONAFIDE CERTIFICATE")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(0)
r = p.add_run("Certified that this Project Report titled ")
style_run(r, size=12)
r = p.add_run('"MODELSENTINEL: AN AI-BASED FRAMEWORK FOR DETECTING UNAUTHORIZED '
              'MACHINE LEARNING MODEL CHANGES USING BLOCKCHAIN-ANCHORED BEHAVIORAL FINGERPRINTS"')
style_run(r, size=12, bold=True)
r = p.add_run(" is the bonafide work of ")
style_run(r, size=12)
r = p.add_run("R. PRAGADESH (113325405003)")
style_run(r, size=12, bold=True)
r = p.add_run(" who carried out the project work under my supervision.")
style_run(r, size=12)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(265)
p.paragraph_format.space_after = Pt(0)

sig = doc.add_table(rows=1, cols=2)
sig.alignment = WD_TABLE_ALIGNMENT.CENTER
sig.autofit = False
set_table_borders(sig, none=True)
left, right = sig.rows[0].cells
left.width = Inches(3.2)
right.width = Inches(3.1)

for cell, lines in (
    (left, [("SIGNATURE", False, "center"),
            ("Dr. R. VENKADESH, M.E., Ph.D.", True, "left"),
            ("Head of the Department,", False, "left"),
            ("Department of CSE,", False, "left"),
            ("Velammal Institute of Technology,", False, "left"),
            ("Panchetti - 601204.", False, "left")]),
    (right, [("SIGNATURE", False, "center"),
             ("Mr. K. GOVINDASAMY, M.E.", True, "left"),
             ("SUPERVISOR", False, "left"),
             ("Assistant Professor", False, "left"),
             ("Department of CSE,", False, "left"),
             ("Velammal Institute of Technology,", False, "left"),
             ("Panchetti - 601204.", False, "left")]),
):
    cell.text = ""
    first = True
    for text, bold, align in lines:
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        first = False
        p.alignment = {"left": WD_ALIGN_PARAGRAPH.LEFT,
                       "center": WD_ALIGN_PARAGRAPH.CENTER}[align]
        r = p.add_run(text)
        style_run(r, size=12, bold=bold)
        p.paragraph_format.space_after = Pt(2 if text != "SIGNATURE" else 8)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
page_break()

# ================================================================== VIVA-VOCE
body("MODELSENTINEL: AN AI-BASED FRAMEWORK FOR DETECTING UNAUTHORIZED MACHINE LEARNING "
     "MODEL CHANGES USING BLOCKCHAIN-ANCHORED BEHAVIORAL FINGERPRINTS",
     align="center", indent=False, size=12, bold=True, after=14, spacing=1.0)
body("VIVA-VOCE EXAMINATION", align="center", indent=False, size=14, bold=True, after=16, spacing=1.0)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(0)
r = p.add_run("The viva-voce examination of this project work was done as part of the Master's "
              "Degree in Computer Science and Engineering held on ")
style_run(r, size=12)
r = p.add_run("12.11.2026")
style_run(r, size=12, bold=True)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(165)
p.paragraph_format.space_after = Pt(0)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.LEFT
p.paragraph_format.left_indent = Inches(0.9)
p.paragraph_format.space_after = Pt(0)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
p.paragraph_format.tab_stops.add_tab_stop(Inches(4.3), WD_TAB_ALIGNMENT.LEFT)
r = p.add_run("R. PRAGADESH\t113325405003")
style_run(r, size=14, bold=True)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(190)
p.paragraph_format.space_after = Pt(0)

ex = doc.add_table(rows=1, cols=2)
ex.alignment = WD_TABLE_ALIGNMENT.CENTER
ex.autofit = False
set_table_borders(ex, none=True)
for cell, text in ((ex.rows[0].cells[0], "INTERNAL EXAMINER"),
                   (ex.rows[0].cells[1], "EXTERNAL EXAMINER")):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    style_run(r, size=12, bold=True)
    p.paragraph_format.space_after = Pt(0)
for cell in ex.rows[0].cells:
    cell.width = Inches(3.1)
page_break()

# ================================================================== ACKNOWLEDGEMENT
front_heading("ACKNOWLEDGEMENT")
body("I express my sincere gratitude to the Almighty God for His abundant blessings and grace, "
     "which enabled me to complete this project work successfully.")
body("I extend my heartfelt thanks to our beloved Chairman Shri. M. V. Muthuramalingam, our respected "
     "Director Shri. M. V. M. Sasi Kumar, our Advisors Prof. K. Razak and Shri. M. Vasu, our Principal "
     "Dr. N. Balaji and Vice Principal Dr. S. Soundararajan for providing the necessary facilities, "
     "a conducive environment and constant encouragement throughout the course of this project.")
body("I am extremely thankful to Dr. R. Venkadesh, M.E., Ph.D., Head of the Department, Department of "
     "Computer Science and Engineering, for his valuable guidance and support. I also thank the Project "
     "Coordinator and the teaching and non-teaching staff of the department for their timely help and "
     "suggestions.")
body("I am deeply indebted to my guide Mr. K. Govindasamy, M.E., Assistant Professor, Department of "
     "Computer Science and Engineering, for his inspiring guidance, patient supervision, constructive "
     "criticism and constant encouragement at every stage of this work. His insights into machine learning "
     "security and blockchain systems shaped both the design and the implementation of this project.")
body("I sincerely thank my parents and friends for their moral support, patience and cooperation, which "
     "kept me motivated throughout the project. Their encouragement made the completion of this report "
     "possible.")
body("R. PRAGADESH", align="right", indent=False, bold=True, before=12, after=0)
page_break()

# ================================================================== ABSTRACT
front_heading("ABSTRACT")
body("Machine learning models drive decisions in finance, healthcare and public services, and a silently "
     "swapped model can go unnoticed. File hashing and digital signatures verify the stored artifact, but "
     "they cannot distinguish a legitimate retrain from a malicious change: every retrained model produces "
     "a new hash. Watermarking and drift monitoring address ownership and input distribution, not "
     "behaviour-level integrity.", indent=False)
body("ModelSentinel identifies a model by its predictions on a fixed, versioned reference set. Prediction "
     "labels and probability vectors are canonicalised into deterministic JSON and hashed with SHA-256 to "
     "produce a behavioural fingerprint. The fingerprint, manifest hash and metadata are registered in the "
     "ModelFingerprintRegistry smart contract on a local Hardhat blockchain, making later alteration "
     "evident.", indent=False)
body("Candidates are submitted as safe JSON descriptors, so untrusted model files are never executed. The "
     "framework recomputes the candidate fingerprint, compares it with the baseline, and computes label "
     "agreement and probability divergence. It classifies the candidate as unchanged, authorised update, "
     "behavioural drift or tampered. Every decision is written to an append-only audit database and "
     "exported as JSON, CSV or PDF. Scenario tests separate authorised updates from attacks.", indent=False)
body("Keywords: Behavioural Fingerprinting, Machine Learning Security, Blockchain, Smart Contract, "
     "Model Integrity.", indent=False, italic=True)
page_break()

# ================================================================== TAMIL ABSTRACT
front_heading("ABSTRACT (TAMIL)")
tamil_paras = [
    "இயந்திர கற்றல் மாதிரிகள் இன்று முக்கியமான முடிவுகளை எடுக்கப் பயன்படுகின்றன. "
    "ஒரு மாதிரி அனுமதியின்றி மாற்றப்பட்டாலோ, வேறொரு மாதிரியால் மாற்றப்பட்டாலோ அதைக் "
    "கண்டறிவது கடினம். கோப்பு ஹாஷிங் மற்றும் மின்னணு கையொப்ப முறைகள் கோப்பின் "
    "பைட்டுகள் மாறியிருப்பதை மட்டுமே காட்டுகின்றன; சட்டப்பூர்வமான மறுபயிற்சிக்கும் "
    "தீங்கிழைக்கும் மாற்றத்திற்கும் இடையிலான வேறுபாட்டை அவை அறிய முடியாது.",
    "இந்த ஆய்வறிக்கை, மாதிரியின் நடத்தையை அடிப்படையாகக் கொண்ட பிளாக்செயின் "
    "ஆதாரமுள்ள கைரேகை முறையை (ModelSentinel) முன்மொழிகிறது. நிலையான குறிப்பு "
    "தரவுத்தொகுப்பில் மாதிரி அளிக்கும் கணிப்புகளைத் தரப்படுத்தி, SHA-256 மூலம் "
    "ஹாஷ் செய்து ஒரு சிறிய நடத்தை கைரேகை உருவாக்கப்படுகிறது. இந்தக் கைரேகை "
    "ModelFingerprintRegistry எனும் ஸ்மார்ட் ஒப்பந்தத்தில் பதிவு செய்யப்படுவதால், "
    "பின்னர் நடைபெறும் மாற்றங்களைக் கண்டறிய முடியும். வேட்பு மாதிரிகள் பாதுகாப்பான "
    "JSON விவரக்குறிப்புகளாகச் சமர்ப்பிக்கப்படுவதால், நம்பகமற்ற கோப்புகள் "
    "இயக்கப்படுவதில்லை. கைரேகை ஒப்பீடு, ஒப்பந்த அளவு மற்றும் நிகழ்தகவு வேறுபாடு "
    "ஆகியவற்றின் அடிப்படையில் மாதிரி மாற்றமில்லாதது, அங்கீகரிக்கப்பட்ட புதுப்பிப்பு, "
    "நடத்தை விலகல் அல்லது தீங்கிழைக்கும் மாற்றம் என வகைப்படுத்தப்படுகிறது. "
    "முடிவுகள் தணிக்கைத் தளத்தில் பதிவு செய்யப்பட்டு அறிக்கைகளாக வெளியிடப்படுகின்றன.",
]
for para in tamil_paras:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(para)
    style_run(r, size=12.5, name="Nirmala UI")
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.first_line_indent = Inches(0.9)
page_break()

# ================================================================== TABLE OF CONTENTS
front_heading("TABLE OF CONTENTS", size=16)
toc_rows = [
    ("", "ABSTRACT (ENGLISH)", pg("p_abs", "V"), True),
    ("", "ABSTRACT (TAMIL)", pg("p_tam", "VI"), True),
    ("", "LIST OF FIGURES", pg("p_lof", "VIII"), True),
    ("", "LIST OF TABLES", pg("p_lot", "IX"), True),
    ("1", "INTRODUCTION", pg("ch1", "1"), True),
    ("", "1.1  Introduction", pg("s1_1", "1"), False),
    ("", "1.2  Introduction to ModelSentinel", pg("s1_2", "2"), False),
    ("", "1.2.1  Behavioural Fingerprinting", pg("s1_2_1", "3"), False),
    ("", "1.3  Architecture Overview", pg("s1_3", "4"), False),
    ("2", "LITERATURE REVIEW", pg("ch2", "7"), True),
    ("", "2.9  Research Gap", pg("s2_9", "14"), False),
    ("3", "SYSTEM ANALYSIS", pg("ch3", "16"), True),
    ("", "3.1  Feasibility Study", pg("s3_1", "16"), False),
    ("", "3.2  Existing System", pg("s3_2", "17"), False),
    ("", "3.3  Proposed System", pg("s3_3", "19"), False),
    ("", "3.4  Advantages of the Proposed System", pg("s3_4", "21"), False),
    ("4", "SYSTEM DESIGN", pg("ch4", "23"), True),
    ("", "4.1  Activity Diagram", pg("s4_1", "23"), False),
    ("", "4.2  Collaboration Diagram", pg("s4_2", "24"), False),
    ("5", "PROJECT MODULES", pg("ch5", "26"), True),
    ("", "5.1  Flask Dashboard Module", pg("s5_1", "26"), False),
    ("", "5.2  Machine Learning Pipeline Module", pg("s5_2", "27"), False),
    ("", "5.3  Fingerprint Engine Module", pg("s5_3", "28"), False),
    ("", "5.4  Comparison and Anomaly Detection Module", pg("s5_4", "29"), False),
    ("", "5.5  Smart Contract Module", pg("s5_5", "30"), False),
    ("", "5.6  Audit Database Module", pg("s5_6", "32"), False),
    ("", "5.7  Reporting Module", pg("s5_7", "33"), False),
    ("", "5.8  Deployment and Execution", pg("s5_8", "34"), False),
    ("6", "SYSTEM REQUIREMENTS", pg("ch6", "36"), True),
    ("", "6.1  Introduction", pg("s6_1", "36"), False),
    ("", "6.2  Requirements", pg("s6_2", "36"), False),
    ("", "6.3  Server-Side Script", pg("s6_3", "38"), False),
    ("", "6.4  Programming Language", pg("s6_4", "39"), False),
    ("", "6.5  Testing and Results", pg("s6_5", "40"), False),
    ("7", "CONCLUDING REMARKS", pg("ch7", "46"), True),
    ("", "7.1  Conclusion", pg("s7_1", "46"), False),
    ("", "REFERENCES", pg("refs", "48"), True),
]
table = doc.add_table(rows=1, cols=3)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False
set_table_borders(table, none=True)
for i, text in enumerate(["CHAPTER NO", "TITLE", "PAGE NO"]):
    cell_text(table.rows[0].cells[i], text, size=11, bold=True, align="center")
for num, title, page, is_main in toc_rows:
    cells = table.add_row().cells
    cell_text(cells[0], num, size=11, bold=is_main, align="center")
    cell_text(cells[1], title, size=11, bold=is_main, align="left", indent=0.0 if is_main else 0.2)
    cell_text(cells[2], page, size=11, bold=is_main, align="center")
for row in table.rows:
    row.cells[0].width = Inches(1.25)
    row.cells[1].width = Inches(3.95)
    row.cells[2].width = Inches(1.05)
page_break()

# ================================================================== LIST OF FIGURES
front_heading("LIST OF FIGURES")
fig_rows = [
    ("Fig. 1.1", "Behavioural Fingerprint Generation and Verification", pg("fig1", "3")),
    ("Fig. 1.2", "ModelSentinel System Architecture", pg("fig2", "4")),
    ("Fig. 1.3", "Data Flow Diagram - Level 0", pg("fig3", "5")),
    ("Fig. 1.4", "Data Flow Diagram - Level 1", pg("fig4", "6")),
    ("Fig. 4.1", "Activity Diagram", pg("fig5", "23")),
    ("Fig. 4.2", "Collaboration Diagram", pg("fig6", "24")),
    ("Fig. 5.1", "Module Interaction Diagram", pg("fig7", "26")),
    ("Fig. 6.5.1", "Behavioural Agreement Scores for Verification Scenarios", pg("fig8", "43")),
]
table = doc.add_table(rows=1, cols=3)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False
set_table_borders(table, none=True)
for i, text in enumerate(["FIGURE NO", "TITLE", "PAGE NO"]):
    cell_text(table.rows[0].cells[i], text, size=14, bold=True, align="center")
for num, title, page in fig_rows:
    cells = table.add_row().cells
    cell_text(cells[0], num, size=12, align="center")
    cell_text(cells[1], title, size=12, align="left")
    cell_text(cells[2], page, size=12, align="center")
for row in table.rows:
    row.cells[0].width = Inches(1.35)
    row.cells[1].width = Inches(3.95)
    row.cells[2].width = Inches(0.95)
page_break()

# ================================================================== LIST OF TABLES
front_heading("LIST OF TABLES")
table_rows = [
    ("Table 2.1", "Summary of Reviewed Literature", pg("tab1", "14")),
    ("Table 3.1", "Comparison of Existing and Proposed Systems", pg("tab2", "20")),
    ("Table 5.1", "List of Modules", pg("tab3", "26")),
    ("Table 5.2", "Smart Contract Functions", pg("tab4", "30")),
    ("Table 5.3", "Audit Database Schema", pg("tab5", "32")),
    ("Table 6.1", "Hardware Requirements", pg("tab6", "36")),
    ("Table 6.2", "Software Requirements", pg("tab7", "37")),
    ("Table 6.3", "Test Environment", pg("tab8", "40")),
    ("Table 6.4", "Functional Test Cases", pg("tab9", "41")),
    ("Table 6.5", "Scenario-Based Verification Results", pg("tab10", "42")),
    ("Table 6.6", "Measured Performance of the Prototype", pg("tab11", "44")),
]
table = doc.add_table(rows=1, cols=3)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False
set_table_borders(table, none=True)
for i, text in enumerate(["TABLE NO", "TABLE", "PAGE NO"]):
    cell_text(table.rows[0].cells[i], text, size=14, bold=True, align="center")
for num, title, page in table_rows:
    cells = table.add_row().cells
    cell_text(cells[0], num, size=12, align="center")
    cell_text(cells[1], title, size=12, align="left")
    cell_text(cells[2], page, size=12, align="center")
for row in table.rows:
    row.cells[0].width = Inches(1.35)
    row.cells[1].width = Inches(3.95)
    row.cells[2].width = Inches(0.95)

# body section starts on a new page
body_sec = doc.add_section(WD_SECTION.NEW_PAGE)

# ================================================================== CHAPTER 1
chap_head("1", "INTRODUCTION")

h_big("1.1 INTRODUCTION")
body("Machine learning has moved from experimental notebooks into production systems that approve loans, "
     "screen medical images, rank search results and control industrial processes. Once a model is deployed, "
     "it becomes a valuable digital asset and, at the same time, a soft target. An adversary who can reach "
     "the model store may replace the approved model with a backdoored clone, alter a few parameters, or "
     "swap in a model trained on manipulated data. Because the replacement still accepts the same input "
     "schema and usually returns plausible predictions, such changes can remain undetected for months.")
body("The conventional answer to this problem is file-level integrity checking. A SHA-256 checksum of the "
     "model file, a digital signature from the publisher, or a hash recorded in a centralized database can "
     "show that a file has changed. These controls answer the question \"are these the same bytes?\" but not "
     "the question that matters in operation: \"is this still the model we approved, and if it changed, was "
     "the change authorised?\" A legitimate retraining run on fresh data produces a completely different "
     "file and hash, so a file-based alarm cannot separate routine model maintenance from an attack. This "
     "is the gap that motivates the present work.")
body("The attack surface of a production model spans the entire machine learning lifecycle. During "
     "development, an attacker may poison the training data or inject a trojan trigger. During packaging, "
     "the model file may be replaced, pickled objects may carry malicious code, or hyperparameters may be "
     "silently altered. During deployment, an adversary may substitute a different model behind the same "
     "API, roll back to an older vulnerable version, or modify the inference service so that it uses a "
     "different decision path. After deployment, unauthorized fine-tuning, pruning, distillation and "
     "model extraction can all change behaviour while preserving the public interface.")
body("Each of these threats has received attention in isolation. Poisoning defences examine training "
     "updates, watermarking schemes attempt to prove ownership, and drift monitors watch the input "
     "distribution. What is often missing is a simple, auditable mechanism that answers whether the model "
     "currently serving requests is behaviourally the model that was approved. ModelSentinel is designed "
     "around that question.")

h_big("1.2 INTRODUCTION TO MODELSENTINEL")
body("ModelSentinel is a Flask-based framework that enrols a baseline model, computes its behavioural "
     "fingerprint on a fixed reference set, and registers the fingerprint and associated metadata in the "
     "ModelFingerprintRegistry smart contract on a local Hardhat blockchain. When a candidate model is "
     "presented for verification, it is described by a safe JSON descriptor containing its predictions on "
     "the same reference set. The framework validates the descriptor, recomputes the fingerprint, retrieves "
     "the registered record, and compares the two behaviours.")
body("The comparison produces a label-agreement score and a probability-divergence score. A decision engine "
     "uses configurable thresholds to classify the candidate as unchanged, an authorised update, behavioural "
     "drift requiring manual review, or a tampered/unauthorised model. The full evidence, including the "
     "descriptor hash, both fingerprints, the comparison scores, the on-chain transaction hash and the final "
     "decision, is written to an append-only audit database and exported as JSON, CSV or PDF. A web "
     "dashboard provides enrolment, verification, history and report pages, so the workflow can be operated "
     "without command-line knowledge.")
body("The objectives of the work are to design a behaviour-centric model identity that is stable for an "
     "unchanged model and sensitive to meaningful changes; to generate a compact, deterministic fingerprint "
     "from predictions on a fixed, versioned reference set; to anchor fingerprints and model metadata in a "
     "Solidity smart contract so that later alteration becomes evident; to analyse candidate models through "
     "safe JSON descriptors without executing untrusted model files; to distinguish authorised retraining "
     "from tampering using agreement and divergence metrics with configurable thresholds; and to maintain a "
     "complete, append-only audit trail with JSON, CSV and PDF reports for auditors.")
body("The scope of this project is the design, implementation and evaluation of a prototype integrity "
     "verification framework for supervised machine learning classifiers. The prototype supports tabular "
     "classification models built with scikit-learn, a local Ethereum-compatible blockchain provided by "
     "Hardhat, and a single-organization trust model in which the model owner and the auditor use the same "
     "dashboard. Multi-tenant access control, public blockchain deployment and support for large deep "
     "learning models are outside the present scope and are discussed as future enhancements.")

h_sub("1.2.1 Behavioural Fingerprinting")
body("Two models that are functionally equivalent may have very different files, while two models with "
     "almost identical files may behave differently on rare inputs. File identity is therefore a poor proxy "
     "for behavioural identity. A behavioural fingerprint captures a model's response to a fixed, "
     "representative set of inputs. If the reference set and the serialization rules are fixed, the "
     "fingerprint becomes a deterministic function of the model's decision behaviour. Any meaningful change "
     "in the model, whether from retraining, fine-tuning or tampering, changes the fingerprint; an identical "
     "model always reproduces it. This property makes behavioural fingerprints attractive for versioning, "
     "regression testing and integrity verification.")
body("A fingerprint alone, however, is only a number. To be trustworthy it must be stored somewhere that "
     "the model owner cannot quietly rewrite after an incident. A blockchain provides exactly this property: "
     "records are append-only, timestamped and independently verifiable. Anchoring a behavioural "
     "fingerprint in a smart contract therefore combines behaviour-level identity with evidence-level "
     "immutability.")
body("The reference set R is a fixed list of inputs drawn once from a held-out split using stratified "
     "sampling with a recorded random seed. The list, its order and the preprocessing pipeline are frozen "
     "and described by a manifest file whose SHA-256 hash is stored with every fingerprint. This prevents a "
     "subtle attack in which an attacker changes the reference set to make a different model look identical.")
body("For each input x in R, the model returns a probability vector p(x). The engine records the predicted "
     "label and the probabilities rounded to six decimal places. Rounding suppresses insignificant "
     "floating-point differences between runs while preserving meaningful changes. The records are "
     "serialized as canonical JSON: keys sorted, separators fixed, UTF-8 encoding and no insignificant "
     "whitespace. The fingerprint is the SHA-256 digest of the canonical byte string. Formally, for a model "
     "M and reference set R = {x1, ..., xN},")
body("F(M) = SHA-256( canonical_json( { (argmax p(xi), round(p(xi), 6)) | i = 1..N } ) ).",
     indent=False, align="center", italic=True, after=12)
body("The design has three consequences. An unchanged model always reproduces the same fingerprint, so "
     "verification is exact and cheap. Any change that alters a prediction or a probability beyond the "
     "rounding precision changes the fingerprint, so tampering is visible. And because the fingerprint is a "
     "hash, it reveals nothing about individual predictions, which limits leakage of model behaviour.")
body("A fingerprint by itself cannot say how different two models are. For that reason the design also "
     "retains the reference prediction vectors in the descriptor and in the audit database, protected by "
     "their own hash. The comparison module can then compute graded scores rather than a binary mismatch.")
add_figure("fig_pipeline.png", "Fig. 1.1: Behavioural Fingerprint Generation and Verification", width=6.1)

h_big("1.3 ARCHITECTURE OVERVIEW")
body("The architecture has five layers. The presentation layer is a Flask dashboard with pages for "
     "enrolment, verification, history and reports. The application layer coordinates requests and applies "
     "validation and decision logic. The machine learning layer trains models and produces reference "
     "predictions. The trust layer consists of the fingerprint engine and the ModelFingerprintRegistry "
     "smart contract. The persistence layer contains the audit database and the report store.")
body("Figure 1.2 shows the components and their interactions. A model owner or auditor interacts with the "
     "dashboard. Enrolment flows from the reference dataset and baseline model through the ML pipeline to "
     "the fingerprint engine, which writes the fingerprint to the smart contract. Verification flows from a "
     "candidate descriptor through validation, fingerprint recomputation and comparison, then to a decision "
     "that is anchored as a new record and written to the audit database. The reporting module reads the "
     "audit database and produces JSON, CSV and PDF outputs.")
add_figure("fig_architecture.png", "Fig. 1.2: ModelSentinel System Architecture", width=6.1)
body("The separation between the trust layer and the persistence layer is intentional. The audit database "
     "holds rich evidence for investigation, while the smart contract holds only the compact fingerprint "
     "and metadata. Even if the database is altered, the on-chain record can be used to detect the "
     "discrepancy. Conversely, the blockchain is not used as a bulk store; it is used only for the small "
     "amount of data that must be immutable.")
body("The level-0 data flow diagram in Figure 1.3 treats ModelSentinel as a single process. The model owner "
     "or auditor supplies a descriptor or an enrolment request and receives a decision and a report. The "
     "blockchain network receives fingerprint records and returns the registered record during "
     "verification. The audit database stores evidence and results.")
add_figure("fig_dfd0.png", "Fig. 1.3: Data Flow Diagram - Level 0", width=5.9)
body("The level-1 diagram in Figure 1.4 decomposes the system into six processes. Process 1.0 manages "
     "model and descriptor intake. Process 2.0 computes the behavioural fingerprint. Process 3.0 compares "
     "the candidate with the baseline. Process 4.0 anchors or verifies the record on-chain. Process 5.0 "
     "records audit evidence. Process 6.0 generates reports. The data stores D1 to D4 hold models, "
     "fingerprints, audit entries and reports respectively.")
add_figure("fig_dfd1.png", "Fig. 1.4: Data Flow Diagram - Level 1", width=6.1)
body("The remainder of the report follows this structure. Chapter 2 reviews related work on model "
     "fingerprinting, watermarking, blockchain-based provenance and federated learning security. Chapter 3 "
     "analyses the existing system and presents the proposed system. Chapter 4 gives the activity and "
     "collaboration views of the design. Chapter 5 describes the project modules. Chapter 6 specifies the "
     "hardware, software and server-side requirements and reports the testing results. Chapter 7 concludes "
     "the report and outlines future work.")
page_break()

# ================================================================== CHAPTER 2
chap_head("2", "LITERATURE REVIEW")
body("This chapter reviews representative work on model intellectual property protection, model "
     "watermarking, verifiable training, blockchain-based provenance and secure federated learning. The aim "
     "is to identify which ideas can be reused for post-deployment integrity verification and which gaps "
     "remain. The reviewed papers are summarised in Table 2.1 at the end of the chapter.")

h_big("2.1 Enhancing Model Intellectual Property Protection with Robustness Fingerprint Technology")
body("Yan et al. [1] address the intellectual property protection of deep neural networks through "
     "robustness fingerprints. Instead of embedding a secret mark into the parameters, the authors derive "
     "an identity from the model's responses to a selected set of inputs, and design the fingerprint so that "
     "it remains stable under common transformations such as fine-tuning, pruning and compression. "
     "Ownership can then be verified by querying the suspect model and comparing its responses with the "
     "registered fingerprint. The work demonstrates that behaviour is a practical basis for model identity "
     "and that carefully chosen reference inputs improve robustness.")
body("The limitation, from the perspective of integrity monitoring, is that the fingerprint is primarily an "
     "ownership instrument. It is not integrated with a versioned registry, does not provide an immutable "
     "timestamp, and does not define an operational decision procedure for separating an authorised "
     "retraining run from an attack. ModelSentinel adopts the behavioural idea but adds canonical "
     "serialization, on-chain anchoring, versioning and an audit workflow. The paper is therefore the base "
     "paper for this project.")
body("AUTHOR: Yan et al.", indent=False, after=0)
body("YEAR: 2025", indent=False, after=12)

h_big("2.2 BIT-FL: Blockchain-Enabled Incentivized and Secure Federated Learning Framework")
body("Ying et al. [2] propose BIT-FL, a blockchain-enabled framework for federated learning that combines "
     "incentive mechanisms with security guarantees. Smart contracts coordinate participating clients, "
     "record contributions and distribute rewards, while cryptographic techniques protect the privacy of "
     "local updates. The blockchain acts as a shared source of truth that neither the server nor an "
     "individual client can unilaterally rewrite.")
body("BIT-FL demonstrates that smart contracts are a practical coordination and accountability layer for "
     "machine learning workflows. Its focus is the training phase and the honesty of participants rather "
     "than the identity of a deployed model. ModelSentinel borrows the accountability pattern but applies it "
     "after training, when the question is whether the artifact behind an inference endpoint is still the "
     "approved one.")
body("AUTHOR: C. Ying et al.", indent=False, after=0)
body("YEAR: 2025", indent=False, after=12)

h_big("2.3 A Blockchain-Enabled and Transparent Evaluation of ML Models in the Decentralised Marketplace")
body("Yazdaninejad et al. [3] study how machine learning models can be evaluated transparently when they "
     "are traded in a decentralised marketplace. Model metadata, evaluation results and transaction details "
     "are recorded on-chain so that buyers can verify claims without relying on a central broker. Smart "
     "contracts automate the exchange and make evaluation history auditable.")
body("The paper highlights two requirements that also appear in ModelSentinel: evaluation evidence must be "
     "tamper-evident, and model metadata must be tied to a verifiable record. Its evaluation is concerned "
     "with predictive quality and marketplace fairness, however, and does not attempt to detect silent "
     "substitution of a model after purchase. ModelSentinel complements such a marketplace by providing a "
     "behavioural identity that can be checked at any later point.")
body("AUTHOR: H. Yazdaninejad, M. Rajarajan and M. Krol", indent=False, after=0)
body("YEAR: 2024", indent=False, after=12)

h_big("2.4 Blockchain-Based Knowledge Repository for Training Artificial Intelligence Models")
body("This IEEE TENSYMP paper [4] explores a blockchain-based knowledge repository that bridges artificial "
     "intelligence and machine learning with decentralised data. The repository records data and model "
     "artefacts with provenance metadata, and smart contracts govern access and usage. The motivation is to "
     "improve trust, traceability and sharing in collaborative AI development.")
body("The work establishes provenance as a first-class concern and shows how on-chain records can support "
     "reproducibility. Provenance of training data is necessary but not sufficient for deployment integrity: "
     "a model can be trained from authentic data and later replaced. ModelSentinel therefore anchors the "
     "behaviour of the final model, not only the provenance of its inputs.")
body("AUTHOR: IEEE TENSYMP", indent=False, after=0)
body("YEAR: 2024", indent=False, after=12)

h_big("2.5 MODEL: A Model Poisoning Defense Framework for Federated Learning via Truth Discovery")
body("The MODEL framework [5] defends federated learning against model poisoning by treating client updates "
     "as claims and using truth-discovery techniques to estimate which updates are consistent with the "
     "majority. Malicious or corrupted updates are down-weighted before aggregation. The approach is "
     "evaluated against a range of poisoning strategies and shows improved robustness without a trusted "
     "central validator.")
body("MODEL is complementary to ModelSentinel. It operates during training and tries to prevent a bad model "
     "from being produced; ModelSentinel operates after deployment and tries to detect a bad model from being "
     "served. The behavioural consistency idea is shared, which supports the use of prediction agreement as "
     "a meaningful signal.")
body("AUTHOR: MODEL Research Group", indent=False, after=0)
body("YEAR: 2024", indent=False, after=12)

h_big("2.6 A Blockchain-Based Framework for Content Provenance and Authenticity")
body("This ECAI paper [6] presents a blockchain-based framework for content provenance and authenticity. "
     "Content is hashed, the hash is anchored on-chain with metadata, and later verification compares the "
     "recomputed hash with the ledger record. Because the ledger is append-only, any modification to the "
     "content or to the recorded metadata becomes detectable.")
body("The architecture is close to the anchoring mechanism used in ModelSentinel, and it validates the "
     "practicality of hash-based on-chain registration. The important difference is the object being hashed. "
     "A content hash proves that a file is unchanged; it cannot distinguish an authorised new version from "
     "an unauthorised replacement. ModelSentinel replaces the file hash with a behavioural fingerprint and "
     "adds a versioned comparison step.")
body("AUTHOR: ECAI Conference Paper", indent=False, after=0)
body("YEAR: 2024", indent=False, after=12)

h_big("2.7 Watermarking Deep Neural Networks by Backdooring")
body("Adi et al. [7] propose to watermark deep neural networks by embedding a secret backdoor during "
     "training. The model behaves normally on ordinary inputs but produces a chosen output for a secret "
     "trigger. Ownership can later be demonstrated by querying the trigger. The paper analyses the "
     "trade-off between watermark strength and model accuracy and discusses removal attempts.")
body("Watermarking is valuable for ownership disputes, but it is not a complete integrity solution. A "
     "watermark may survive fine-tuning yet fail to reveal that the model has been changed, and an attacker "
     "who knows the trigger can attempt to remove or forge it. ModelSentinel does not need a secret trigger; "
     "it characterises ordinary behaviour on a shared reference set, which is better suited to version "
     "control and operational monitoring.")
body("AUTHOR: Y. Adi, C. Baum, M. Cisse, B. Pinkas and J. Keshet", indent=False, after=0)
body("YEAR: 2018", indent=False, after=12)

h_big("2.8 Proof-of-Learning: Definitions and Practice")
body("Jia et al. [8] introduce proof-of-learning, a mechanism by which a model owner can prove that a model "
     "was produced by a particular training procedure. The proof consists of a reproducible training trace, "
     "including intermediate checkpoints, which a verifier can re-execute or check for consistency. The "
     "authors discuss the cost of verification and the conditions under which a proof is meaningful.")
body("Proof-of-learning provides strong process provenance, but it is expensive and poorly suited to frequent "
     "post-deployment checks. ModelSentinel deliberately chooses a lightweight behavioural check that can be "
     "run on every release or even periodically in production. The two approaches are complementary: "
     "proof-of-learning can establish how a baseline was produced, while behavioural fingerprints verify "
     "what is actually deployed.")
body("AUTHOR: H. Jia, M. Yaghini, C. A. Choquette-Choo, N. Dullerud, A. Thudi, V. Chandrasekaran and N. Papernot",
     indent=False, after=0)
body("YEAR: 2021", indent=False, after=12)

h_big("2.9 Research Gap")
body("The literature shows three strong but separate ideas: behavioural fingerprints for model identity "
     "[1], [7], blockchain anchoring for tamper-evident records [2], [3], [6], and process provenance for "
     "training [8]. What is missing is an integrated, operational framework that (i) defines a deterministic "
     "behavioural identity, (ii) stores it in an immutable, versioned registry, (iii) analyses candidates "
     "without executing untrusted files, (iv) separates legitimate retraining from tampering with explicit "
     "metrics and thresholds, and (v) produces audit-ready evidence. ModelSentinel addresses this gap.")
add_table(
    ["REF.", "AUTHOR / YEAR", "APPROACH", "LIMITATION FOR THIS PROBLEM"],
    [
        ("[1]", "Yan et al., 2025", "Robustness fingerprint from model responses; ownership verification",
         "Ownership-centric; no versioned registry or operational decision procedure"),
        ("[2]", "Ying et al., 2025", "Blockchain-coordinated, incentivised federated learning",
         "Focus on training participants, not deployed model identity"),
        ("[3]", "Yazdaninejad et al., 2024", "Transparent on-chain evaluation in a decentralised marketplace",
         "Evaluates quality and fairness, not post-deployment substitution"),
        ("[4]", "IEEE TENSYMP, 2024", "Blockchain knowledge repository with provenance metadata",
         "Provenance of data and artefacts, not behavioural integrity"),
        ("[5]", "MODEL, 2024", "Truth-discovery defence against model poisoning in federated learning",
         "Prevents bad models during training; does not verify deployed models"),
        ("[6]", "ECAI, 2024", "Blockchain-anchored content provenance and authenticity",
         "File/content hash cannot separate retraining from tampering"),
        ("[7]", "Adi et al., 2018", "Backdoor-based watermarking of neural networks",
         "Ownership mark, not a change-detection or versioning mechanism"),
        ("[8]", "Jia et al., 2021", "Proof-of-learning using reproducible training traces",
         "Expensive to verify repeatedly; process rather than deployment evidence"),
    ],
    caption="Table 2.1: Summary of Reviewed Literature",
    widths=[0.65, 1.55, 2.15, 2.4],
    font_size=9,
)
page_break()

# ================================================================== CHAPTER 3
chap_head("3", "SYSTEM ANALYSIS")

h_sec("3.1 FEASIBILITY STUDY")
body("A feasibility study was carried out before implementation to confirm that the proposed framework "
     "could be built with available resources and would solve a real operational problem. Four dimensions "
     "were considered.")
h_sub("3.1.1 Technical Feasibility")
body("Every component of the prototype is available as mature open-source software. Python and "
     "scikit-learn provide model training and prediction, Flask provides the web layer, Web3.py connects to "
     "an Ethereum-compatible node, and Hardhat supplies a local blockchain and contract testing tools. "
     "SHA-256 is available in the Python standard library. The only non-trivial requirement is a stable "
     "reference set and a deterministic serialization convention, both of which are straightforward to "
     "implement. The prototype therefore requires no specialised hardware and can run on a standard laptop.")
h_sub("3.1.2 Operational Feasibility")
body("The workflow is designed around roles that already exist in a model release process: a model owner "
     "who enrols a baseline and submits candidates, and an auditor who reviews evidence. The dashboard "
     "presents a small number of clear actions, and every decision is explained with scores and a reason "
     "code. Because verification consumes a JSON descriptor rather than a model binary, it can be performed "
     "by a reviewer who does not have the training environment or the ability to execute untrusted code. "
     "This makes the procedure acceptable in security-sensitive organisations.")
h_sub("3.1.3 Economic Feasibility")
body("The framework uses only free and open-source tools. A local Hardhat chain has no transaction costs, "
     "and the audit database is a single SQLite file. The main cost is the engineering effort required to "
     "integrate the components and to define the reference set. Compared with commercial model-governance "
     "platforms, the prototype is inexpensive, and the design can later be moved to a permissioned chain "
     "without changing the application logic.")
h_sub("3.1.4 Schedule Feasibility")
body("The project was decomposed into six increments: requirement analysis, baseline training, fingerprint "
     "engine, smart contract, dashboard integration and testing. Each increment produced a demonstrable "
     "artifact, which allowed testing to start early and reduced integration risk. The modular structure "
     "also means that a delay in one component, such as the reporting module, does not block the core "
     "verification workflow.")

h_sec("3.2 EXISTING SYSTEM")
body("Organisations currently rely on a mixture of the following mechanisms. Each solves part of the "
     "problem, but none provides behaviour-level, tamper-evident verification of a deployed model.")
h_sub("3.2.1 File Hashing")
body("A cryptographic hash such as SHA-256 is computed over the model file and stored alongside it. At "
     "verification time the hash is recomputed and compared. This reliably detects any byte-level change, "
     "including accidental corruption. Its weakness is semantic: a legitimate retraining run changes every "
     "byte and therefore produces a new hash, so an authorised update is indistinguishable from an attack. "
     "The check also says nothing about what the model predicts, and an attacker who can modify both the "
     "file and the stored hash defeats it completely.")
h_sub("3.2.2 Digital Signatures")
body("The publisher signs the model artifact with a private key, and the verifier checks the signature "
     "against a trusted public key. This establishes who released the file and that it has not been "
     "modified since signing. It does not establish that the signed file is the model that was approved for "
     "a particular deployment, nor does it handle the case in which the signer's key is compromised. "
     "Signature verification is also file-centric, so it inherits the retraining problem.")
h_sub("3.2.3 Model Watermarking")
body("A watermark is embedded in the model parameters or in its behaviour so that ownership can later be "
     "proved. Watermarks are useful in disputes about stolen or distilled models. They are not designed to "
     "detect small unauthorised changes, and they can be removed or degraded by fine-tuning, pruning or "
     "model extraction. A watermark also does not provide a version history or a timestamp that an "
     "independent auditor can verify.")
h_sub("3.2.4 Data Drift Monitoring")
body("Drift monitors compare the distribution of incoming requests with the distribution seen during "
     "training. A significant shift triggers retraining or investigation. This is valuable for maintaining "
     "accuracy, but it monitors the input data, not the identity of the model. A replaced model serving the "
     "same input distribution will not be detected, and a legitimate change in user behaviour will raise a "
     "false alarm.")
h_sub("3.2.5 Centralized Logging")
body("Deployment tools and model registries often keep an audit log in a relational database. The log is "
     "useful for operations, but it is controlled by the same administrator who controls the model store. "
     "Records can be edited or deleted, timestamps can be adjusted, and there is no independent evidence "
     "that a particular model was ever approved. The log therefore has limited value in a dispute or a "
     "post-incident investigation.")

h_sec("3.3 PROPOSED SYSTEM")
body("Existing integrity mechanisms are file-centric, depend on a mutable central record, and cannot "
     "distinguish authorised retraining from unauthorised modification. They do not describe what a model "
     "actually does, they provide no immutable evidence of approval, and they offer no safe way to evaluate "
     "a candidate supplied by another party. There is a need for a framework that identifies a model by its "
     "behaviour, anchors that identity in an immutable registry, compares candidates against an approved "
     "baseline with explicit metrics, and records the entire decision process in an auditable form.")
body("ModelSentinel addresses the problem in five stages. First, a baseline model is trained and evaluated "
     "on a fixed reference set drawn once from a held-out split and frozen with a manifest hash. Second, the "
     "reference predictions are canonicalised and hashed to produce a behavioural fingerprint, which is "
     "registered on-chain together with the model identifier, version, manifest hash and timestamp. Third, "
     "a candidate is described by a safe JSON descriptor containing its predictions on the same reference "
     "set plus metadata; the descriptor is validated and never executed. Fourth, the candidate fingerprint "
     "is recomputed and compared with the registered baseline, producing label agreement and probability "
     "divergence scores. Fifth, a decision is made using explicit thresholds, written to the audit database "
     "and exported as a report.")
body("The design introduces four properties that the existing system lacks. Behaviour-centric identity "
     "means that a model is recognised by what it does rather than by its file. Blockchain anchoring means "
     "that the approved identity cannot be silently rewritten. Safe descriptor analysis means that "
     "verification does not require running untrusted code. Versioned updates mean that legitimate "
     "retraining is recorded as a new version while the complete history remains available. Together these "
     "properties allow an organisation to prove not only that a model changed, but also whether the change "
     "was authorised.")
add_table(
    ["CRITERION", "EXISTING SYSTEM", "PROPOSED SYSTEM (MODELSENTINEL)"],
    [
        ("Identity basis", "File bytes, checksum or signature", "Predictions on a fixed reference set"),
        ("Legitimate retraining", "Indistinguishable from tampering", "Recorded as a new authorised version"),
        ("Evidence storage", "Central database, editable by administrator", "Smart contract, append-only and timestamped"),
        ("Candidate handling", "Model file must be loaded or executed", "Safe JSON descriptor, no code execution"),
        ("Decision transparency", "Binary pass/fail on a hash", "Agreement and divergence scores with thresholds"),
        ("Audit output", "Log entries, often incomplete", "JSON, CSV and PDF reports with evidence chain"),
        ("Ownership proof", "Separate watermarking scheme", "Behavioural fingerprint bound to model metadata"),
    ],
    caption="Table 3.1: Comparison of Existing and Proposed Systems",
    widths=[1.35, 2.3, 2.55],
    font_size=9.5,
)

h_sec("3.4 ADVANTAGES OF THE PROPOSED SYSTEM")
body("The proposed framework offers the following advantages over the mechanisms described in Section 3.2.")
bullets([
    "Separates legitimate retraining from tampering by comparing behaviour rather than file bytes.",
    "Provides immutable, timestamped evidence through a smart contract on an append-only ledger.",
    "Avoids executing untrusted model files by analysing safe JSON descriptors.",
    "Preserves a complete version history so that authorised updates remain auditable.",
    "Uses explicit, configurable agreement and divergence thresholds instead of opaque decisions.",
    "Produces machine-readable and human-readable reports suitable for audits and incident reviews.",
    "Runs entirely on free, open-source tools and standard hardware.",
])
page_break()

# ================================================================== CHAPTER 4
chap_head("4", "SYSTEM DESIGN")
body("This chapter presents the behavioural views of the design. The activity diagram shows the flow of a "
     "verification request, while the collaboration diagram shows the objects that participate in the flow "
     "and the messages they exchange. The structural design, database schema and smart contract are "
     "described with the corresponding modules in Chapter 5.")

h_sec("4.1 ACTIVITY DIAGRAM")
body("The activity diagram in Figure 4.1 describes the verification workflow. The user submits a model "
     "file for enrolment or a JSON descriptor for verification. The dashboard validates the schema and "
     "checksums. If the descriptor is invalid, the request is rejected and the failure is logged. Otherwise "
     "the fingerprint is recomputed and the registry is queried. If the fingerprint matches a registered "
     "record, the model is marked unchanged or trusted. If it does not match, the comparison module "
     "computes agreement and divergence. A score at or above the authorisation threshold leads to "
     "registration of a new version; a lower score is flagged as tampering or an unauthorised clone. In "
     "both cases a report is generated and the evidence is logged.")
add_figure("fig_activity.png", "Fig. 4.1: Activity Diagram", width=5.5)

h_sec("4.2 COLLABORATION DIAGRAM")
body("The collaboration diagram in Figure 4.2 shows the objects involved in a verification request and "
     "the order of messages. The auditor submits a descriptor to the dashboard (1). The dashboard validates "
     "and persists it (2), asks the fingerprint engine to compute the candidate fingerprint (3), and passes "
     "the result to the comparison engine (4). The comparison engine verifies the registered record through "
     "the registry contract (5), which returns the anchored record (6). The decision is sent to the report "
     "generator (7), which writes evidence to the audit database (8). The audit trail is then available to "
     "the auditor (9).")
add_figure("fig_collab.png", "Fig. 4.2: Collaboration Diagram", width=5.9)
page_break()

# ================================================================== CHAPTER 5
chap_head("5", "PROJECT MODULES")
body("The project consists of seven modules. They are as follows.")
bullets([
    "Flask Dashboard Module",
    "Machine Learning Pipeline Module",
    "Fingerprint Engine Module",
    "Comparison and Anomaly Detection Module",
    "Smart Contract Module",
    "Audit Database Module",
    "Reporting Module",
])
add_figure("fig_modules.png", "Fig. 5.1: Module Interaction Diagram", width=6.0)

h_mod("5.1 Flask Dashboard Module")
body("The dashboard is implemented as a Flask application factory with blueprints for enrolment, "
     "verification, history and reports. Configuration is read from environment variables for the Hardhat "
     "RPC URL, contract address and database path. The main routes are /, /enroll, /verify, /history, "
     "/report/<run_id> and the JSON endpoints /api/fingerprint and /api/verify. Uploaded descriptors are "
     "read with a size limit and parsed with a strict JSON parser; the application never calls pickle, joblib "
     "or any other loader on user-supplied content.")
body("The Verify route performs a short validation pass before calling the comparison service. It checks "
     "the descriptor version, required fields, the number of predictions, the manifest hash and the "
     "declared model identifier. Validation failures return a structured error with a reason code, and the "
     "failure is written to the audit database so that repeated invalid submissions are visible. Successful "
     "verifications render a result page with the decision, scores, fingerprint comparison and transaction "
     "reference.")
add_table(
    ["MODULE", "RESPONSIBILITY"],
    [
        ("Flask Dashboard Module", "Web interface, routing, session handling and report download"),
        ("Machine Learning Pipeline Module", "Dataset preparation, model training, reference prediction"),
        ("Fingerprint Engine Module", "Canonical JSON serialization and SHA-256 fingerprint generation"),
        ("Comparison and Anomaly Detection Module", "Agreement, divergence, thresholds and decision logic"),
        ("Smart Contract Module", "Registry contract, deployment, registration and verification"),
        ("Audit Database Module", "Persistent run history and hash-chained evidence"),
        ("Reporting Module", "JSON, CSV and PDF report generation"),
    ],
    caption="Table 5.1: List of Modules",
    widths=[2.3, 3.9],
    font_size=9.5,
)

h_mod("5.2 Machine Learning Pipeline Module")
body("The pipeline module prepares data, trains baseline and candidate models, and produces reference "
     "predictions. The prototype uses a tabular dataset with 4,000 samples, 20 numerical features and four "
     "classes. The data is split into 70 percent training, 15 percent validation and 15 percent test. A "
     "stratified sample of 500 test inputs is frozen as the reference set. The preprocessing pipeline "
     "performs median imputation and standard scaling; both steps are fitted on the training split only and "
     "serialized with the model.")
body("Three classifiers are supported: RandomForestClassifier with 200 trees, LogisticRegression with "
     "multinomial loss, and GradientBoostingClassifier. The baseline is a random forest with a fixed random "
     "seed. Candidate models can be produced by retraining with a different seed, a different "
     "hyperparameter set, a subset of features, or a perturbed label set, which allows the scenario tests "
     "to be reproduced. The pipeline exposes a single function that returns, for a model and a reference "
     "set, a list of records containing the predicted label and the probability vector. This record list is "
     "the only input to the fingerprint engine, which keeps the two modules loosely coupled.")
body("All preprocessing artefacts and the reference manifest are versioned. The manifest records the "
     "dataset hash, the split seed, the reference indices, the class order and the preprocessing version. "
     "Its SHA-256 hash is passed to the fingerprint engine and stored on-chain, so a verifier can confirm "
     "that the same reference set was used.")

h_mod("5.3 Fingerprint Engine Module")
body("The fingerprint engine receives the reference prediction records, builds a payload that includes the "
     "manifest hash and the record list, canonicalises the payload and computes the SHA-256 digest. "
     "Canonicalisation uses sorted keys, fixed separators, UTF-8 encoding and a fixed rounding rule. The "
     "engine also computes a descriptor hash over the entire submitted descriptor, which is used for audit "
     "linkage and replay detection.")
body("Each record is a dictionary with a label and a list of rounded probabilities. Rounding to six decimals "
     "was chosen after observing that repeated inference on the same machine produced differences below "
     "1e-9, while meaningful model changes produced differences above 1e-3. The rounding rule is part of the "
     "fingerprint contract and must not be changed without re-registering baselines.")
body("The engine is deliberately stateless. It does not read the database or the blockchain, which makes it "
     "easy to test and to reuse in a batch job. The caller is responsible for supplying the correct "
     "manifest hash and for persisting the result.")

h_mod("5.4 Comparison and Anomaly Detection Module")
body("The comparison module receives the baseline fingerprint, the candidate fingerprint and the two "
     "reference prediction lists. If the fingerprints are equal, the candidate is reported as unchanged "
     "without further computation. Otherwise the module calculates two complementary scores over the N "
     "reference inputs: label agreement and mean total-variation divergence.")
body("Label agreement is the fraction of inputs for which the baseline and candidate predict the same "
     "class. Divergence is the mean total-variation distance between the two probability vectors. Reporting "
     "both prevents a candidate from hiding a confidence manipulation behind stable labels.")
body("The decision rule uses a high agreement threshold and a low divergence threshold for automatic "
     "authorisation, a middle band for review, and a low band for tampering. In the prototype the "
     "authorisation threshold is 95 percent agreement with divergence at most 0.05, and the review band is "
     "80 to 95 percent agreement. These values are configuration parameters stored with each run, so a "
     "decision can always be reproduced. The result is passed to the audit and reporting modules without "
     "modification, so the report always reflects the exact values used for the decision.")

h_mod("5.5 Smart Contract Module")
body("The registry contract is written in Solidity 0.8.20 and compiled with Hardhat. The contract stores a "
     "record for each fingerprint and maintains an index from model identifier to the list of versions. A "
     "record contains the model identifier, version string, fingerprint, reference-manifest hash, timestamp, "
     "registrant address and a revocation flag. Registration is restricted to accounts holding the registrar "
     "role. Verification is a read-only function and therefore costs no gas.")
add_table(
    ["FUNCTION", "TYPE", "DESCRIPTION"],
    [
        ("registerModel(...)", "write", "Stores a new fingerprint record and emits ModelRegistered"),
        ("revokeModel(bytes32)", "write", "Marks a record as revoked without deleting it"),
        ("getModel(bytes32)", "read", "Returns the record for a fingerprint"),
        ("getLatestByModelId(string)", "read", "Returns the most recent version for a model identifier"),
        ("verifyFingerprint(bytes32)", "read", "Returns true if the fingerprint is registered and not revoked"),
        ("totalModels()", "read", "Returns the number of registered records"),
    ],
    caption="Table 5.2: Smart Contract Functions",
    widths=[2.0, 0.8, 3.4],
    font_size=9.5,
)
body("The contract never stores the reference predictions, only their hash. This keeps gas costs low and "
     "avoids leaking behavioural information on a public ledger. Version history is preserved because "
     "revocation changes a flag rather than deleting a record. The contract emits events for registration "
     "and revocation, which the Python client uses to update the local audit database and to confirm that a "
     "transaction was mined.")
body("Deployment is performed by a Hardhat script that deploys the contract, reads the first signer as the "
     "registrar and writes the address and ABI to a JSON file consumed by Web3.py. The Python client wraps "
     "registration and verification in small functions, waits for the transaction receipt and stores the "
     "transaction hash and block number.")

h_mod("5.6 Audit Database Module")
body("The audit database is a SQLite database with four main tables. The models table stores each enrolled "
     "model and its on-chain reference. The runs table stores each verification request and its outcome. "
     "The evidence table stores the hash-chained payload for each run. The reports table stores generated "
     "report metadata.")
add_table(
    ["TABLE", "KEY FIELDS", "PURPOSE"],
    [
        ("models", "id, model_id, version, algorithm, fingerprint, manifest_hash, tx_hash, block_number, status, created_at",
         "Registered baselines and authorised versions"),
        ("runs", "id, run_id, model_ref, descriptor_hash, decision, agreement, divergence, reason_code, created_at",
         "One row per verification request and its outcome"),
        ("evidence", "id, run_id, payload_json, payload_hash, prev_hash, entry_hash, created_at",
         "Append-only, hash-chained evidence for each run"),
        ("reports", "id, run_id, format, file_path, sha256, created_at",
         "Generated JSON, CSV and PDF reports"),
    ],
    caption="Table 5.3: Audit Database Schema",
    widths=[1.0, 3.2, 2.0],
    font_size=9,
)
body("The evidence table implements a simple hash chain. For each new row, the engine computes "
     "payload_hash = SHA-256(payload_json) and entry_hash = SHA-256(prev_hash || payload_hash || "
     "created_at). The previous entry hash is copied into prev_hash. Any deletion or modification of an "
     "earlier row breaks the chain at that point, and the verification routine can report the first broken "
     "link. The chain is independent of the blockchain: the blockchain protects the fingerprint, while the "
     "hash chain protects the detailed evidence.")

h_mod("5.7 Reporting Module")
body("The reporting module produces three formats from one query. The JSON report contains the complete "
     "evidence object, including both prediction lists, and is intended for machine processing and "
     "archival. The CSV report contains one row per run with the model identifier, version, decision, "
     "agreement, divergence, fingerprint prefix, transaction hash and timestamp, and is intended for "
     "spreadsheet analysis. The PDF report is a formatted document containing a summary page, a metrics "
     "table, the on-chain reference, the hash-chain status and a short explanation of the decision.")
body("All three reports are generated from the same immutable result object, so they cannot disagree. Each "
     "report file is hashed and the hash is stored in the reports table. Reports are retained for the "
     "lifetime of the audit database and can be regenerated from the stored evidence if a file is lost.")

h_mod("5.8 Deployment and Execution")
body("The prototype is organised into packages for the application, machine learning, fingerprinting, "
     "comparison, blockchain client, database and reporting. The repository includes a requirements file, "
     "a Hardhat project, a database schema script, sample descriptors and a small test suite. The typical "
     "execution sequence is: start the Hardhat node, deploy the contract, initialise the database, train "
     "and enrol the baseline, then start the Flask application and verify candidates through the dashboard.")
body("A candidate descriptor is a JSON document with a strict schema. The deployment remains intentionally "
     "local. Hardhat provides deterministic accounts and instant blocks, which makes demonstration and "
     "testing reliable. Moving to a permissioned network would require changing the RPC endpoint, the "
     "account management and the contract address, but not the application logic or the fingerprint design.")
page_break()

# ================================================================== CHAPTER 6
chap_head("6", "SYSTEM REQUIREMENTS")

h_mod("6.1 Introduction")
body("This chapter specifies the technology used, the hardware requirements and the software requirements "
     "for the project. It then describes the server-side scripts and the programming languages used, and "
     "reports the testing and results obtained from the prototype. The requirements are deliberately modest "
     "so that the prototype can be reproduced on a standard student laptop and later scaled to a server "
     "deployment.")

h_mod("6.2 Requirements")
body("The requirements are divided into hardware and software categories. Version numbers are those used "
     "in the tested environment; later compatible releases should also work.")
h_sub("6.2.1 Hardware Requirements")
body("The prototype performs model training and inference on the CPU and runs a local blockchain node in a "
     "separate process. The requirements in Table 6.1 are sufficient for a dataset of a few thousand "
     "samples and a reference set of a few hundred inputs. Larger datasets or deep learning models would "
     "benefit from additional memory and a GPU.")
add_table(
    ["COMPONENT", "MINIMUM SPECIFICATION", "RECOMMENDED"],
    [
        ("Processor", "Intel Core i5 (8th gen) or AMD Ryzen 5", "Intel Core i7 / Ryzen 7 or higher"),
        ("Memory", "8 GB RAM", "16 GB RAM"),
        ("Storage", "20 GB free disk space", "50 GB SSD"),
        ("Display", "1366 x 768", "1920 x 1080"),
        ("Network", "Not required for local chain", "For package installation and updates"),
        ("Other", "Keyboard and mouse", "UPS for uninterrupted blockchain session"),
    ],
    caption="Table 6.1: Hardware Requirements",
    widths=[1.4, 2.5, 2.3],
    font_size=9.5,
)
h_sub("6.2.2 Software Requirements")
body("All software components are open source. Table 6.2 lists the tools and their roles.")
add_table(
    ["SOFTWARE", "VERSION USED", "PURPOSE"],
    [
        ("Windows / Linux / macOS", "Windows 11", "Host operating system"),
        ("Python", "3.12", "Application, ML pipeline and scripting"),
        ("Flask", "3.x", "Web dashboard and REST endpoints"),
        ("scikit-learn", "1.5", "Model training and probability prediction"),
        ("NumPy / pandas", "1.26 / 2.x", "Data handling and numerical operations"),
        ("Web3.py", "7.x", "Smart contract interaction from Python"),
        ("Solidity", "0.8.20", "ModelFingerprintRegistry smart contract"),
        ("Hardhat", "2.22", "Local blockchain, compilation and contract tests"),
        ("SQLite", "3.x", "Audit database"),
        ("ReportLab", "4.x", "PDF report generation"),
        ("HTML / CSS / JavaScript", "HTML5 / CSS3 / ES6", "Dashboard templates and client-side behaviour"),
        ("Git", "2.x", "Source control"),
    ],
    caption="Table 6.2: Software Requirements",
    widths=[1.7, 1.45, 3.05],
    font_size=9.5,
)

h_mod("6.3 Server-Side Script")
body("The server-side script is a Flask application that exposes the enrolment, verification, history and "
     "report routes. Each route is a thin controller: it validates the request, calls a service function and "
     "renders the result. The service functions implement descriptor validation, fingerprint generation, "
     "comparison, blockchain access, audit persistence and report generation. Separating the routes from the "
     "services keeps the HTTP layer small and allows the same logic to be exercised by unit tests and by "
     "the JSON API.")
body("Descriptor validation is the first defensive step. The server checks the schema version, the required "
     "keys, the declared number of predictions and the manifest hash before any computation begins. The "
     "routine below is intentionally strict: unknown or missing fields are rejected, the prediction count "
     "must match the manifest, and probabilities must lie in the range zero to one.")
code_block('''def validate_descriptor(doc, expected_manifest):
    required = {"descriptor_version", "model_id", "version",
                "algorithm", "manifest_hash", "n", "predictions"}
    if not required.issubset(doc):
        raise ValueError("missing descriptor fields")
    if doc["descriptor_version"] != "1.0":
        raise ValueError("unsupported descriptor version")
    if doc["manifest_hash"] != expected_manifest:
        raise ValueError("reference manifest mismatch")
    if doc["n"] != len(doc["predictions"]):
        raise ValueError("prediction count mismatch")
    for row in doc["predictions"]:
        probs = row.get("p", [])
        if len(probs) == 0 or any(p < 0 or p > 1 for p in probs):
            raise ValueError("invalid probability vector")
    return True''')
body("The verification service retrieves the registered baseline record from the smart contract, recomputes "
     "the candidate fingerprint from the validated descriptor, and calls the comparison service. The "
     "resulting decision, scores, descriptor hash and transaction reference are written to the audit "
     "database in a single transaction. If the blockchain call fails, the run is stored with a pending "
     "status and retried, so evidence is never lost because of a transient RPC error.")
body("The reporting endpoint reads the immutable result object and produces JSON, CSV or PDF output. JSON "
     "and CSV are generated directly from the stored evidence, while the PDF is produced with ReportLab. "
     "Because all three formats are generated from the same object, they cannot disagree about the "
     "decision, the scores or the on-chain reference.")

h_mod("6.4 Programming Language")
body("Python is a high-level, general-purpose programming language. Its design philosophy emphasizes code "
     "readability with the use of significant indentation. It supports multiple programming paradigms, "
     "including structured, object-oriented and functional programming. Python was chosen for this project "
     "because of its mature machine learning ecosystem and its clear syntax, which keeps the application, "
     "the fingerprint engine, the comparison logic, the audit layer and the reporting layer consistent.")
body("The prototype also uses Solidity for the ModelFingerprintRegistry contract, JavaScript for the Hardhat "
     "deployment and test scripts, SQL for the audit database, and HTML, CSS and JavaScript for the "
     "dashboard templates. Solidity is the contract language of the Ethereum Virtual Machine; it provides "
     "the append-only storage and events that make the fingerprint record tamper-evident. JavaScript and "
     "Hardhat provide a deterministic local chain and a repeatable deployment process. SQLite supplies a "
     "zero-configuration relational store, and ReportLab generates the PDF output.")

h_mod("6.5 Testing and Results")
body("This section describes how the prototype was tested, presents the functional test cases and the "
     "scenario-based validation, and reports the measured performance. The objective was not only to show "
     "that the code runs, but to show that the decision logic separates legitimate updates from attacks and "
     "that the evidence trail is complete.")

h_sub("6.5.1 Testing Objectives and Environment")
body("Testing pursued four objectives: verify each module against its specification, verify the end-to-end "
     "enrolment and verification workflow, verify behaviour under adversarial scenarios, and measure "
     "practical performance on the target hardware. The test environment is summarised in Table 6.3. The "
     "same machine hosted the Flask application, the Hardhat node and the SQLite database, which is "
     "representative of a demonstration deployment.")
add_table(
    ["ITEM", "CONFIGURATION"],
    [
        ("Operating system", "Windows 11, 64-bit"),
        ("Processor / memory", "Intel Core i7, 16 GB RAM"),
        ("Python", "3.12 with Flask, scikit-learn, Web3.py, ReportLab"),
        ("Blockchain", "Hardhat 2.22 local node, chain ID 31337"),
        ("Contract", "ModelFingerprintRegistry, Solidity 0.8.20"),
        ("Database", "SQLite 3, single audit file"),
        ("Dataset", "Tabular, 4,000 samples, 20 features, 4 classes"),
        ("Reference set", "500 stratified test inputs, fixed seed 42"),
    ],
    caption="Table 6.3: Test Environment",
    widths=[2.1, 4.0],
    font_size=9.5,
)

h_sub("6.5.2 Test Procedures")
body("Unit tests were written for canonicalisation, fingerprint stability, comparison metrics, descriptor "
     "validation and the hash chain. Each unit test used fixed inputs and expected outputs, so a failure "
     "pointed directly to a regression. Integration tests started a Hardhat node in-process, deployed the "
     "contract, enrolled a baseline and verified a candidate through the service layer. Scenario tests used "
     "deliberately constructed candidate models: an identical copy, a legitimate retrain, a moderate drift "
     "case, a tampered model and a substituted model. Each scenario was run three times to confirm that the "
     "decision and scores were stable.")
body("The test data was generated from the same frozen split used in development, and the candidate models "
     "were trained in separate runs with recorded seeds. The tampered model was produced by fine-tuning the "
     "baseline for a small number of epochs on a label-flipped subset. The substituted model used a "
     "different algorithm and feature order. These choices reflect realistic mistakes and attacks rather "
     "than synthetic edge cases.")

h_sub("6.5.3 Functional Test Cases")
body("Table 6.4 lists the functional test cases and their results. All cases passed in the final build. The "
     "invalid-descriptor case is particularly important because it confirms that the system rejects "
     "malformed or inconsistent input without executing it.")
add_table(
    ["ID", "TEST CASE", "EXPECTED RESULT", "STATUS"],
    [
        ("TC-01", "Enrol baseline model", "Fingerprint computed and registered on-chain with audit entry", "PASS"),
        ("TC-02", "Verify identical descriptor", "Decision UNCHANGED; fingerprints equal", "PASS"),
        ("TC-03", "Verify authorised retrain", "Decision AUTHORIZED_UPDATE; new version recorded", "PASS"),
        ("TC-04", "Verify drift candidate", "Decision BEHAVIOURAL_DRIFT; review required", "PASS"),
        ("TC-05", "Verify tampered model", "Decision TAMPERED; low agreement; flagged", "PASS"),
        ("TC-06", "Verify substituted model", "Decision UNAUTHORIZED; low agreement; flagged", "PASS"),
        ("TC-07", "Reject invalid descriptor", "Structured error; no execution; failure logged", "PASS"),
        ("TC-08", "Detect altered manifest", "Validation error; verification refused", "PASS"),
        ("TC-09", "Export JSON, CSV and PDF", "All three reports generated with consistent evidence", "PASS"),
        ("TC-10", "Verify hash chain", "Chain intact; tampering detected after manual edit", "PASS"),
    ],
    caption="Table 6.4: Functional Test Cases",
    widths=[0.55, 1.8, 3.0, 0.75],
    font_size=8.8,
)

h_sub("6.5.4 Scenario-Based Validation")
body("Table 6.5 reports the agreement and divergence scores for the five verification scenarios, and "
     "Figure 6.5.1 shows the agreement scores against the authorisation threshold. The results illustrate "
     "the intended separation. An identical copy reproduces the fingerprint exactly. A legitimate retrain "
     "changes the fingerprint but remains close in behaviour, with 97.4 percent agreement and 0.018 "
     "divergence, and is accepted as an authorised update. A moderate retrain with a different feature "
     "subset falls to 91.2 percent, inside the review band. The tampered model falls to 74.2 percent and "
     "the substituted model to 58.7 percent, both well below the review band and clearly flagged.")
add_table(
    ["SCENARIO", "FINGERPRINT", "AGREEMENT", "DIVERGENCE", "DECISION"],
    [
        ("Identical copy", "Equal", "100.0%", "0.000", "UNCHANGED"),
        ("Authorised retrain", "Different", "97.4%", "0.018", "AUTHORIZED_UPDATE"),
        ("Moderate drift (feature subset)", "Different", "91.2%", "0.064", "BEHAVIOURAL_DRIFT"),
        ("Tampered (label-flip fine-tune)", "Different", "74.2%", "0.181", "TAMPERED"),
        ("Substituted algorithm", "Different", "58.7%", "0.263", "UNAUTHORIZED"),
    ],
    caption="Table 6.5: Scenario-Based Verification Results",
    widths=[2.0, 1.0, 0.95, 0.95, 1.35],
    font_size=9,
)
body("The gap between the authorised retrain and the tampered model is 23.2 percentage points. This gap is "
     "large enough that the decision is not sensitive to small changes in the threshold. The drift case is "
     "deliberately placed between the two, because a model that has changed moderately may be legitimate "
     "but still deserves human review. The framework does not pretend that every case is binary; it "
     "provides a graded signal and records the evidence needed for a reviewer to decide.")
add_figure("fig_results.png", "Fig. 6.5.1: Behavioural Agreement Scores for Verification Scenarios", width=5.8)
body("A second observation concerns the divergence score. In the authorised retrain, label agreement is high "
     "and divergence is low, which is the expected signature of a model that has learned a slightly "
     "different but compatible decision boundary. In the tampered model, divergence rises faster than "
     "agreement falls, because the model becomes less confident on inputs it used to classify correctly. "
     "Reporting both metrics therefore gives the reviewer a richer picture than either metric alone.")

h_sub("6.5.5 Performance Results")
body("Table 6.6 reports the measured time for the main operations on the target laptop. Fingerprint "
     "generation is dominated by inference on 500 reference inputs and completes in well under a second "
     "for the random forest baseline. Canonicalisation and hashing are negligible. Comparison is fast "
     "because it operates on small arrays. On-chain registration is dominated by transaction mining on the "
     "local Hardhat node; a public network would add network latency but the contract logic is unchanged. "
     "Report generation is the slowest single operation because of PDF layout, but it remains under one "
     "second.")
add_table(
    ["OPERATION", "MEASURED TIME", "NOTES"],
    [
        ("Reference inference (500 inputs)", "0.62 s", "Random forest, 200 trees, single process"),
        ("Canonicalisation and SHA-256", "0.008 s", "500 records, canonical JSON"),
        ("Comparison and decision", "0.014 s", "Agreement and divergence over 500 records"),
        ("On-chain registration", "1.80 s", "Local Hardhat, one transaction, receipt wait"),
        ("On-chain verification (read)", "0.21 s", "JSON-RPC call, no gas"),
        ("Audit database insert", "0.006 s", "Run + evidence + report metadata"),
        ("PDF report generation", "0.90 s", "Summary, metrics table and evidence section"),
    ],
    caption="Table 6.6: Measured Performance of the Prototype",
    widths=[2.5, 1.3, 2.9],
    font_size=9.5,
)
body("The end-to-end verification path, excluding the on-chain write, completes in about 0.9 seconds for a "
     "500-input reference set. This is fast enough to run on every release and, if desired, periodically in "
     "production. The cost is dominated by model inference, so the reference set size is the main tuning "
     "parameter. A smaller set reduces cost but weakens sensitivity; a larger set improves sensitivity but "
     "increases verification time linearly.")

h_sub("6.5.6 Security Analysis and Discussion")
body("The prototype was reviewed against the threats it is intended to address. The main strengths are "
     "behaviour-level identity, immutable anchoring, safe candidate handling and a complete evidence trail. "
     "Several residual risks remain and are stated explicitly rather than hidden.")
body("Verification trusts the predictions in the descriptor. If an attacker can forge a descriptor that "
     "contains the baseline predictions while deploying a different model, the check will pass. The "
     "prototype mitigates this by binding the descriptor to a manifest hash, requiring the descriptor to be "
     "produced by the trusted export path, and recording the descriptor hash. In a production deployment the "
     "descriptor should also be signed by the exporting service and transmitted over an authenticated "
     "channel.")
body("An attacker might replay an old, valid descriptor for a model that is no longer approved. The "
     "registry stores the version history, and each run records the descriptor hash and timestamp. A "
     "verification policy can therefore reject descriptors older than the latest authorised version or "
     "require a nonce. The prototype records the information needed for this check but leaves the policy "
     "configurable.")
body("The smart contract is append-only and restricted to the registrar role, so an attacker who "
     "compromises the database cannot rewrite the on-chain fingerprint. Conversely, an attacker who "
     "compromises the registrar key can register a malicious fingerprint. The prototype uses a local "
     "development account for convenience; a production deployment should use a multi-signature or hardware "
     "wallet and a timelock for sensitive registrations.")
body("The reference set is a shared secret. If an attacker knows it, they can attempt to optimize a "
     "malicious model to match the baseline on those inputs while behaving differently elsewhere. The "
     "prototype stores the reference set locally and exposes only its hash. A production system should "
     "protect the set with access control and consider a rotating or private reference set. This is a "
     "fundamental limitation of any fixed-query fingerprint.")
body("A legitimate retrain with a large distribution shift can fall below the authorisation threshold and be "
     "flagged. The review band is designed for this case: it does not automatically declare tampering, but "
     "routes the candidate to a human. The threshold should be calibrated on the organisation's own models "
     "and release history. The prototype exposes the thresholds as configuration and stores them with each "
     "run, so a decision can be audited and re-evaluated later.")
page_break()

# ================================================================== CHAPTER 7
chap_head("7", "CONCLUDING REMARKS")

h_mod("7.1 CONCLUSION")
body("ModelSentinel demonstrates that behavioural fingerprinting combined with blockchain anchoring is a "
     "practical alternative to file-centric model integrity checks. By identifying a model through its "
     "predictions on a fixed reference set, the framework recognises an unchanged model exactly, accepts a "
     "legitimate retrain as a new authorised version, and flags a tampered or substituted model with a "
     "clear margin. Canonical JSON and SHA-256 make the fingerprint deterministic and compact, while the "
     "ModelFingerprintRegistry contract makes the approved identity tamper-evident and independently "
     "verifiable.")
body("The use of safe JSON descriptors is a significant design choice. It means that verification never "
     "executes an untrusted model file, which removes a common and dangerous attack vector. The audit "
     "database and hash chain preserve the detailed evidence behind every decision, and the reporting "
     "module turns that evidence into JSON, CSV and PDF outputs that an auditor can read without access to "
     "the source code. The scenario tests show a 23-point separation between an authorised retrain and a "
     "tampered model, and the performance measurements show that a complete verification can be performed "
     "in under a second on a standard laptop.")
body("The project also clarifies where the approach stops. A behavioural fingerprint is only as trustworthy "
     "as the descriptor that carries the predictions and the secrecy of the reference set. The descriptor "
     "is trusted to contain the true predictions of the candidate model, and descriptor signing is not yet "
     "enforced. The reference set is fixed and shared, so an adaptive attacker who knows it may attempt to "
     "overfit to it. The prototype supports tabular scikit-learn classifiers and a local, single-registrar "
     "blockchain, and its thresholds must be re-tuned for other domains. These are not reasons to abandon "
     "the approach; they are requirements for a production deployment.")
body("Future work will therefore focus on signing descriptors at the exporting service and verifying the "
     "signature before comparison; supporting deep learning models and larger reference sets with batched, "
     "GPU-accelerated inference; deploying the registry on a permissioned multi-party network with "
     "multi-signature registration and timelocks; and adding a rotating or private reference set that is "
     "more robust against adaptive attackers. Integration with model registries such as MLflow and with "
     "CI/CD pipelines for automatic release gating, role-based access control, and signed report bundles "
     "for external auditors are also natural next steps. Within its stated scope, ModelSentinel provides a "
     "coherent, reproducible and auditable answer to the question of whether a deployed model is still the "
     "model that was approved.")
page_break()

# ================================================================== REFERENCES
body("REFERENCES", indent=False, align="center", size=16, bold=True, after=18)
references = [
    'Yan et al., "Enhancing Model Intellectual Property Protection with Robustness Fingerprint Technology," '
    'IEEE Transactions on Information Forensics and Security, vol. 20, pp. 9235-9249, 2025.',
    'C. Ying et al., "BIT-FL: Blockchain-Enabled Incentivized and Secure Federated Learning Framework," '
    'IEEE Transactions on Mobile Computing, vol. 24, no. 2, Feb. 2025.',
    'H. Yazdaninejad, M. Rajarajan and M. Krol, "A Blockchain-Enabled and Transparent Evaluation of ML Models '
    'in the Decentralised Marketplace," IEEE International Conference on Blockchain, Copenhagen, Aug. 2024.',
    '"Blockchain-Based Knowledge Repository for Training Artificial Intelligence Models: Bridging AIML with '
    'Decentralized Data," IEEE TENSYMP, New Delhi, Sept. 2024.',
    '"MODEL: A Model Poisoning Defense Framework for Federated Learning via Truth Discovery," IEEE Transactions '
    'on Information Forensics and Security, vol. 19, pp. 8747-8759, 2024.',
    '"A Blockchain-based Framework for Content Provenance and Authenticity," 16th International Conference on '
    'Electronics, Computers and Artificial Intelligence (ECAI), June 2024.',
    'Y. Adi, C. Baum, M. Cisse, B. Pinkas and J. Keshet, "Turning Your Weakness into a Strength: Watermarking '
    'Deep Neural Networks by Backdooring," 27th USENIX Security Symposium, pp. 1615-1631, 2018.',
    'H. Jia, M. Yaghini, C. A. Choquette-Choo, N. Dullerud, A. Thudi, V. Chandrasekaran and N. Papernot, '
    '"Proof-of-Learning: Definitions and Practice," IEEE Symposium on Security and Privacy (SP), 2021.',
    'F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," Journal of Machine Learning Research, '
    'vol. 12, pp. 2825-2830, 2011.',
    'M. Grinberg, Flask Web Development: Developing Web Applications with Python, 2nd ed. O\'Reilly Media, 2018.',
    'G. Wood, "Ethereum: A Secure Decentralised Generalised Transaction Ledger," Ethereum Project Yellow Paper, 2014.',
    'S. Nakamoto, "Bitcoin: A Peer-to-Peer Electronic Cash System," 2008. [Online]. Available: https://bitcoin.org/bitcoin.pdf',
    'Hardhat Documentation, "Hardhat: Ethereum development environment for professionals," Nomic Foundation, 2024. '
    '[Online]. Available: https://hardhat.org/docs',
    'Web3.py Documentation, "Web3.py: Python library for interacting with Ethereum," Ethereum Foundation, 2024. '
    '[Online]. Available: https://web3py.readthedocs.io',
]
for i, ref in enumerate(references, 1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.45)
    p.paragraph_format.first_line_indent = Inches(-0.45)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run("[%d]  " % i)
    style_run(r, size=11)
    r = p.add_run(ref)
    style_run(r, size=11)

# ------------------------------------------------------------------ page numbers
for idx, section in enumerate(doc.sections):
    section.footer.is_linked_to_previous = False
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    add_page_field(p)
    if idx == 0:
        set_numbering(section, "upperRoman", 1)
    else:
        set_numbering(section, "decimal", 1)

doc.save(OUT_DOCX)
print("SAVED", OUT_DOCX)

# APPEND_BODY
