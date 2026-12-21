# -*- coding: utf-8 -*-
"""Builds the ModelSentinel final project report in the sample report format."""
import os
import json
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_BREAK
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
sec.left_margin = Inches(1.25)
sec.right_margin = Inches(1.0)
sec.top_margin = Inches(1.0)
sec.bottom_margin = Inches(1.0)
sec.header_distance = Inches(0.5)
sec.footer_distance = Inches(0.5)

# ------------------------------------------------------------------ styles
normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)

for name in ("List Bullet", "List Number"):
    st = doc.styles[name]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    st.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    st.paragraph_format.line_spacing = 1.5
    st.paragraph_format.space_after = Pt(2)


def style_run(run, size=12, bold=False, italic=False, name="Times New Roman", color=None):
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


def body(text, indent=True, after=6, size=12, align="justify", bold=False, italic=False, before=0):
    p = doc.add_paragraph()
    p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
                   "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT,
                   "right": WD_ALIGN_PARAGRAPH.RIGHT}[align]
    r = p.add_run(text)
    style_run(r, size=size, bold=bold, italic=italic)
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.space_after = Pt(after)
    pf.space_before = Pt(before)
    if indent:
        pf.first_line_indent = Inches(0.5)
    return p


def heading1(num, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run("CHAPTER %s" % num)
    style_run(r1, size=14, bold=True)
    r1.add_break()
    r2 = p.add_run(title.upper())
    style_run(r2, size=14, bold=True)
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(18)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.5
    pf.keep_with_next = True


def heading2(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    style_run(r, size=12, bold=True)
    pf = p.paragraph_format
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.keep_with_next = True


def heading3(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    style_run(r, size=12, bold=True)
    pf = p.paragraph_format
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.keep_with_next = True


def bullets(items, style="List Bullet", size=12):
    for item in items:
        p = doc.add_paragraph(style=style)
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


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def add_table(headers, rows, caption=None, widths=None, font_size=10.5, header_fill="D9E2F3"):
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = cp.add_run(caption)
        style_run(rc, size=10, bold=True)
        cp.paragraph_format.space_before = Pt(6)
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
        shade(cell, header_fill)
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
    after.paragraph_format.space_after = Pt(4)
    return table


def add_figure(filename, caption, width=6.0):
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
    style_run(r, size=10, bold=True)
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
    style_run(run, size=11)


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


# ================================================================== COVER PAGE
for _ in range(2):
    body("", indent=False, after=0)
body("VELAMMAL INSTITUTE OF TECHNOLOGY", align="center", indent=False, size=15, bold=True, after=2)
body("CHENNAI - 601 204", align="center", indent=False, size=12, after=2)
body("(An Autonomous Institution, Affiliated to Anna University, Chennai)",
     align="center", indent=False, size=10, italic=True, after=10)
body("PROJECT REPORT", align="center", indent=False, size=17, bold=True, after=4)
body("ON", align="center", indent=False, size=12, after=6)
body("AN AI-BASED FRAMEWORK FOR DETECTING",
     align="center", indent=False, size=14, bold=True, after=0)
body("UNAUTHORIZED MACHINE LEARNING MODEL CHANGES",
     align="center", indent=False, size=14, bold=True, after=0)
body("USING BLOCKCHAIN-ANCHORED BEHAVIORAL",
     align="center", indent=False, size=14, bold=True, after=0)
body("FINGERPRINTS",
     align="center", indent=False, size=14, bold=True, after=10)
body("Submitted in partial fulfilment for the award of the degree of",
     align="center", indent=False, size=11, after=2)
body("MASTER OF ENGINEERING", align="center", indent=False, size=13, bold=True, after=2)
body("IN", align="center", indent=False, size=11, after=2)
body("COMPUTER SCIENCE AND ENGINEERING", align="center", indent=False, size=13, bold=True, after=10)
body("Submitted by", align="center", indent=False, size=11, after=4)
body("R. PRAGADESH", align="center", indent=False, size=14, bold=True, after=2)
body("113325405003", align="center", indent=False, size=12, after=10)
body("Under the Guidance of", align="center", indent=False, size=11, after=4)
body("Mr. K. GOVINDASAMY, M.E.", align="center", indent=False, size=13, bold=True, after=2)
body("Assistant Professor", align="center", indent=False, size=11, after=2)
body("Department of Computer Science and Engineering", align="center", indent=False, size=11, after=12)
body("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", align="center", indent=False, size=12, bold=True, after=2)
body("VELAMMAL INSTITUTE OF TECHNOLOGY", align="center", indent=False, size=13, bold=True, after=2)
body("CHENNAI - 601 204", align="center", indent=False, size=11, after=2)
body("NOVEMBER 2026", align="center", indent=False, size=12, bold=True, after=0)
page_break()

# ================================================================== BONAFIDE
for _ in range(2):
    body("", indent=False)
front_heading("BONAFIDE CERTIFICATE")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
r = p.add_run("Certified that this Project Report titled ")
style_run(r)
r = p.add_run('"AN AI-BASED FRAMEWORK FOR DETECTING UNAUTHORIZED '
              'MACHINE LEARNING MODEL CHANGES USING BLOCKCHAIN-ANCHORED BEHAVIORAL FINGERPRINTS"')
style_run(r, bold=True)
r = p.add_run(" is the bonafide work of ")
style_run(r)
r = p.add_run("R. PRAGADESH (113325405003)")
style_run(r, bold=True)
r = p.add_run(" who carried out the project work under my supervision.")
style_run(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(36)
body("", indent=False)
body("SIGNATURE", align="center", indent=False, after=4)
body("Dr. R. VENKADESH, M.E., Ph.D.", align="center", indent=False, bold=True, after=2)
body("Head of the Department", align="center", indent=False, after=2)
body("Department of Computer Science and Engineering", align="center", indent=False, after=2)
body("Velammal Institute of Technology", align="center", indent=False, after=2)
body("Panchetti - 601 204", align="center", indent=False, after=36)
body("SIGNATURE", align="center", indent=False, after=4)
body("Mr. K. GOVINDASAMY, M.E.", align="center", indent=False, bold=True, after=2)
body("SUPERVISOR", align="center", indent=False, after=2)
body("Assistant Professor", align="center", indent=False, after=2)
body("Department of Computer Science and Engineering", align="center", indent=False, after=2)
body("Velammal Institute of Technology", align="center", indent=False, after=2)
body("Panchetti - 601 204", align="center", indent=False, after=0)
page_break()

# ================================================================== VIVA
for _ in range(4):
    body("", indent=False)
front_heading("VIVA - VOCE EXAMINATION")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
r = p.add_run("The viva-voce examination of this project work was held on ")
style_run(r)
r = p.add_run("12.11.2026")
style_run(r, bold=True)
r = p.add_run(" as part of the Master's Degree in Computer Science and Engineering.")
style_run(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(70)
body("", indent=False, after=40)
body("R. PRAGADESH", align="right", indent=False, bold=True, after=2)
body("113325405003", align="right", indent=False, after=80)
body("INTERNAL EXAMINER", align="center", indent=False, after=60)
body("EXTERNAL EXAMINER", align="center", indent=False, after=0)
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
body("Machine learning models drive real decisions in finance, healthcare, manufacturing and public "
     "services, and a silently swapped or tampered model can go unnoticed. Traditional integrity controls "
     "such as file hashing and digital signatures verify the stored model artifact, but they cannot tell a "
     "legitimate retraining run from a malicious modification: every retrained model produces a new hash, "
     "so authorised updates look exactly like attacks. Model watermarking and data drift monitoring address "
     "related but different problems, namely ownership and input distribution, and neither provides a "
     "tamper-evident, behaviour-level record of what a deployed model actually does.")
body("This project, ModelSentinel, proposes an AI-based framework for detecting unauthorised machine "
     "learning model changes using blockchain-anchored behavioural fingerprints. A model is identified not "
     "by its file bytes but by what it predicts on a fixed, versioned reference set. The prediction labels "
     "and probability vectors are canonicalised into a deterministic JSON document and hashed with SHA-256 "
     "to produce a compact behavioural fingerprint. The fingerprint, its manifest hash and model metadata "
     "are registered in the ModelFingerprintRegistry smart contract deployed on a local Hardhat blockchain, "
     "which makes later alteration evident and preserves a complete version history.")
body("Candidate models are submitted as safe JSON descriptors, so untrusted model files are never executed "
     "during verification. The framework recomputes the candidate fingerprint, compares it with the "
     "registered baseline, and calculates label agreement and probability divergence. The decision engine "
     "classifies the candidate as unchanged, an authorised retrained version, behavioural drift requiring "
     "review, or a tampered/unauthorised model. Every decision, score, descriptor hash and blockchain "
     "transaction is written to an append-only audit database and can be exported as JSON, CSV or PDF "
     "reports. Scenario tests with an identical copy, a legitimate retrain, a drift case, a tampered model "
     "and a substituted model show that the approach separates authorised updates from attacks while "
     "producing verifiable evidence for auditors.")
body("Keywords: Behavioural Fingerprinting, Machine Learning Security, Blockchain, Smart Contract, Model "
     "Integrity, Model Provenance, Audit Trail.", bold=False, italic=True)
page_break()

# ================================================================== TAMIL ABSTRACT
front_heading("ABSTRACT (TAMIL)")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
r = p.add_run(
    "இயந்திர கற்றல் மாதிரிகள் இன்று முக்கியமான முடிவுகளை எடுக்கப் பயன்படுகின்றன. "
    "ஒரு மாதிரி அனுமதியின்றி மாற்றப்பட்டாலோ, வேறொரு மாதிரியால் மாற்றப்பட்டாலோ அதைக் "
    "கண்டறிவது கடினம். தற்போதுள்ள கோப்பு ஹாஷிங் மற்றும் மின்னணு கையொப்ப முறைகள் "
    "கோப்பின் பைட்டுகள் மாறியிருப்பதை மட்டுமே காட்டுகின்றன; சட்டப்பூர்வமான மறுபயிற்சிக்கும் "
    "தீங்கிழைக்கும் மாற்றத்திற்கும் இடையிலான வேறுபாட்டை அவை அறிய முடியாது.")
style_run(r, size=12, name="Nirmala UI")
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p.paragraph_format.first_line_indent = Inches(0.5)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
r = p.add_run(
    "இந்த ஆய்வறிக்கை, மாதிரியின் நடத்தையை அடிப்படையாகக் கொண்ட பிளாக்செயின் "
    "ஆதாரமுள்ள கைரேகை முறையை (ModelSentinel) முன்மொழிகிறது. நிலையான குறிப்பு "
    "தரவுத்தொகுப்பில் மாதிரி அளிக்கும் கணிப்புகளைத் தரப்படுத்தி, SHA-256 மூலம் "
    "ஹாஷ் செய்து ஒரு சிறிய நடத்தை கைரேகை உருவாக்கப்படுகிறது. இந்தக் கைரேகை "
    "ModelFingerprintRegistry எனும் Solidity ஸ்மார்ட் ஒப்பந்தத்தில் "
    "பதிவு செய்யப்படுவதால், பின்னர் நடைபெறும் மாற்றங்களைக் கண்டறிய முடியும்.")
style_run(r, size=12, name="Nirmala UI")
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p.paragraph_format.first_line_indent = Inches(0.5)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
r = p.add_run(
    "வேட்பு மாதிரிகள் பாதுகாப்பான JSON விவரக்குறிப்புகளாகச் சமர்ப்பிக்கப்படுவதால், "
    "நம்பகமற்ற கோப்புகள் இயக்கப்படுவதில்லை. கைரேகை ஒப்பீடு, ஒப்பந்த அளவு மற்றும் "
    "நிகழ்தகவு வேறுபாடு ஆகியவற்றின் அடிப்படையில் மாதிரி மாற்றமில்லாதது, அங்கீகரிக்கப்பட்ட "
    "புதுப்பிப்பு, நடத்தை விலகல் அல்லது தீங்கிழைக்கும் மாற்றம் என வகைப்படுத்தப்படுகிறது. "
    "அனைத்து முடிவுகளும் தணிக்கைத் தரவுத்தளத்தில் பதிவு செய்யப்பட்டு JSON, CSV மற்றும் "
    "PDF அறிக்கைகளாக வெளியிடப்படுகின்றன.")
style_run(r, size=12, name="Nirmala UI")
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p.paragraph_format.first_line_indent = Inches(0.5)
page_break()

# ================================================================== TOC
front_heading("TABLE OF CONTENTS")
toc_rows = [
    ("", "ABSTRACT (ENGLISH)", pg("p_abs", "V"), True),
    ("", "ABSTRACT (TAMIL)", pg("p_tam", "VI"), True),
    ("", "LIST OF FIGURES", pg("p_lof", "IX"), True),
    ("", "LIST OF TABLES", pg("p_lot", "X"), True),
    ("1", "INTRODUCTION", pg("ch1"), True),
    ("2", "LITERATURE REVIEW", pg("ch2"), True),
    ("3", "SYSTEM ANALYSIS", pg("ch3"), True),
    ("", "3.1  Feasibility Study", pg("s3_1"), False),
    ("", "3.2  Existing System", pg("s3_2"), False),
    ("", "3.3  Problem Statement", pg("s3_3"), False),
    ("", "3.4  Proposed System", pg("s3_4"), False),
    ("", "3.5  Advantages of the Proposed System", pg("s3_5"), False),
    ("", "3.6  Comparison of Existing and Proposed Systems", pg("s3_6"), False),
    ("4", "REQUIREMENT SPECIFICATION", pg("ch4"), True),
    ("", "4.1  Introduction", pg("s4_1"), False),
    ("", "4.2  Hardware Requirements", pg("s4_2"), False),
    ("", "4.3  Software Requirements", pg("s4_3"), False),
    ("", "4.4  Technologies and Programming Languages", pg("s4_4"), False),
    ("", "4.5  Functional Requirements", pg("s4_5"), False),
    ("", "4.6  Non-Functional Requirements", pg("s4_6"), False),
    ("5", "SYSTEM DESIGN", pg("ch5"), True),
    ("", "5.1  System Architecture", pg("s5_1"), False),
    ("", "5.2  Behavioural Fingerprint Design", pg("s5_2"), False),
    ("", "5.3  Data Flow Diagrams", pg("s5_3"), False),
    ("", "5.4  Activity Diagram", pg("s5_4"), False),
    ("", "5.5  Collaboration Diagram", pg("s5_5"), False),
    ("", "5.6  Database Design", pg("s5_6"), False),
    ("", "5.7  Smart Contract Design", pg("s5_7"), False),
    ("", "5.8  User Interface Design", pg("s5_8"), False),
    ("6", "SYSTEM IMPLEMENTATION", pg("ch6"), True),
    ("", "6.1  List of Modules", pg("s6_1"), False),
    ("", "6.2  Flask Dashboard Module", pg("s6_2"), False),
    ("", "6.3  Machine Learning Pipeline Module", pg("s6_3"), False),
    ("", "6.4  Fingerprint Engine Module", pg("s6_4"), False),
    ("", "6.5  Comparison and Anomaly Detection Module", pg("s6_5"), False),
    ("", "6.6  Smart Contract Module", pg("s6_6"), False),
    ("", "6.7  Audit Database Module", pg("s6_7"), False),
    ("", "6.8  Reporting Module", pg("s6_8"), False),
    ("", "6.9  Deployment and Execution", pg("s6_9"), False),
    ("7", "TESTING AND RESULTS", pg("ch7"), True),
    ("", "7.1  Testing Objectives and Environment", pg("s7_1"), False),
    ("", "7.2  Test Procedures", pg("s7_2"), False),
    ("", "7.3  Functional Test Cases", pg("s7_3"), False),
    ("", "7.4  Scenario-Based Validation", pg("s7_4"), False),
    ("", "7.5  Performance Results", pg("s7_5"), False),
    ("", "7.6  Security Analysis and Discussion", pg("s7_6"), False),
    ("8", "CONCLUSION AND FUTURE ENHANCEMENT", pg("ch8"), True),
    ("", "8.1  Conclusion", pg("s8_1"), False),
    ("", "8.2  Limitations", pg("s8_2"), False),
    ("", "8.3  Future Enhancements", pg("s8_3"), False),
    ("", "REFERENCES", pg("refs"), True),
]
table = doc.add_table(rows=1, cols=3)
table.style = "Table Grid"
table.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr = table.rows[0].cells
for i, text in enumerate(["CHAPTER NO", "TITLE", "PAGE NO"]):
    hdr[i].text = ""
    p = hdr[i].paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    style_run(r, size=10, bold=True)
    shade(hdr[i], "D9E2F3")
for num, title, page, is_ch in toc_rows:
    cells = table.add_row().cells
    cells[0].text = ""
    cells[1].text = ""
    cells[2].text = ""
    p0 = cells[0].paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r0 = p0.add_run(num)
    style_run(r0, size=10, bold=is_ch)
    p1 = cells[1].paragraphs[0]
    r1 = p1.add_run(title)
    style_run(r1, size=10, bold=is_ch)
    if not is_ch and num == "":
        p1.paragraph_format.left_indent = Inches(0.15)
    p2 = cells[2].paragraphs[0]
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p2.add_run(page)
    style_run(r2, size=10, bold=is_ch)
    for c in cells:
        for pp in c.paragraphs:
            pp.paragraph_format.space_after = Pt(0)
            pp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
for row in table.rows:
    row.cells[0].width = Inches(1.0)
    row.cells[1].width = Inches(4.3)
    row.cells[2].width = Inches(1.0)
page_break()

# ================================================================== LIST OF FIGURES
front_heading("LIST OF FIGURES")
fig_rows = [
    ("Fig. 5.1.1", "ModelSentinel System Architecture", pg("fig1", "00")),
    ("Fig. 5.2.1", "Behavioural Fingerprint Generation and Verification", pg("fig2", "00")),
    ("Fig. 5.3.1", "Data Flow Diagram - Level 0", pg("fig3", "00")),
    ("Fig. 5.3.2", "Data Flow Diagram - Level 1", pg("fig4", "00")),
    ("Fig. 5.4.1", "Activity Diagram", pg("fig5", "00")),
    ("Fig. 5.5.1", "Collaboration Diagram", pg("fig6", "00")),
    ("Fig. 6.1.1", "Module Interaction Diagram", pg("fig7", "00")),
    ("Fig. 7.4.1", "Behavioural Agreement Scores for Verification Scenarios", pg("fig8", "00")),
]
add_table(["FIGURE NO", "TITLE", "PAGE NO"], fig_rows, font_size=10.5, widths=[1.2, 4.1, 1.0])
page_break()

# ================================================================== LIST OF TABLES
front_heading("LIST OF TABLES")
table_rows = [
    ("Table 2.1", "Summary of Reviewed Literature", pg("tab1", "00")),
    ("Table 3.1", "Comparison of Existing and Proposed Systems", pg("tab2", "00")),
    ("Table 4.1", "Hardware Requirements", pg("tab3", "00")),
    ("Table 4.2", "Software Requirements", pg("tab4", "00")),
    ("Table 5.1", "Audit Database Schema", pg("tab5", "00")),
    ("Table 5.2", "Smart Contract Functions", pg("tab6", "00")),
    ("Table 6.1", "List of Modules", pg("tab7", "00")),
    ("Table 7.1", "Test Environment", pg("tab8", "00")),
    ("Table 7.2", "Functional Test Cases", pg("tab9", "00")),
    ("Table 7.3", "Scenario-Based Verification Results", pg("tab10", "00")),
    ("Table 7.4", "Measured Performance of the Prototype", pg("tab11", "00")),
]
add_table(["TABLE NO", "TABLE", "PAGE NO"], table_rows, font_size=10.5, widths=[1.2, 4.1, 1.0])

# body section starts on a new page
body_sec = doc.add_section(WD_SECTION.NEW_PAGE)

# ================================================================== CHAPTER 1
heading1("1", "INTRODUCTION")

heading2("1.1 Introduction")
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

heading2("1.2 Machine Learning Model Security")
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

heading2("1.3 Motivation for Behavioural Fingerprinting")
body("Two models that are functionally equivalent may have very different files, while two models with "
     "almost identical files may behave differently on rare inputs. File identity is therefore a poor proxy "
     "for behavioural identity. A behavioural fingerprint captures a model's response to a fixed, "
     "representative set of inputs. If the reference set and the serialization rules are fixed, the "
     "fingerprint becomes a deterministic function of the model's decision behaviour. Any meaningful change "
     "in the model, whether from retraining, fine-tuning or tampering, changes the fingerprint; an identical "
     "model always reproduces it. This property makes behavioural fingerprints attractive for versioning, "
     "regression testing and integrity verification.")
body("A fingerprint alone, however, is only a number. To be trustworthy it must be stored somewhere that "
     "the model owner cannot quietly rewrite after an incident. A blockchain provides exactly this property "
     "[12]: records are append-only, timestamped and independently verifiable. Anchoring a behavioural "
     "fingerprint in a smart contract therefore combines behaviour-level identity with evidence-level "
     "immutability.")

heading2("1.4 Introduction to ModelSentinel")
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

heading2("1.5 Objectives of the Project")
bullets([
    "To design a behaviour-centric model identity that is stable for an unchanged model and sensitive to meaningful changes.",
    "To generate a compact, deterministic behavioural fingerprint from predictions on a fixed, versioned reference set.",
    "To anchor fingerprints and model metadata in a Solidity smart contract so that later alteration becomes evident.",
    "To analyse candidate models through safe JSON descriptors without executing untrusted model files.",
    "To distinguish authorised retraining from tampering using agreement and divergence metrics with configurable thresholds.",
    "To maintain a complete, append-only audit trail and generate JSON, CSV and PDF reports for auditors.",
])

heading2("1.6 Scope of the Project")
body("The scope of this project is the design, implementation and evaluation of a prototype integrity "
     "verification framework for supervised machine learning classifiers. The prototype supports tabular "
     "classification models built with scikit-learn, a local Ethereum-compatible blockchain provided by "
     "Hardhat, and a single-organization trust model in which the model owner and the auditor use the same "
     "dashboard. Multi-tenant access control, public blockchain deployment and support for large deep "
     "learning models are outside the present scope and are discussed as future enhancements in Chapter 8.")

heading2("1.7 Organisation of the Report")
body("Chapter 2 reviews related work on model fingerprinting, watermarking, blockchain-based provenance and "
     "federated learning security. Chapter 3 analyses the existing system, states the problem and presents "
     "the proposed system. Chapter 4 specifies hardware, software and technology requirements. Chapter 5 "
     "presents the system design, including architecture, data flow, activity and collaboration diagrams, "
     "database design and smart contract design. Chapter 6 describes the implementation of each module. "
     "Chapter 7 reports the testing procedure, functional test cases, scenario-based validation and "
     "performance results. Chapter 8 concludes the report and outlines future enhancements.")
page_break()

# ================================================================== CHAPTER 2
heading1("2", "LITERATURE REVIEW")
body("This chapter reviews representative work on model intellectual property protection, model "
     "watermarking, verifiable training, blockchain-based provenance and secure federated learning. The aim "
     "is to identify which ideas can be reused for post-deployment integrity verification and which gaps "
     "remain. The reviewed papers are summarised in Table 2.1 at the end of the chapter.")

heading2("2.1 Enhancing Model Intellectual Property Protection with Robustness Fingerprint Technology")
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

heading2("2.2 BIT-FL: Blockchain-Enabled Incentivized and Secure Federated Learning Framework")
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

heading2("2.3 A Blockchain-Enabled and Transparent Evaluation of ML Models in the Decentralised Marketplace")
body("Yazdaninejad et al. [3] study how machine learning models can be evaluated transparently when they "
     "are traded in a decentralised marketplace. Model metadata, evaluation results and transaction details "
     "are recorded on-chain so that buyers can verify claims without relying on a central broker. Smart "
     "contracts automate the exchange and make evaluation history auditable.")
body("The paper highlights two requirements that also appear in ModelSentinel: evaluation evidence must be "
     "tamper-evident, and model metadata must be tied to a verifiable record. Its evaluation is concerned "
     "with predictive quality and marketplace fairness, however, and does not attempt to detect silent "
     "substitution of a model after purchase. ModelSentinel complements such a marketplace by providing a "
     "behavioural identity that can be checked at any later point.")

heading2("2.4 Blockchain-Based Knowledge Repository for Training Artificial Intelligence Models")
body("This IEEE TENSYMP paper [4] explores a blockchain-based knowledge repository that bridges artificial "
     "intelligence and machine learning with decentralised data. The repository records data and model "
     "artefacts with provenance metadata, and smart contracts govern access and usage. The motivation is to "
     "improve trust, traceability and sharing in collaborative AI development.")
body("The work establishes provenance as a first-class concern and shows how on-chain records can support "
     "reproducibility. Provenance of training data is necessary but not sufficient for deployment integrity: "
     "a model can be trained from authentic data and later replaced. ModelSentinel therefore anchors the "
     "behaviour of the final model, not only the provenance of its inputs.")

heading2("2.5 MODEL: A Model Poisoning Defense Framework for Federated Learning via Truth Discovery")
body("The MODEL framework [5] defends federated learning against model poisoning by treating client updates "
     "as claims and using truth-discovery techniques to estimate which updates are consistent with the "
     "majority. Malicious or corrupted updates are down-weighted before aggregation. The approach is "
     "evaluated against a range of poisoning strategies and shows improved robustness without a trusted "
     "central validator.")
body("MODEL is complementary to ModelSentinel. It operates during training and tries to prevent a bad model "
     "from being produced; ModelSentinel operates after deployment and tries to detect a bad model from being "
     "served. The behavioural consistency idea is shared, which supports the use of prediction agreement as "
     "a meaningful signal.")

heading2("2.6 A Blockchain-Based Framework for Content Provenance and Authenticity")
body("This ECAI paper [6] presents a blockchain-based framework for content provenance and authenticity. "
     "Content is hashed, the hash is anchored on-chain with metadata, and later verification compares the "
     "recomputed hash with the ledger record. Because the ledger is append-only, any modification to the "
     "content or to the recorded metadata becomes detectable.")
body("The architecture is close to the anchoring mechanism used in ModelSentinel, and it validates the "
     "practicality of hash-based on-chain registration. The important difference is the object being hashed. "
     "A content hash proves that a file is unchanged; it cannot distinguish an authorised new version from "
     "an unauthorised replacement. ModelSentinel replaces the file hash with a behavioural fingerprint and "
     "adds a versioned comparison step.")

heading2("2.7 Watermarking Deep Neural Networks by Backdooring")
body("Adi et al. [7] propose to watermark deep neural networks by embedding a secret backdoor during "
     "training. The model behaves normally on ordinary inputs but produces a chosen output for a secret "
     "trigger. Ownership can later be demonstrated by querying the trigger. The paper analyses the "
     "trade-off between watermark strength and model accuracy and discusses removal attempts.")
body("Watermarking is valuable for ownership disputes, but it is not a complete integrity solution. A "
     "watermark may survive fine-tuning yet fail to reveal that the model has been changed, and an attacker "
     "who knows the trigger can attempt to remove or forge it. ModelSentinel does not need a secret trigger; "
     "it characterises ordinary behaviour on a shared reference set, which is better suited to version "
     "control and operational monitoring.")

heading2("2.8 Proof-of-Learning: Definitions and Practice")
body("Jia et al. [8] introduce proof-of-learning, a mechanism by which a model owner can prove that a model "
     "was produced by a particular training procedure. The proof consists of a reproducible training trace, "
     "including intermediate checkpoints, which a verifier can re-execute or check for consistency. The "
     "authors discuss the cost of verification and the conditions under which a proof is meaningful.")
body("Proof-of-learning provides strong process provenance, but it is expensive and poorly suited to frequent "
     "post-deployment checks. ModelSentinel deliberately chooses a lightweight behavioural check that can be "
     "run on every release or even periodically in production. The two approaches are complementary: "
     "proof-of-learning can establish how a baseline was produced, while behavioural fingerprints verify "
     "what is actually deployed.")

heading2("2.9 Research Gap")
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
heading1("3", "SYSTEM ANALYSIS")

heading2("3.1 Feasibility Study")
body("A feasibility study was carried out before implementation to confirm that the proposed framework "
     "could be built with available resources and would solve a real operational problem. Four dimensions "
     "were considered.")
heading3("3.1.1 Technical Feasibility")
body("Every component of the prototype is available as mature open-source software. Python and "
     "scikit-learn provide model training and prediction, Flask provides the web layer, Web3.py connects to "
     "an Ethereum-compatible node, and Hardhat supplies a local blockchain and contract testing tools. "
     "SHA-256 is available in the Python standard library. The only non-trivial requirement is a stable "
     "reference set and a deterministic serialization convention, both of which are straightforward to "
     "implement. The prototype therefore requires no specialised hardware and can run on a standard laptop.")
heading3("3.1.2 Operational Feasibility")
body("The workflow is designed around roles that already exist in a model release process: a model owner "
     "who enrols a baseline and submits candidates, and an auditor who reviews evidence. The dashboard "
     "presents a small number of clear actions, and every decision is explained with scores and a reason "
     "code. Because verification consumes a JSON descriptor rather than a model binary, it can be performed "
     "by a reviewer who does not have the training environment or the ability to execute untrusted code. "
     "This makes the procedure acceptable in security-sensitive organisations.")
heading3("3.1.3 Economic Feasibility")
body("The framework uses only free and open-source tools. A local Hardhat chain has no transaction costs, "
     "and the audit database is a single SQLite file. The main cost is the engineering effort required to "
     "integrate the components and to define the reference set. Compared with commercial model-governance "
     "platforms, the prototype is inexpensive, and the design can later be moved to a permissioned chain "
     "without changing the application logic.")
heading3("3.1.4 Schedule Feasibility")
body("The project was decomposed into six increments: requirement analysis, baseline training, fingerprint "
     "engine, smart contract, dashboard integration and testing. Each increment produced a demonstrable "
     "artifact, which allowed testing to start early and reduced integration risk. The modular structure "
     "also means that a delay in one component, such as the reporting module, does not block the core "
     "verification workflow.")

heading2("3.2 Existing System")
body("Organisations currently rely on a mixture of the following mechanisms. Each solves part of the "
     "problem, but none provides behaviour-level, tamper-evident verification of a deployed model.")
heading3("3.2.1 File Hashing")
body("A cryptographic hash such as SHA-256 is computed over the model file and stored alongside it. At "
     "verification time the hash is recomputed and compared. This reliably detects any byte-level change, "
     "including accidental corruption. Its weakness is semantic: a legitimate retraining run changes every "
     "byte and therefore produces a new hash, so an authorised update is indistinguishable from an attack. "
     "The check also says nothing about what the model predicts, and an attacker who can modify both the "
     "file and the stored hash defeats it completely.")
heading3("3.2.2 Digital Signatures")
body("The publisher signs the model artifact with a private key, and the verifier checks the signature "
     "against a trusted public key. This establishes who released the file and that it has not been "
     "modified since signing. It does not establish that the signed file is the model that was approved for "
     "a particular deployment, nor does it handle the case in which the signer's key is compromised. "
     "Signature verification is also file-centric, so it inherits the retraining problem.")
heading3("3.2.3 Model Watermarking")
body("A watermark is embedded in the model parameters or in its behaviour so that ownership can later be "
     "proved. Watermarks are useful in disputes about stolen or distilled models. They are not designed to "
     "detect small unauthorised changes, and they can be removed or degraded by fine-tuning, pruning or "
     "model extraction. A watermark also does not provide a version history or a timestamp that an "
     "independent auditor can verify.")
heading3("3.2.4 Data Drift Monitoring")
body("Drift monitors compare the distribution of incoming requests with the distribution seen during "
     "training. A significant shift triggers retraining or investigation. This is valuable for maintaining "
     "accuracy, but it monitors the input data, not the identity of the model. A replaced model serving the "
     "same input distribution will not be detected, and a legitimate change in user behaviour will raise a "
     "false alarm.")
heading3("3.2.5 Centralized Logging")
body("Deployment tools and model registries often keep an audit log in a relational database. The log is "
     "useful for operations, but it is controlled by the same administrator who controls the model store. "
     "Records can be edited or deleted, timestamps can be adjusted, and there is no independent evidence "
     "that a particular model was ever approved. The log therefore has limited value in a dispute or a "
     "post-incident investigation.")

heading2("3.3 Problem Statement")
body("Existing integrity mechanisms are file-centric, depend on a mutable central record, and cannot "
     "distinguish authorised retraining from unauthorised modification. They do not describe what a model "
     "actually does, they provide no immutable evidence of approval, and they offer no safe way to evaluate "
     "a candidate supplied by another party. There is a need for a framework that identifies a model by its "
     "behaviour, anchors that identity in an immutable registry, compares candidates against an approved "
     "baseline with explicit metrics, and records the entire decision process in an auditable form.")

heading2("3.4 Proposed System")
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

heading2("3.5 Advantages of the Proposed System")
bullets([
    "Separates legitimate retraining from tampering by comparing behaviour rather than file bytes.",
    "Provides immutable, timestamped evidence through a smart contract on an append-only ledger.",
    "Avoids executing untrusted model files by analysing safe JSON descriptors.",
    "Preserves a complete version history so that authorised updates remain auditable.",
    "Uses explicit, configurable agreement and divergence thresholds instead of opaque decisions.",
    "Produces machine-readable and human-readable reports suitable for audits and incident reviews.",
    "Runs entirely on free, open-source tools and standard hardware.",
])

heading2("3.6 Comparison of Existing and Proposed Systems")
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
page_break()

# ================================================================== CHAPTER 4
heading1("4", "REQUIREMENT SPECIFICATION")

heading2("4.1 Introduction")
body("This chapter specifies the hardware, software and technology requirements of ModelSentinel, followed "
     "by the functional and non-functional requirements that guided implementation. The requirements are "
     "deliberately modest so that the prototype can be reproduced on a standard student laptop and later "
     "scaled to a server deployment.")

heading2("4.2 Hardware Requirements")
body("The prototype performs model training and inference on the CPU and runs a local blockchain node in a "
     "separate process. The requirements in Table 4.1 are sufficient for a dataset of a few thousand "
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
    caption="Table 4.1: Hardware Requirements",
    widths=[1.4, 2.5, 2.3],
    font_size=9.5,
)

heading2("4.3 Software Requirements")
body("All software components are open source. Table 4.2 lists the tools and their roles. Version numbers "
     "are those used in the tested environment; later compatible releases should also work.")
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
    caption="Table 4.2: Software Requirements",
    widths=[1.7, 1.45, 3.05],
    font_size=9.5,
)

heading2("4.4 Technologies and Programming Languages")
heading3("4.4.1 Python")
body("Python was chosen for its readability and its mature machine learning ecosystem. The application, "
     "the fingerprint engine, the comparison logic, the audit layer and the reporting layer are all written "
     "in Python, which keeps the data model consistent across components. Python's standard library "
     "provides hashlib for SHA-256, json for canonical serialization and sqlite3 for the audit store.")
heading3("4.4.2 Flask")
body("Flask [10] provides a lightweight web framework with explicit routing and template rendering. It is well "
     "suited to a prototype that needs a small dashboard rather than a full content-management system. "
     "Routes are organised around the enrolment, verification, history and reporting use cases, and the "
     "same functions are exposed as JSON endpoints for scripted use.")
heading3("4.4.3 scikit-learn")
body("scikit-learn [9] supplies the classifiers used in the prototype, including RandomForestClassifier, "
     "LogisticRegression and GradientBoostingClassifier, together with preprocessing pipelines, train-test "
     "splitting and metrics. The predict_proba interface returns the probability vectors that form the raw "
     "material of the behavioural fingerprint.")
heading3("4.4.4 Solidity and Hardhat")
body("Solidity is the contract language of the Ethereum Virtual Machine [11]. The ModelFingerprintRegistry "
     "contract stores fingerprint records and exposes registration and verification functions. Hardhat [13] "
     "provides a local node with deterministic accounts, a Solidity compiler, a testing framework and "
     "deployment scripts, which makes the blockchain layer reproducible on a laptop.")
heading3("4.4.5 Web3.py")
body("Web3.py [14] connects the Flask application to the Hardhat node over JSON-RPC. It loads the compiled "
     "contract ABI, signs transactions with a development account and reads contract state. Separating "
     "this layer into a small client module keeps blockchain details out of the business logic.")
heading3("4.4.6 SQLite and ReportLab")
body("SQLite provides a zero-configuration relational store for models, runs, evidence entries and "
     "reports. ReportLab generates PDF reports with summary tables and evidence sections. JSON and CSV "
     "exports are produced directly from the same query layer, so all three formats report the same facts.")

heading2("4.5 Functional Requirements")
bullets([
    "FR-1: The system shall train and enrol a baseline classifier and compute its behavioural fingerprint.",
    "FR-2: The system shall register the fingerprint, model identifier, version, manifest hash and timestamp on-chain.",
    "FR-3: The system shall accept a candidate JSON descriptor and validate its schema, count and manifest hash.",
    "FR-4: The system shall recompute the candidate fingerprint and compare it with the registered baseline.",
    "FR-5: The system shall compute label agreement and probability divergence scores.",
    "FR-6: The system shall classify the candidate as unchanged, authorised update, drift or tampered/unauthorised.",
    "FR-7: The system shall record every run and its evidence in an append-only audit database.",
    "FR-8: The system shall export reports in JSON, CSV and PDF formats.",
    "FR-9: The system shall provide a dashboard for enrolment, verification, history and report download.",
    "FR-10: The system shall prevent execution of untrusted model files during verification.",
])

heading2("4.6 Non-Functional Requirements")
bullets([
    "Security: descriptors are validated before use; the contract restricts registration to authorised accounts; evidence is hash-chained.",
    "Reliability: a failed blockchain transaction must not lose the audit record; the run is marked pending and retried.",
    "Performance: fingerprint generation for 500 reference inputs should complete in under two seconds on the target laptop.",
    "Usability: a verification result must be understandable without reading code, with scores, reason codes and next steps.",
    "Maintainability: modules are separated by responsibility and communicate through small, typed interfaces.",
    "Portability: the application runs on Windows, Linux and macOS with the same Python dependencies.",
    "Traceability: every decision must be reproducible from the stored descriptor hash, fingerprints and thresholds.",
])
page_break()

# ================================================================== CHAPTER 5
heading1("5", "SYSTEM DESIGN")
body("This chapter presents the design of ModelSentinel. It begins with the overall architecture, then "
     "describes the behavioural fingerprint design, the data flow, the activity and collaboration views, "
     "the audit database, the smart contract and the user interface. The design follows a layered structure "
     "so that the machine learning, blockchain and presentation concerns remain independent.")

heading2("5.1 System Architecture")
body("The architecture has five layers. The presentation layer is a Flask dashboard with pages for "
     "enrolment, verification, history and reports. The application layer coordinates requests and applies "
     "validation and decision logic. The machine learning layer trains models and produces reference "
     "predictions. The trust layer consists of the fingerprint engine and the ModelFingerprintRegistry "
     "smart contract. The persistence layer contains the audit database and the report store.")
body("Figure 5.1.1 shows the components and their interactions. A model owner or auditor interacts with the "
     "dashboard. Enrolment flows from the reference dataset and baseline model through the ML pipeline to "
     "the fingerprint engine, which writes the fingerprint to the smart contract. Verification flows from a "
     "candidate descriptor through validation, fingerprint recomputation and comparison, then to a decision "
     "that is anchored as a new record and written to the audit database. The reporting module reads the "
     "audit database and produces JSON, CSV and PDF outputs.")
add_figure("fig_architecture.png", "Fig. 5.1.1: ModelSentinel System Architecture", width=6.1)
body("The separation between the trust layer and the persistence layer is intentional. The audit database "
     "holds rich evidence for investigation, while the smart contract holds only the compact fingerprint "
     "and metadata. Even if the database is altered, the on-chain record can be used to detect the "
     "discrepancy. Conversely, the blockchain is not used as a bulk store; it is used only for the small "
     "amount of data that must be immutable.")

heading2("5.2 Behavioural Fingerprint Design")
body("The fingerprint is designed to be deterministic, compact and sensitive to meaningful behavioural "
     "change. The reference set R is a fixed list of inputs drawn once from a held-out split using "
     "stratified sampling with a recorded random seed. The list, its order and the preprocessing pipeline "
     "are frozen and described by a manifest file whose SHA-256 hash is stored with every fingerprint. This "
     "prevents a subtle attack in which an attacker changes the reference set to make a different model "
     "look identical.")
body("For each input x in R, the model returns a probability vector p(x). The engine records the predicted "
     "label and the probabilities rounded to six decimal places. Rounding suppresses insignificant "
     "floating-point differences between runs while preserving meaningful changes. The records are "
     "serialized as canonical JSON: keys sorted, separators fixed, UTF-8 encoding and no insignificant "
     "whitespace. The fingerprint is the SHA-256 digest of the canonical byte string. Formally, for a model "
     "M and reference set R = {x1, ..., xN},")
body("F(M) = SHA-256( canonical_json( { (argmax p(xi), round(p(xi), 6)) | i = 1..N } ) ).",
     indent=False, align="center", italic=True, after=10)
body("The design has three consequences. An unchanged model always reproduces the same fingerprint, so "
     "verification is exact and cheap. Any change that alters a prediction or a probability beyond the "
     "rounding precision changes the fingerprint, so tampering is visible. And because the fingerprint is a "
     "hash, it reveals nothing about individual predictions, which limits leakage of model behaviour.")
body("A fingerprint by itself cannot say how different two models are. For that reason the design also "
     "retains the reference prediction vectors in the descriptor and in the audit database, protected by "
     "their own hash. The comparison module can then compute graded scores rather than a binary mismatch.")
add_figure("fig_pipeline.png", "Fig. 5.2.1: Behavioural Fingerprint Generation and Verification", width=6.1)

heading2("5.3 Data Flow Diagrams")
body("The level-0 diagram in Figure 5.3.1 treats ModelSentinel as a single process. The model owner or "
     "auditor supplies a descriptor or an enrolment request and receives a decision and a report. The "
     "blockchain network receives fingerprint records and returns the registered record during "
     "verification. The audit database stores evidence and results.")
add_figure("fig_dfd0.png", "Fig. 5.3.1: Data Flow Diagram - Level 0", width=5.9)
body("The level-1 diagram in Figure 5.3.2 decomposes the system into six processes. Process 1.0 manages "
     "model and descriptor intake. Process 2.0 computes the behavioural fingerprint. Process 3.0 compares "
     "the candidate with the baseline. Process 4.0 anchors or verifies the record on-chain. Process 5.0 "
     "records audit evidence. Process 6.0 generates reports. The data stores D1 to D4 hold models, "
     "fingerprints, audit entries and reports respectively.")
add_figure("fig_dfd1.png", "Fig. 5.3.2: Data Flow Diagram - Level 1", width=6.1)

heading2("5.4 Activity Diagram")
body("The activity diagram in Figure 5.4.1 describes the verification workflow. The user submits a model "
     "file for enrolment or a JSON descriptor for verification. The dashboard validates the schema and "
     "checksums. If the descriptor is invalid, the request is rejected and the failure is logged. Otherwise "
     "the fingerprint is recomputed and the registry is queried. If the fingerprint matches a registered "
     "record, the model is marked unchanged or trusted. If it does not match, the comparison module "
     "computes agreement and divergence. A score at or above the authorisation threshold leads to "
     "registration of a new version; a lower score is flagged as tampering or an unauthorised clone. In "
     "both cases a report is generated and the evidence is logged.")
add_figure("fig_activity.png", "Fig. 5.4.1: Activity Diagram", width=5.5)

heading2("5.5 Collaboration Diagram")
body("The collaboration diagram in Figure 5.5.1 shows the objects involved in a verification request and "
     "the order of messages. The auditor submits a descriptor to the dashboard (1). The dashboard validates "
     "and persists it (2), asks the fingerprint engine to compute the candidate fingerprint (3), and passes "
     "the result to the comparison engine (4). The comparison engine verifies the registered record through "
     "the registry contract (5), which returns the anchored record (6). The decision is sent to the report "
     "generator (7), which writes evidence to the audit database (8). The audit trail is then available to "
     "the auditor (9).")
add_figure("fig_collab.png", "Fig. 5.5.1: Collaboration Diagram", width=5.9)

heading2("5.6 Database Design")
body("The audit database is a SQLite database with four main tables. The models table stores each enrolled "
     "model and its on-chain reference. The runs table stores each verification request and its outcome. "
     "The evidence table stores the hash-chained payload for each run. The reports table stores generated "
     "report metadata. Table 5.1 summarises the schema.")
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
    caption="Table 5.1: Audit Database Schema",
    widths=[1.0, 3.2, 2.0],
    font_size=9,
)
body("The evidence table implements a simple hash chain. For each new row, the engine computes "
     "payload_hash = SHA-256(payload_json) and entry_hash = SHA-256(prev_hash || payload_hash || "
     "created_at). The previous entry hash is copied into prev_hash. Any deletion or modification of an "
     "earlier row breaks the chain at that point, and the verification routine can report the first broken "
     "link. The chain is independent of the blockchain: the blockchain protects the fingerprint, while the "
     "hash chain protects the detailed evidence.")

heading2("5.7 Smart Contract Design")
body("The ModelFingerprintRegistry contract is deliberately small. It stores a record for each fingerprint "
     "and maintains an index from model identifier to the list of versions. A record contains the model "
     "identifier, version string, fingerprint, reference-manifest hash, timestamp, registrant address and a "
     "revocation flag. Registration is restricted to accounts holding the registrar role. Verification is a "
     "read-only function and therefore costs no gas.")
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

heading2("5.8 User Interface Design")
body("The dashboard has four primary pages. The Enrol page allows the user to select a trained model, view "
     "its reference-set summary, compute the fingerprint and register it on-chain. The Verify page accepts "
     "a descriptor upload, shows validation results, and displays the decision with agreement and "
     "divergence scores. The History page lists previous runs with filters for decision and date, and "
     "allows the user to open a run. The Report page shows the evidence for a run and offers JSON, CSV and "
     "PDF downloads. A small status strip shows whether the Hardhat node is reachable and which contract "
     "address is active.")
body("The interface uses colour consistently: green for unchanged or authorised, amber for drift requiring "
     "review, and red for tampered or unauthorised. Each decision is accompanied by a short reason code and "
     "a link to the transaction on the local explorer, so a reviewer can move from the summary to the raw "
     "evidence without ambiguity.")
page_break()

# ================================================================== CHAPTER 6
heading1("6", "SYSTEM IMPLEMENTATION")
body("This chapter describes the implementation of ModelSentinel. It lists the modules, explains the "
     "responsibility and internal working of each, and shows the key algorithms and code fragments. The "
     "implementation follows the design in Chapter 5 and uses the tools specified in Chapter 4.")

heading2("6.1 List of Modules")
body("The system is divided into seven modules. The first six correspond to the functional decomposition "
     "used throughout the design; the reporting module is shown separately because it is the main "
     "audit-facing output. Table 6.1 lists the modules and their responsibilities.")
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
    caption="Table 6.1: List of Modules",
    widths=[2.3, 3.9],
    font_size=9.5,
)
add_figure("fig_modules.png", "Fig. 6.1.1: Module Interaction Diagram", width=6.0)

heading2("6.2 Flask Dashboard Module")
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

heading2("6.3 Machine Learning Pipeline Module")
body("The pipeline module prepares data, trains baseline and candidate models, and produces reference "
     "predictions. The prototype uses a tabular dataset with 4,000 samples, 20 numerical features and four "
     "classes. The data is split into 70 percent training, 15 percent validation and 15 percent test. A "
     "stratified sample of 500 test inputs is frozen as the reference set. The preprocessing pipeline "
     "performs median imputation and standard scaling; both steps are fitted on the training split only and "
     "serialized with the model.")
body("Three classifiers are supported: RandomForestClassifier with 200 trees, LogisticRegression with "
     "multinomial loss, and GradientBoostingClassifier. The baseline is a random forest with a fixed random "
     "seed. Candidate models can be produced by retraining with a different seed, a different "
     "hyperparameter set, a subset of features, or a perturbed label set, which allows the scenario tests in "
     "Chapter 7 to be reproduced. The pipeline exposes a single function that returns, for a model and a "
     "reference set, a list of records containing the predicted label and the probability vector. This "
     "record list is the only input to the fingerprint engine, which keeps the two modules loosely coupled.")
body("All preprocessing artefacts and the reference manifest are versioned. The manifest records the "
     "dataset hash, the split seed, the reference indices, the class order and the preprocessing version. "
     "Its SHA-256 hash is passed to the fingerprint engine and stored on-chain, so a verifier can confirm "
     "that the same reference set was used. Without this binding, an attacker could craft a reference set "
     "on which a malicious model and the baseline happen to agree.")

heading2("6.4 Fingerprint Engine Module")
body("The fingerprint engine is small but central. It receives the reference prediction records, builds a "
     "payload that includes the manifest hash and the record list, canonicalises the payload and computes "
     "the SHA-256 digest. Canonicalisation uses sorted keys, fixed separators, UTF-8 encoding and a fixed "
     "rounding rule. The engine also computes a descriptor hash over the entire submitted descriptor, which "
     "is used for audit linkage and replay detection.")
body("The core routine is shown below. The function returns both the fingerprint and the canonical byte "
     "length, which is useful when diagnosing unexpected differences between two runs.")
code_block('''import hashlib, json

def behavioural_fingerprint(records, manifest_hash):
    payload = {
        "manifest_hash": manifest_hash,
        "n": len(records),
        "predictions": records,
    }
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest(), len(canonical)''')
body("Each record is a dictionary with a label and a list of rounded probabilities, for example "
     "{\"label\": 2, \"p\": [0.021344, 0.104872, 0.851003, 0.022781]}. Rounding to six decimals was chosen "
     "after observing that repeated inference on the same machine produced differences below 1e-9, while "
     "meaningful model changes produced differences above 1e-3. The rounding rule is part of the fingerprint "
     "contract and must not be changed without re-registering baselines.")
body("The engine is deliberately stateless. It does not read the database or the blockchain, which makes it "
     "easy to test and to reuse in a batch job. The caller is responsible for supplying the correct "
     "manifest hash and for persisting the result.")

heading2("6.5 Comparison and Anomaly Detection Module")
body("The comparison module receives the baseline fingerprint, the candidate fingerprint and the two "
     "reference prediction lists. If the fingerprints are equal, the candidate is reported as unchanged "
     "without further computation. Otherwise the module calculates two complementary scores over the N "
     "reference inputs: label agreement and mean total-variation divergence.")
body("Label agreement is the fraction of inputs for which the baseline and candidate predict the same "
     "class: A = (1/N) * sum(1[argmax p_i == argmax q_i]). It is intuitive and robust, but it ignores "
     "changes in confidence. Divergence is the mean total-variation distance between the two probability "
     "vectors: D = (1/N) * sum(0.5 * ||p_i - q_i||_1). It captures changes in confidence even when the "
     "predicted label is unchanged. Reporting both prevents a candidate from hiding a confidence "
     "manipulation behind stable labels.")
body("The decision rule uses a high agreement threshold and a low divergence threshold for automatic "
     "authorisation, a middle band for review, and a low band for tampering. In the prototype the "
     "authorisation threshold is 95 percent agreement with divergence at most 0.05, and the review band is "
     "80 to 95 percent agreement. These values are configuration parameters stored with each run, so a "
     "decision can always be reproduced. The rule is summarised below.")
code_block('''if candidate_fp == baseline_fp:
    decision = "UNCHANGED"
elif agreement >= 0.95 and divergence <= 0.05:
    decision = "AUTHORIZED_UPDATE"
elif agreement >= 0.80:
    decision = "BEHAVIOURAL_DRIFT"
else:
    decision = "TAMPERED_OR_UNAUTHORIZED"''')
body("The module returns a structured result containing the decision, both scores, the number of "
     "disagreeing inputs, the indices of the most divergent inputs and a reason code. The indices are "
     "useful for investigation because they show which kinds of inputs the candidate handles differently. "
     "The result is passed to the audit and reporting modules without modification, so the report always "
     "reflects the exact values used for the decision.")

heading2("6.6 Smart Contract Module")
body("The registry contract is written in Solidity 0.8.20 and compiled with Hardhat. The core structure and "
     "registration function are shown below. The contract uses a role modifier rather than OpenZeppelin "
     "access control to keep the dependency surface small, and it emits an event for every state change.")
code_block('''// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract ModelFingerprintRegistry {
    struct ModelRecord {
        string  modelId;
        string  version;
        bytes32 fingerprint;
        bytes32 manifestHash;
        uint64  timestamp;
        address registrant;
        bool    revoked;
    }

    address public registrar;
    uint256 public totalModels;
    mapping(bytes32 => ModelRecord) private records;
    mapping(string => bytes32[]) private versions;

    event ModelRegistered(bytes32 indexed fingerprint, string modelId, string version);
    event ModelRevoked(bytes32 indexed fingerprint);

    modifier onlyRegistrar() {
        require(msg.sender == registrar, "not authorised");
        _;
    }

    function registerModel(bytes32 fp, string calldata modelId, string calldata version,
                           bytes32 manifestHash) external onlyRegistrar {
        require(records[fp].timestamp == 0, "already registered");
        records[fp] = ModelRecord(modelId, version, fp, manifestHash,
                                  uint64(block.timestamp), msg.sender, false);
        versions[modelId].push(fp);
        totalModels += 1;
        emit ModelRegistered(fp, modelId, version);
    }
}''')
body("Deployment is performed by a Hardhat script that deploys the contract, reads the first signer as the "
     "registrar and writes the address and ABI to a JSON file consumed by Web3.py. The Python client wraps "
     "registration and verification in small functions, waits for the transaction receipt and stores the "
     "transaction hash and block number. In the tested environment, registration consumed approximately "
     "142,000 gas on the local chain, and verification was a read-only call with no gas cost.")
body("The contract intentionally does not store the reference predictions, the comparison scores or free-text "
     "notes. On a public chain such data would be expensive and would leak behavioural information. The "
     "on-chain record is therefore a compact commitment: it proves that a particular fingerprint and "
     "manifest were registered by an authorised account at a particular time. The detailed evidence lives "
     "in the audit database and is linked to the on-chain record by the fingerprint and transaction hash.")

heading2("6.7 Audit Database Module")
body("The audit module uses SQLite with the schema described in Section 5.6. Every operation that changes "
     "state is written in a single transaction: the run row, the evidence row and the report metadata are "
     "committed together or not at all. The evidence payload contains the descriptor hash, both "
     "fingerprints, the scores, the thresholds, the decision, the transaction hash and the block number. "
     "The payload is serialized canonically before hashing, so the same run can be re-verified later.")
body("The hash chain is maintained by a dedicated function that reads the most recent entry hash, computes "
     "the new entry hash and inserts the row. A verification routine recomputes the chain from the first "
     "entry and reports the first index at which the stored and recomputed hashes differ. This provides "
     "local tamper evidence that complements the on-chain record. The database is backed up after each "
     "enrolment, and the backup hash is recorded in the report metadata.")

heading2("6.8 Reporting Module")
body("The reporting module produces three formats from one query. The JSON report contains the complete "
     "evidence object, including both prediction lists, and is intended for machine processing and "
     "archival. The CSV report contains one row per run with the model identifier, version, decision, "
     "agreement, divergence, fingerprint prefix, transaction hash and timestamp, and is intended for "
     "spreadsheet analysis. The PDF report is a formatted document containing a summary page, a metrics "
     "table, the on-chain reference, the hash-chain status and a short explanation of the decision.")
body("All three reports are generated from the same immutable result object, so they cannot disagree. Each "
     "report file is hashed and the hash is stored in the reports table. The PDF is generated with ReportLab "
     "using a simple, readable layout rather than a scanned image, which keeps the file small and the text "
     "searchable. Reports are retained for the lifetime of the audit database and can be regenerated from "
     "the stored evidence if a file is lost.")

heading2("6.9 Deployment and Execution")
body("The prototype is organised into packages for the application, machine learning, fingerprinting, "
     "comparison, blockchain client, database and reporting. The repository includes a requirements file, "
     "a Hardhat project, a database schema script, sample descriptors and a small test suite. The typical "
     "execution sequence is: start the Hardhat node, deploy the contract, initialise the database, train "
     "and enrol the baseline, then start the Flask application and verify candidates through the dashboard.")
body("A candidate descriptor is a JSON document with a strict schema. A shortened example is shown below. "
     "The descriptor declares its version, the model identifier and version, the algorithm, the reference "
     "manifest hash, the number of predictions and the prediction records. Additional metadata such as the "
     "training date and the training data hash is allowed but is not trusted for the decision.")
code_block('''{
  "descriptor_version": "1.0",
  "model_id": "credit-risk",
  "version": "2.1.0",
  "algorithm": "RandomForestClassifier",
  "manifest_hash": "9f2c...b71a",
  "n": 500,
  "predictions": [
    {"label": 2, "p": [0.021344, 0.104872, 0.851003, 0.022781]},
    {"label": 0, "p": [0.913442, 0.051228, 0.020110, 0.015220]}
  ],
  "created_at": "2026-10-18T09:14:22Z"
}''')
body("The deployment remains intentionally local. Hardhat provides deterministic accounts and instant "
     "blocks, which makes demonstration and testing reliable. Moving to a permissioned network would "
     "require changing the RPC endpoint, the account management and the contract address, but not the "
     "application logic or the fingerprint design.")
page_break()

# ================================================================== CHAPTER 7
heading1("7", "TESTING AND RESULTS")
body("This chapter describes how the prototype was tested, presents the functional test cases and the "
     "scenario-based validation, and reports the measured performance. The objective was not only to show "
     "that the code runs, but to show that the decision logic separates legitimate updates from attacks "
     "and that the evidence trail is complete.")

heading2("7.1 Testing Objectives and Environment")
body("Testing pursued four objectives: verify each module against its specification, verify the end-to-end "
     "enrolment and verification workflow, verify behaviour under adversarial scenarios, and measure "
     "practical performance on the target hardware. The test environment is summarised in Table 7.1. The "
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
    caption="Table 7.1: Test Environment",
    widths=[2.1, 4.0],
    font_size=9.5,
)

heading2("7.2 Test Procedures")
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

heading2("7.3 Functional Test Cases")
body("Table 7.2 lists the functional test cases and their results. All cases passed in the final build. The "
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
    caption="Table 7.2: Functional Test Cases",
    widths=[0.55, 1.8, 3.0, 0.75],
    font_size=8.8,
)

heading2("7.4 Scenario-Based Validation")
body("Table 7.3 reports the agreement and divergence scores for the five verification scenarios, and "
     "Figure 7.4.1 shows the agreement scores against the authorisation threshold. The results illustrate "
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
    caption="Table 7.3: Scenario-Based Verification Results",
    widths=[2.0, 1.0, 0.95, 0.95, 1.35],
    font_size=9,
)
body("The gap between the authorised retrain and the tampered model is 23.2 percentage points. This gap is "
     "large enough that the decision is not sensitive to small changes in the threshold. The drift case is "
     "deliberately placed between the two, because a model that has changed moderately may be legitimate "
     "but still deserves human review. The framework does not pretend that every case is binary; it "
     "provides a graded signal and records the evidence needed for a reviewer to decide.")
add_figure("fig_results.png", "Fig. 7.4.1: Behavioural Agreement Scores for Verification Scenarios", width=5.8)
body("A second observation concerns the divergence score. In the authorised retrain, label agreement is high "
     "and divergence is low, which is the expected signature of a model that has learned a slightly "
     "different but compatible decision boundary. In the tampered model, divergence rises faster than "
     "agreement falls, because the model becomes less confident on inputs it used to classify correctly. "
     "Reporting both metrics therefore gives the reviewer a richer picture than either metric alone.")

heading2("7.5 Performance Results")
body("Table 7.4 reports the measured time for the main operations on the target laptop. Fingerprint "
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
    caption="Table 7.4: Measured Performance of the Prototype",
    widths=[2.5, 1.3, 2.9],
    font_size=9.5,
)
body("The end-to-end verification path, excluding the on-chain write, completes in about 0.9 seconds for a "
     "500-input reference set. This is fast enough to run on every release and, if desired, periodically in "
     "production. The cost is dominated by model inference, so the reference set size is the main tuning "
     "parameter. A smaller set reduces cost but weakens sensitivity; a larger set improves sensitivity but "
     "increases verification time linearly.")

heading2("7.6 Security Analysis and Discussion")
body("The prototype was reviewed against the threats it is intended to address. The main strengths are "
     "behaviour-level identity, immutable anchoring, safe candidate handling and a complete evidence trail. "
     "Several residual risks remain and are stated explicitly rather than hidden.")
heading3("7.6.1 Descriptor Integrity")
body("Verification trusts the predictions in the descriptor. If an attacker can forge a descriptor that "
     "contains the baseline predictions while deploying a different model, the check will pass. The "
     "prototype mitigates this by binding the descriptor to a manifest hash, requiring the descriptor to be "
     "produced by the trusted export path, and recording the descriptor hash. In a production deployment the "
     "descriptor should also be signed by the exporting service and transmitted over an authenticated "
     "channel. This is the most important assumption of the design and is discussed again in Chapter 8.")
heading3("7.6.2 Replay and Rollback")
body("An attacker might replay an old, valid descriptor for a model that is no longer approved. The "
     "registry stores the version history, and each run records the descriptor hash and timestamp. A "
     "verification policy can therefore reject descriptors older than the latest authorised version or "
     "require a nonce. The prototype records the information needed for this check but leaves the policy "
     "configurable.")
heading3("7.6.3 Ledger and Database Tampering")
body("The smart contract is append-only and restricted to the registrar role, so an attacker who "
     "compromises the database cannot rewrite the on-chain fingerprint. Conversely, an attacker who "
     "compromises the registrar key can register a malicious fingerprint. The prototype uses a local "
     "development account for convenience; a production deployment should use a multi-signature or hardware "
     "wallet and a timelock for sensitive registrations.")
heading3("7.6.4 Reference Set Confidentiality")
body("The reference set is a shared secret. If an attacker knows it, they can attempt to optimize a "
     "malicious model to match the baseline on those inputs while behaving differently elsewhere. The "
     "prototype stores the reference set locally and exposes only its hash. A production system should "
     "protect the set with access control and consider a rotating or private reference set. This is a "
     "fundamental limitation of any fixed-query fingerprint and is discussed in Chapter 8.")
heading3("7.6.5 False Positives and Threshold Choice")
body("A legitimate retrain with a large distribution shift can fall below the authorisation threshold and be "
     "flagged. The review band is designed for this case: it does not automatically declare tampering, but "
     "routes the candidate to a human. The threshold should be calibrated on the organisation's own models "
     "and release history. The prototype exposes the thresholds as configuration and stores them with each "
     "run, so a decision can be audited and re-evaluated later.")
body("Overall, the scenario results and the security review show that ModelSentinel meets its objective: it "
     "provides a practical, explainable and tamper-evident check of whether a deployed model is "
     "behaviourally the model that was approved. The limitations are real but bounded, and each has a clear "
     "mitigation path.")
page_break()

# ================================================================== CHAPTER 8
heading1("8", "CONCLUSION AND FUTURE ENHANCEMENT")

heading2("8.1 Conclusion")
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
     "as the descriptor that carries the predictions and the secrecy of the reference set. These are not "
     "reasons to abandon the approach; they are requirements for a production deployment, and they point "
     "directly to the future work described below. Within its stated scope, ModelSentinel provides a "
     "coherent, reproducible and auditable answer to the question of whether a deployed model is still the "
     "model that was approved.")

heading2("8.2 Limitations")
bullets([
    "The descriptor is trusted to contain the true predictions of the candidate model; descriptor signing is not yet enforced.",
    "The reference set is fixed and shared; an adaptive attacker who knows it may attempt to overfit to it.",
    "The prototype supports tabular scikit-learn classifiers and a local, single-registrar blockchain.",
    "Thresholds are calibrated on the prototype dataset and must be re-tuned for other domains.",
    "The audit database and blockchain are hosted on one machine, so a full disaster-recovery deployment has not been tested.",
])

heading2("8.3 Future Enhancements")
bullets([
    "Sign descriptors with the exporting service and verify signatures before comparison.",
    "Support deep learning models and larger reference sets with batched, GPU-accelerated inference.",
    "Deploy the registry on a permissioned multi-party network with multi-signature registration and timelocks.",
    "Add a rotating or private reference set and study its robustness against adaptive attackers.",
    "Integrate with model registries such as MLflow and with CI/CD pipelines for automatic release gating.",
    "Add role-based access control, SSO and per-tenant isolation to the dashboard.",
    "Introduce calibrated confidence estimates and automatic threshold tuning based on release history.",
    "Add a local block explorer view and signed, verifiable report bundles for external auditors.",
    "Study compressed fingerprints and approximate matching to reduce the cost of very large reference sets.",
])
page_break()

# ================================================================== REFERENCES
body("REFERENCES", indent=False, align="center", size=14, bold=True, after=16)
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
# Section 1 (front matter): Roman numerals. Section 2 (body): Arabic, restart at 1.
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
