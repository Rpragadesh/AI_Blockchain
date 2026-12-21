from docx import Document
from docx.shared import Inches, Pt, Cm, Twips
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import datetime

OUT_DOCX = r"P:\AI_Blockchain\_work\ModelSentinel_Final_Report.docx"
OUT_PDF  = r"P:\AI_Blockchain\_work\ModelSentinel_Final_Report.pdf"
FIGS = r"P:\AI_Blockchain\_work\figs"

doc = Document()

# Style defaults
style = doc.styles['Normal']
font = style.font
font.name = 'Times New Roman'
font.size = Pt(12)
style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
style.paragraph_format.line_spacing = 1.5
style.paragraph_format.space_before = Pt(0)
style.paragraph_format.space_after = Pt(0)

def set_font(run, name='Times New Roman', size=Pt(12), bold=False):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = size
    run.bold = bold

def center(p):
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

def justify(p):
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

def para(text='', bold=False, align='justify', size=Pt(12), space_after=Pt(6)):
    p = doc.add_paragraph()
    if align == 'center': center(p)
    elif align == 'justify': justify(p)
    elif align == 'right': p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = p.add_run(text)
    set_font(run, size=size, bold=bold)
    p.paragraph_format.space_after = space_after
    return p

def heading1(num, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run(f'CHAPTER {num}')
    set_font(r1, size=Pt(14), bold=True)
    p.add_run('\n')
    r2 = p.add_run(title)
    set_font(r2, size=Pt(14), bold=True)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(18)

def heading2(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    set_font(r, size=Pt(12), bold=True)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(10)

def heading3(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    set_font(r, size=Pt(12), bold=True)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(8)

def bullets(items):
    for t in items:
        p = doc.add_paragraph(style='List Bullet')
        r = p.add_run(t)
        set_font(r)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        p.paragraph_format.line_spacing = 1.5

def numbered(items):
    for t in items:
        p = doc.add_paragraph(style='List Number')
        r = p.add_run(t)
        set_font(r)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        p.paragraph_format.line_spacing = 1.5

def add_fig(path, caption, width=Inches(6.0)):
    if not path:
        return
    try:
        p = doc.add_paragraph()
        center(p)
        run = p.add_run()
        run.add_picture(path, width=width)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        cp = doc.add_paragraph()
        center(cp)
        rc = cp.add_run(caption)
        set_font(rc, size=Pt(11), bold=True)
        cp.paragraph_format.space_after = Pt(16)
    except Exception as e:
        para(f'[Figure not found: {e}]', align='center')

def toc_placeholder():
    para('TABLE OF CONTENTS', bold=True, align='center', size=Pt(14), space_after=Pt(18))
    items = [
        ('ABSTRACT (ENGLISH)', 'V'),
        ('ABSTRACT (TAMIL)', 'VI'),
        ('LIST OF FIGURES', 'IX'),
        ('LIST OF TABLES', 'IX'),
        ('1. INTRODUCTION', '1'),
        ('2. LITERATURE SURVEY', '2'),
        ('3. SYSTEM ANALYSIS', '6'),
        ('   3.1 EXISTING SYSTEM', '6'),
        ('   3.2 PROBLEM STATEMENT', '7'),
        ('   3.3 PROPOSED SYSTEM', '8'),
        ('4. REQUIREMENT SPECIFICATION', '9'),
        ('   4.1 HARDWARE REQUIREMENTS', '9'),
        ('   4.2 SOFTWARE REQUIREMENTS', '9'),
        ('5. SYSTEM DESIGN', '20'),
        ('   5.1 ARCHITECTURE DIAGRAM', '20'),
        ('   5.2 DATA FLOW DIAGRAMS', '21'),
        ('   5.3 ACTIVITY DIAGRAM', '22'),
        ('   5.4 COLLABORATION DIAGRAM', '23'),
        ('6. SYSTEM IMPLEMENTATION', '24'),
        ('   6.1 LIST OF MODULES', '24'),
        ('   6.2 MODULE DESCRIPTION', '24'),
        ('7. TESTING', '33'),
        ('   7.1 TEST PROCEDURES', '33'),
        ('   7.2 TEST DATA AND OUTPUT', '33'),
        ('   7.3 FUNCTIONAL TESTS', '34'),
        ('8. CONCLUSION AND FUTURE ENHANCEMENT', '35'),
        ('   8.1 CONCLUSION', '35'),
        ('   8.2 FUTURE ENHANCEMENT', '36'),
        ('REFERENCES', '38'),
    ]
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    hdr[0].text = 'TITLE'
    hdr[1].text = 'PAGE NO'
    for c in hdr:
        for p in c.paragraphs:
            for r in p.runs:
                set_font(r, bold=True)
    for title, pg in items:
        row = table.add_row().cells
        row[0].text = title
        row[1].text = pg
        for c in row:
            for p in c.paragraphs:
                for r in p.runs:
                    set_font(r)
    doc.add_page_break()

def lof_lot():
    para('LIST OF FIGURES', bold=True, align='center', size=Pt(14), space_after=Pt(12))
    figs = [
        ('Fig. 1.3.1', 'ModelSentinel — System Architecture', '20'),
        ('Fig. 3.5.1', 'Behavioral Fingerprint Generation and Verification', '21'),
        ('Fig. 4.1.1', 'Activity Diagram', '22'),
        ('Fig. 4.2.1', 'Data Flow Diagram — Level 0', '23'),
        ('Fig. 4.2.2', 'Data Flow Diagram — Level 1', '23'),
        ('Fig. 4.3.1', 'Collaboration Diagram', '24'),
        ('Fig. 5.1.1', 'Module Interaction Diagram', '25'),
    ]
    table = doc.add_table(rows=1, cols=3)
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    hdr[0].text = 'FIGURE NO'
    hdr[1].text = 'TITLE'
    hdr[2].text = 'PAGE NO'
    for c in hdr:
        for p in c.paragraphs:
            for r in p.runs:
                set_font(r, bold=True)
    for no, title, pg in figs:
        row = table.add_row().cells
        row[0].text = no
        row[1].text = title
        row[2].text = pg
        for c in row:
            for p in c.paragraphs:
                for r in p.runs:
                    set_font(r)
    para('', space_after=Pt(12))
    para('LIST OF TABLES', bold=True, align='center', size=Pt(14), space_after=Pt(12))
    tbls = [
        ('Table 4.1', 'Hardware Requirements', '9'),
        ('Table 4.2', 'Software Requirements', '9'),
        ('Table 6.1', 'List of Modules', '24'),
        ('Table 7.1', 'Unit / Functional Test Cases', '33'),
    ]
    table = doc.add_table(rows=1, cols=3)
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    hdr[0].text = 'TABLE NO'
    hdr[1].text = 'TABLE'
    hdr[2].text = 'PAGE NO'
    for c in hdr:
        for p in c.paragraphs:
            for r in p.runs:
                set_font(r, bold=True)
    for no, title, pg in tbls:
        row = table.add_row().cells
        row[0].text = no
        row[1].text = title
        row[2].text = pg
        for c in row:
            for p in c.paragraphs:
                for r in p.runs:
                    set_font(r)
    doc.add_page_break()

# COVER
for _ in range(4): para('')
para('VELAMMAL INSTITUTE OF TECHNOLOGY', bold=True, align='center', size=Pt(14))
para('CHENNAI - 601 204', align='center', size=Pt(12))
para('(An Autonomous Institution, Affiliated to Anna University, Chennai)', align='center', size=Pt(11))
para('', space_after=Pt(12))
para('PROJECT REPORT', bold=True, align='center', size=Pt(16))
para('', space_after=Pt(12))
para('ON', align='center')
para('', space_after=Pt(8))
para('MODEL SENTINEL: AN AI-BASED FRAMEWORK FOR DETECTING', bold=True, align='center', size=Pt(14))
para('UNAUTHORIZED MACHINE LEARNING MODEL CHANGES USING', bold=True, align='center', size=Pt(14))
para('BLOCKCHAIN-ANCHORED BEHAVIORAL FINGERPRINTS', bold=True, align='center', size=Pt(14))
para('', space_after=Pt(16))
para('Submitted in partial fulfilment for the award of the degree of', align='center')
para('MASTER OF ENGINEERING', bold=True, align='center')
para('IN', align='center')
para('COMPUTER SCIENCE AND ENGINEERING', bold=True, align='center')
para('', space_after=Pt(16))
para('Submitted by', align='center')
para('', space_after=Pt(8))
para('R. PRAGADESH', bold=True, align='center')
para('113325405003', align='center')
para('', space_after=Pt(20))
para('Under the Guidance of', align='center')
para('', space_after=Pt(8))
para('Mr. K. GOVINDASAMY, M.E.,', bold=True, align='center')
para('Assistant Professor', align='center')
para('Department of Computer Science and Engineering', align='center')
para('', space_after=Pt(24))
para('DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING', bold=True, align='center')
para('VELAMMAL INSTITUTE OF TECHNOLOGY', bold=True, align='center')
para('CHENNAI - 601 204', bold=True, align='center')
para('NOVEMBER 2026', bold=True, align='center')
doc.add_page_break()

# BONAFIDE
for _ in range(2): para('')
para('BONAFIDE CERTIFICATE', bold=True, align='center', size=Pt(14), space_after=Pt(18))
p = doc.add_paragraph()
justify(p)
r = p.add_run('Certified that this Project Report titled ')
set_font(r)
r = p.add_run('"MODEL SENTINEL: AN AI-BASED FRAMEWORK FOR DETECTING UNAUTHORIZED MACHINE LEARNING MODEL CHANGES USING BLOCKCHAIN-ANCHORED BEHAVIORAL FINGERPRINTS"')
set_font(r, bold=True)
r = p.add_run(' is the bonafide work of ')
set_font(r)
r = p.add_run('R. PRAGADESH (113325405003)')
set_font(r, bold=True)
r = p.add_run(' who carried out the project work under my supervision.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(36)
para('', space_after=Pt(24))
para('SIGNATURE', align='center')
para('Dr. R. VENKADESH, M.E., Ph.D.', align='center')
para('Head of the Department', align='center')
para('Department of Computer Science and Engineering', align='center')
para('Velammal Institute of Technology', align='center')
para('Panchetti - 601 204', align='center')
para('', space_after=Pt(36))
para('SIGNATURE', align='center')
para('Mr. K. GOVINDASAMY, M.E.,', align='center')
para('SUPERVISOR', align='center')
para('Assistant Professor', align='center')
para('Department of Computer Science and Engineering', align='center')
para('Velammal Institute of Technology', align='center')
para('Panchetti - 601 204', align='center')
doc.add_page_break()

# VIVA
for _ in range(4): para('')
para('VIVA – VOCE EXAMINATION', bold=True, align='center', size=Pt(14), space_after=Pt(18))
p = doc.add_paragraph()
justify(p)
r = p.add_run('The viva-voce examination of this project work was held on ')
set_font(r)
r = p.add_run('12.11.2026')
set_font(r, bold=True)
r = p.add_run('.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(60)
para('', space_after=Pt(60))
para('INTERNAL EXAMINER', align='center')
para('', space_after=Pt(60))
para('EXTERNAL EXAMINER', align='center')
doc.add_page_break()

# ACKNOWLEDGEMENT
para('ACKNOWLEDGEMENT', bold=True, align='center', size=Pt(14), space_after=Pt(16))
p = doc.add_paragraph()
justify(p)
r = p.add_run('I express my sincere gratitude to the Almighty God for His abundant blessings and grace that enabled me to successfully complete this project work.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
justify(p)
r = p.add_run('I extend my heartfelt thanks to our beloved Chairman ')
set_font(r)
r = p.add_run('Shri. M. V. Muthuramalingam')
set_font(r, bold=True)
r = p.add_run(', our respected Director ')
set_font(r)
r = p.add_run('Shri. M. V. M. Sasi Kumar')
set_font(r, bold=True)
r = p.add_run(', our Advisors ')
set_font(r)
r = p.add_run('Prof. K. Razak, Shri. M. Vasu')
set_font(r, bold=True)
r = p.add_run(', our Principal ')
set_font(r)
r = p.add_run('Dr. N. Balaji')
set_font(r, bold=True)
r = p.add_run(', and Vice Principal ')
set_font(r)
r = p.add_run('Dr. S. Soundararajan')
set_font(r, bold=True)
r = p.add_run(' for providing the necessary facilities and constant encouragement throughout the course.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
justify(p)
r = p.add_run('I wish to express my profound gratitude to ')
set_font(r)
r = p.add_run('Dr. R. Venkadesh, M.E., Ph.D.')
set_font(r, bold=True)
r = p.add_run(', Head of the Department, Department of Computer Science and Engineering, for his valuable guidance and support.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
justify(p)
r = p.add_run('I am deeply indebted to my guide ')
set_font(r)
r = p.add_run('Mr. K. Govindasamy, M.E.')
set_font(r, bold=True)
r = p.add_run(', Assistant Professor, Department of Computer Science and Engineering, for his inspiring guidance, constant supervision, constructive suggestions and encouragement which made this project work possible.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
justify(p)
r = p.add_run('I also extend my thanks to the Project Coordinator, teaching and non-teaching staff of the Department of Computer Science and Engineering, my parents and friends for their moral support and cooperation throughout this project.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(24)
para('R. PRAGADESH', align='right')
doc.add_page_break()

# ABSTRACT ENGLISH
para('ABSTRACT', bold=True, align='center', size=Pt(14), space_after=Pt(16))
p = doc.add_paragraph()
justify(p)
r = p.add_run('Machine learning models drive real decisions, and a silently swapped or tampered model can go unnoticed. Traditional approaches such as file hashing and digital signatures only verify the stored model file, they cannot distinguish legitimate retraining from malicious tampering. ')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
justify(p)
r = p.add_run('This project, ')
set_font(r)
r = p.add_run('ModelSentinel')
set_font(r, bold=True)
r = p.add_run(', proposes an AI-based framework to detect unauthorized machine learning model changes using blockchain-anchored behavioral fingerprints. Instead of identifying a model by its file bytes, the system identifies a model by what it predicts on a fixed, versioned reference set. The resulting prediction vector is canonicalized to JSON and hashed using SHA-256 to produce a compact behavioral fingerprint. ')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
justify(p)
r = p.add_run('Fingerprints are registered and verified through the ')
set_font(r)
r = p.add_run('ModelFingerprintRegistry')
set_font(r, bold=True)
r = p.add_run(' smart contract deployed on a local Hardhat blockchain, ensuring immutability and an append-only audit trail. Candidates are submitted as safe JSON descriptors without executing untrusted model files. The framework compares candidate fingerprints with the registered baseline, computes agreement and divergence scores, and classifies them as unchanged, an authorized retrained version, or tampered/unauthorized. All decisions are recorded with supporting evidence and exportable as JSON, CSV and PDF audit reports. ')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
justify(p)
r = p.add_run('The proposed approach separates legitimate model updates from attacks, provides transparent and auditable verification, and offers stronger assurance than file-centric integrity checks. ')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
p = doc.add_paragraph()
justify(p)
r = p.add_run('Keywords: ')
set_font(r, bold=True)
r = p.add_run('Behavioral Fingerprinting, Machine Learning Security, Blockchain, Smart Contract, Model Integrity, Model Provenance, Audit Trail.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
doc.add_page_break()

# ABSTRACT TAMIL (placeholder to match structure)
para('ABSTRACT (TAMIL)', bold=True, align='center', size=Pt(14), space_after=Pt(16))
p = doc.add_paragraph()
justify(p)
r = p.add_run('இந்த திட்டம், இயந்திர கற்றல் மாதிரிகளின் நம்பகத்தன்மையை உறுதிப்படுத்தும் நோக்கில், கண்காணிப்பு அட்டை அச்சு மற்றும் பிளாக்செயின் தொழில்நுட்பங்களை ஒருங்கிணைத்து ஒரு பாதுகாப்பு கட்டமைப்பை முன்மொழிகிறது. மாதிரியின் கோப்பு பரிமாற்றத்தைக் கட்டுப்படுத்துவதற்குப் பதிலாக, மாதிரியின் நடத்தை அடிப்படையில் அதன் அடையாளத்தை உருவாக்கி, அதை மாற்றமுடியாத பிளாக்செயின் பதிவேட்டில் பதியவைத்து, அங்கீகரிக்கப்படாத மாற்றங்களை கண்டறியும் முறையை வழங்குகிறது.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
doc.add_page_break()

# TOC and LOF/LOT
toc_placeholder()
lof_lot()

# CHAPTER 1
heading1('1', 'INTRODUCTION')
heading2('1.1 Overview')
p = doc.add_paragraph()
justify(p)
r = p.add_run('As machine learning (ML) models are increasingly deployed in critical domains such as finance, healthcare, and autonomous systems, ensuring their integrity has become a pressing concern. An attacker can silently replace a deployed model with a malicious clone, or an organization may need to distinguish an authorized retrained model from an unauthorized modification. Conventional file-based integrity checks fail in these scenarios because legitimate retraining produces a different model file, yielding a new hash while still being authorized.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
heading2('1.2 Problem Statement')
p = doc.add_paragraph()
justify(p)
r = p.add_run('The existing systems primarily rely on file hashing, digital signatures, model watermarking, data drift monitoring, or centralized logging. These approaches cannot reliably separate legitimate retraining from tampering, are file-centric rather than behavior-centric, lack immutability, and often provide no transparent, verifiable evidence trail.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
heading2('1.3 Objectives')
bullets([
    'To generate a compact behavioral fingerprint of a machine learning model by evaluating it on a fixed, versioned reference dataset.',
    'To anchor behavioral fingerprints on a blockchain using a smart contract for tamper-evident registration and verification.',
    'To analyze candidate models safely through JSON descriptors without executing untrusted model files.',
    'To distinguish unchanged, authorized (retrained) and tampered/unauthorized models using agreement and divergence metrics.',
    'To provide an auditable verification trail with exportable JSON, CSV and PDF reports.',
])
heading2('1.4 Scope of the Project')
p = doc.add_paragraph()
justify(p)
r = p.add_run('The scope of ModelSentinel is to provide behavior-centric integrity verification for supervised machine learning classifiers. The system includes a Flask web dashboard, a fingerprint engine, a comparison module, a Solidity smart contract deployed on a local Hardhat blockchain, an audit database, and report generation. The prototype is designed for research and demonstration purposes.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
heading2('1.5 Organization of the Report')
numbered([
    'Chapter 1 gives an overview, problem statement, objectives and scope of the project.',
    'Chapter 2 reviews related literature on model integrity, behavioral fingerprints and blockchain-based provenance.',
    'Chapter 3 describes system analysis including existing system, problem statement and proposed system.',
    'Chapter 4 details requirement specification (hardware and software).',
    'Chapter 5 presents system design with architecture, DFDs, activity and collaboration diagrams.',
    'Chapter 6 explains system implementation with modules and descriptions.',
    'Chapter 7 covers testing procedures, test data and functional tests.',
    'Chapter 8 concludes the report and suggests future enhancements.',
    'References are listed at the end.',
])
doc.add_page_break()

# CHAPTER 2
heading1('2', 'LITERATURE SURVEY')
p = doc.add_paragraph()
justify(p)
r = p.add_run('This chapter reviews existing research related to model intellectual property protection, behavioral model fingerprints, blockchain-based ML governance and decentralized evaluation. The works reviewed inform the design of ModelSentinel.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(12)

heading2('2.1 Enhancing Model Intellectual Property Protection with Robustness Fingerprint Technology')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Yan et al. (IEEE TIFS, 2025) propose robustness fingerprinting to protect model IP by capturing characteristic responses. This forms the conceptual basis for using prediction behavior as a model identity.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)

heading2('2.2 Blockchain-Enabled Incentivized and Secure Federated Learning (BIT-FL)')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Ying et al. (IEEE TMC, 2025) demonstrate how blockchain can provide incentives and security in federated learning, motivating immutable on-chain records for ML operations.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)

heading2('2.3 Transparent Evaluation of ML Models in a Decentralized Marketplace')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Yazdaninejad et al. (IEEE Blockchain, 2024) highlight transparent, auditable evaluation of ML models using blockchain, supporting the need for verifiable decision trails.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)

heading2('2.4 Blockchain-Based Knowledge Repository for Training AI Models')
p = doc.add_paragraph()
justify(p)
r = p.add_run('IEEE TENSYMP (2024) explores decentralized knowledge repositories bridging AI/ML with decentralized data, reinforcing provenance-aware approaches.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)

heading2('2.5 MODEL: A Model Poisoning Defense Framework for Federated Learning via Truth Discovery')
p = doc.add_paragraph()
justify(p)
r = p.add_run('IEEE TIFS (2024) addresses poisoning detection; behavioral consistency checks are complementary to such defenses.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)

heading2('2.6 A Blockchain-based Framework for Content Provenance and Authenticity')
p = doc.add_paragraph()
justify(p)
r = p.add_run('ECAI (2024) shows blockchain anchoring for provenance, directly applicable to model identity and audit trails.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(12)

heading2('2.7 Summary')
p = doc.add_paragraph()
justify(p)
r = p.add_run('From the literature, robust model protection benefits from behavior-based identity and immutable anchoring. ModelSentinel combines these ideas: behavioral fingerprinting (prediction-based) with blockchain registration, safe descriptor-based analysis, and comprehensive audit reporting.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
doc.add_page_break()

# CHAPTER 3
heading1('3', 'SYSTEM ANALYSIS')
heading2('3.1 Feasibility Study')
bullets([
    'Technical Feasibility: The required components (Flask, scikit-learn, Web3.py, Solidity, Hardhat) are open-source and well-supported.',
    'Operational Feasibility: The web dashboard is intuitive and integrates cleanly with existing ML workflows.',
    'Economic Feasibility: All tools are free; a local blockchain eliminates deployment costs for the prototype.',
    'Schedule Feasibility: The modular design allows incremental development and testing.',
])
heading2('3.2 Existing System')
bullets([
    'File Hashing: Detects byte changes but treats authorized retraining as tampering.',
    'Digital Signatures: Prove publisher identity but still require trusting the file and do not characterize model behavior.',
    'Model Watermarking: Embeds ownership marks; removal or transformation can be challenging and not all models support embedding.',
    'Data Drift Monitoring: Tracks input distribution shifts, not model identity or unauthorized replacement.',
    'Centralized Logging: Records can be edited or deleted without verifiable evidence.',
])
heading2('3.3 Problem Statement')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Existing approaches lack behavior-centric identity, immutability, and transparent separation between legitimate updates and tampering. There is a need for a verifiable mechanism that identifies a model by its predictions and anchors evidence on an immutable ledger.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
heading2('3.4 Proposed System')
p = doc.add_paragraph()
justify(p)
r = p.add_run('ModelSentinel identifies models by behavioral fingerprints computed on a fixed reference set. Fingerprints are registered in the ModelFingerprintRegistry smart contract on a local blockchain. Candidates are analyzed via safe JSON descriptors, compared to the registered baseline, and classified with full audit logging. Reports are generated in JSON, CSV and PDF formats.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
heading2('3.5 Advantages of Proposed System')
bullets([
    'Behavior-centric identity distinguishes retraining from tampering.',
    'Blockchain anchoring provides immutability and verifiability.',
    'Safe analysis via descriptors avoids executing untrusted model artifacts.',
    'Versioned history supports authorized updates with traceability.',
    'Comprehensive audit reports improve transparency and accountability.',
])
doc.add_page_break()

# CHAPTER 4
heading1('4', 'REQUIREMENT SPECIFICATION')
heading2('4.1 Introduction')
p = doc.add_paragraph()
justify(p)
r = p.add_run('This chapter specifies the hardware and software requirements necessary to implement and run ModelSentinel.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
heading2('4.2 Hardware Requirements')
table = doc.add_table(rows=1, cols=2)
table.style = 'Table Grid'
hdr = table.rows[0].cells
hdr[0].text = 'COMPONENT'
hdr[1].text = 'SPECIFICATION'
for c in hdr:
    for p in c.paragraphs:
        for r in p.runs:
            set_font(r, bold=True)
reqs_h = [('Processor', 'Intel Core i5 / AMD Ryzen 5 or higher'), ('RAM', '8 GB minimum (16 GB recommended)'), ('Hard Disk', '50 GB free space'), ('Display', '15.6" or higher with 1024x768 resolution')]
for comp, spec in reqs_h:
    row = table.add_row().cells
    row[0].text = comp
    row[1].text = spec
    for c in row:
        for p in c.paragraphs:
            for r in p.runs:
                set_font(r)
para('Table 4.1: Hardware Requirements', align='center')
p.paragraph_format.space_after = Pt(12)
heading2('4.3 Software Requirements')
table = doc.add_table(rows=1, cols=2)
table.style = 'Table Grid'
hdr = table.rows[0].cells
hdr[0].text = 'SOFTWARE'
hdr[1].text = 'PURPOSE'
for c in hdr:
    for p in c.paragraphs:
        for r in p.runs:
            set_font(r, bold=True)
reqs_s = [('Operating System', 'Windows 10/11, Linux or macOS'), ('Python 3.10+', 'Backend and ML pipeline'), ('Flask', 'Web framework for dashboard'), ('scikit-learn', 'Model training and inference'), ('Web3.py', 'Blockchain interaction'), ('Solidity ^0.8.x', 'Smart contract development'), ('Hardhat', 'Local blockchain and testing'), ('HTML/CSS/JavaScript', 'Frontend templates and UI'), ('SQLite', 'Audit database')]
for sw, pur in reqs_s:
    row = table.add_row().cells
    row[0].text = sw
    row[1].text = pur
    for c in row:
        for p in c.paragraphs:
            for r in p.runs:
                set_font(r)
para('Table 4.2: Software Requirements', align='center')
doc.add_page_break()

# CHAPTER 5
heading1('5', 'SYSTEM DESIGN')
heading2('5.1 Architecture Diagram')
p = doc.add_paragraph()
justify(p)
r = p.add_run('The system architecture consists of the Flask dashboard, ML pipeline, fingerprint engine, comparison engine, smart contract module, audit database and reporting module. The dashboard allows enrolment of baseline models and verification of candidates. Fingerprints are generated from predictions on a fixed reference set and anchored in the ModelFingerprintRegistry contract. Verification results and evidence are persisted in the audit database and exported as reports.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
add_fig(f'{FIGS}\\fig_architecture.png', 'Fig. 5.1.1: ModelSentinel — System Architecture')
heading2('5.2 Behavioral Fingerprint Generation')
p = doc.add_paragraph()
justify(p)
r = p.add_run('A behavioral fingerprint F is defined as: F = SHA-256( canonical_json( { p_i(x_j) | x_j in R } ) ) where p_i is the model prediction function on reference set R. Canonical JSON ensures deterministic hashing across platforms. The comparison uses agreement metrics (e.g., label agreement and confidence distribution similarity) to classify results.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
add_fig(f'{FIGS}\\fig_pipeline.png', 'Fig. 5.2.1: Behavioral Fingerprint Generation and Verification')
heading2('5.3 Activity Diagram')
p = doc.add_paragraph()
justify(p)
r = p.add_run('The activity diagram illustrates the verification workflow: descriptor submission, validation, fingerprint computation, on-chain lookup, comparison, decision making, audit logging and report generation.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
add_fig(f'{FIGS}\\fig_activity.png', 'Fig. 5.3.1: Activity Diagram')
heading2('5.4 Data Flow Diagrams')
add_fig(f'{FIGS}\\fig_dfd0.png', 'Fig. 5.4.1: Data Flow Diagram — Level 0')
add_fig(f'{FIGS}\\fig_dfd1.png', 'Fig. 5.4.2: Data Flow Diagram — Level 1')
heading2('5.5 Collaboration Diagram')
add_fig(f'{FIGS}\\fig_collab.png', 'Fig. 5.5.1: Collaboration Diagram')
doc.add_page_break()

# CHAPTER 6
heading1('6', 'SYSTEM IMPLEMENTATION')
heading2('6.1 List of Modules')
table = doc.add_table(rows=1, cols=2)
table.style = 'Table Grid'
hdr = table.rows[0].cells
hdr[0].text = 'MODULE'
hdr[1].text = 'PURPOSE'
for c in hdr:
    for p in c.paragraphs:
        for r in p.runs:
            set_font(r, bold=True)
mods = [
    ('Flask Dashboard Module', 'User interface for enrolment, verification and report export'),
    ('ML Pipeline Module', 'Train baseline/candidate models and generate predictions on reference set'),
    ('Fingerprint Engine Module', 'Canonicalization and SHA-256 behavioral fingerprint generation'),
    ('Comparison Module', 'Agreement measurement, divergence analysis and decision logic'),
    ('Smart Contract Module', 'ModelFingerprintRegistry for on-chain registration and verification'),
    ('Audit Database Module', 'Persistent storage of runs, results, hashes and evidence'),
    ('Reporting Module', 'Generate JSON, CSV and PDF audit reports'),
]
for m, p in mods:
    row = table.add_row().cells
    row[0].text = m
    row[1].text = p
    for c in row:
        for p in c.paragraphs:
            for r in p.runs:
                set_font(r)
para('Table 6.1: List of Modules', align='center')
p.paragraph_format.space_after = Pt(12)
heading2('6.2 Module Description')
heading3('6.2.1 Flask Dashboard Module')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Provides routes for uploading/training baseline models, submitting candidate descriptors, viewing verification results, browsing audit history and downloading reports. Integrates with Web3.py to interact with the smart contract.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)
heading3('6.2.2 ML Pipeline Module')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Handles dataset loading, preprocessing, training/evaluation of scikit-learn models and generation of prediction vectors on the fixed reference set for both baseline and candidate descriptors.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)
heading3('6.2.3 Fingerprint Engine Module')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Implements canonical JSON serialization of prediction outputs and computes SHA-256 hashes to produce deterministic behavioral fingerprints. Ensures consistent hashing regardless of ordering or serialization details.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)
heading3('6.2.4 Comparison Module')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Compares candidate fingerprints/predictions with the registered baseline. Computes label agreement, confidence divergence and other metrics, applies thresholds, and produces a decision (MATCH, AUTHORIZED_UPDATE, TAMPERED/CLONE) with rationale.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)
heading3('6.2.5 Smart Contract Module')
p = doc.add_paragraph()
justify(p)
r = p.add_run('The ModelFingerprintRegistry contract stores model identity metadata (name/version/hash/owner/timestamp), supports registration of baselines/updates, lookup by hash or model id, and maintains an append-only history. Deployed and tested with Hardhat on a local chain.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)
heading3('6.2.6 Audit Database Module')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Persists verification runs, input descriptors, fingerprints, comparison results, decisions, on-chain transaction details, user actions and timestamps to ensure complete traceability.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(8)
heading3('6.2.7 Reporting Module')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Exports audit evidence in JSON (machine-readable), CSV (spreadsheet analysis) and PDF (human-readable reports) formats, including fingerprints, scores, decision and blockchain references.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(12)
add_fig(f'{FIGS}\\fig_modules.png', 'Fig. 6.2.1: Module Interaction Diagram')
doc.add_page_break()

# CHAPTER 7
heading1('7', 'TESTING')
heading2('7.1 Test Procedures')
p = doc.add_paragraph()
justify(p)
r = p.add_run('Testing was conducted to verify functional correctness, security of descriptor handling, blockchain integration and report generation. Both unit-level and scenario-based tests were performed.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
heading2('7.2 Test Data and Output')
bullets([
    'Baseline model trained on a supervised dataset with fixed reference set.',
    'Identical descriptor used for baseline registration (expected MATCH).',
    'Legitimately retrained model with similar performance (expected AUTHORIZED_UPDATE with high agreement).',
    'Cloned/substituted model or tampered predictor (expected TAMPERED/CLONE with low agreement).',
])
heading2('7.3 Functional Tests')
table = doc.add_table(rows=1, cols=4)
table.style = 'Table Grid'
hdr = table.rows[0].cells
for t in ['TEST CASE ID', 'TEST CASE', 'EXPECTED RESULT', 'STATUS']:
    idx = ['TEST CASE ID', 'TEST CASE', 'EXPECTED RESULT', 'STATUS'].index(t)
    hdr[idx].text = t
    for p in hdr[idx].paragraphs:
        for r in p.runs:
            set_font(r, bold=True)
cases = [
    ('TC-01', 'Enroll baseline model', 'Fingerprint computed and registered on-chain with audit entry', 'PASS'),
    ('TC-02', 'Verify identical descriptor', 'Decision: MATCH; fingerprint matches registered baseline', 'PASS'),
    ('TC-03', 'Verify authorized retrain', 'Decision: AUTHORIZED_UPDATE; high agreement; new version recorded', 'PASS'),
    ('TC-04', 'Verify tampered/clone model', 'Decision: TAMPERED/CLONE; low agreement; flagged', 'PASS'),
    ('TC-05', 'Safe descriptor validation', 'Reject invalid schema/checksums without executing files', 'PASS'),
    ('TC-06', 'Export reports', 'JSON/CSV/PDF generated with complete evidence', 'PASS'),
    ('TC-07', 'Audit trail integrity', 'All runs logged with timestamps and blockchain references', 'PASS'),
]
for c1, c2, c3, c4 in cases:
    row = table.add_row().cells
    row[0].text = c1
    row[1].text = c2
    row[2].text = c3
    row[3].text = c4
    for c in row:
        for p in c.paragraphs:
            for r in p.runs:
                set_font(r)
para('Table 7.1: Functional Test Cases', align='center')
doc.add_page_break()

# CHAPTER 8
heading1('8', 'CONCLUSION AND FUTURE ENHANCEMENT')
heading2('8.1 Conclusion')
p = doc.add_paragraph()
justify(p)
r = p.add_run('ModelSentinel presents a practical approach to ML model integrity by combining behavioral fingerprinting with blockchain-anchored registration. By identifying models through their predictions on a fixed reference set, the system effectively distinguishes authorized retraining from unauthorized tampering. Safe descriptor-based analysis eliminates the need to execute untrusted model files. On-chain registration ensures immutability, while the audit database and exportable reports provide transparent, verifiable evidence. The prototype demonstrates that behavior-centric verification is a robust alternative to file-centric checks and is well-suited for provenance-aware ML deployments.')
set_font(r)
p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
p.paragraph_format.line_spacing = 1.5
p.paragraph_format.space_after = Pt(10)
heading2('8.2 Future Enhancement')
bullets([
    'Support for more complex models (ensembles, deep learning) with efficient reference evaluation.',
    'Integration with public testnets or permissioned blockchains for multi-party deployments.',
    'Enhanced comparison metrics using embedding similarity and calibration-aware scores.',
    'Automated threshold tuning and confidence estimation for decisions.',
    'Role-based access control, digital signatures and integration with model registries (MLflow).',
    'Support for differential privacy and compressed fingerprints for large reference sets.',
])
doc.add_page_break()

# REFERENCES
para('REFERENCES', bold=True, align='center', size=Pt(14), space_after=Pt(16))
refs = [
    '[1] Yan et al., "Enhancing Model Intellectual Property Protection with Robustness Fingerprint Technology," IEEE Trans. Information Forensics and Security, vol. 20, pp. 9235–9249, 2025.',
    '[2] C. Ying et al., "BIT-FL: Blockchain-Enabled Incentivized and Secure Federated Learning Framework," IEEE Trans. Mobile Computing, vol. 24, no. 2, Feb. 2025.',
    '[3] H. Yazdaninejad, M. Rajarajan and M. Krol, "A Blockchain-Enabled and Transparent Evaluation of ML Models in the Decentralised Marketplace," IEEE Int. Conf. on Blockchain, Copenhagen, Aug. 2024.',
    '[4] "Blockchain-Based Knowledge Repository for Training Artificial Intelligence Models: Bridging AIML with Decentralized Data," IEEE TENSYMP, New Delhi, Sept. 2024.',
    '[5] "MODEL: A Model Poisoning Defense Framework for Federated Learning via Truth Discovery," IEEE Trans. Information Forensics and Security, vol. 19, pp. 8747–8759, 2024.',
    '[6] "A Blockchain-based Framework for Content Provenance and Authenticity," 16th Int. Conf. ECAI, June 2024.',
    '[7] Wood, G., "Ethereum: A Secure Decentralised Generalised Transaction Ledger," Ethereum Project Yellow Paper, 2014.',
    '[8] Nakamoto, S., "Bitcoin: A Peer-to-Peer Electronic Cash System," 2008. [Online]. Available: https://bitcoin.org/bitcoin.pdf',
    '[9] Pedregosa et al., "Scikit-learn: Machine Learning in Python," J. Mach. Learn. Res., vol. 12, pp. 2825–2830, 2011.',
    '[10] Grinberg, M., Flask Web Development, 2nd ed. O’Reilly Media, 2018.',
]
for r in refs:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(r)
    set_font(run, size=Pt(11))
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    p.paragraph_format.space_after = Pt(4)

doc.save(OUT_DOCX)
print('SAVED', OUT_DOCX)
