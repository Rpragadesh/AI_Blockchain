import zipfile, re, xml.etree.ElementTree as ET, os

pptx = r"C:\Users\praga\Downloads\ModelSentinel_Review.pptx"
ns = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}

with zipfile.ZipFile(pptx) as z:
    names = [n for n in z.namelist() if re.match(r'ppt/slides/slide\d+\.xml$', n)]
    names.sort(key=lambda n: int(re.search(r'(\d+)', os.path.basename(n)).group(1)))
    for n in names:
        root = ET.fromstring(z.read(n))
        texts = []
        for p in root.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}p'):
            runs = [t.text or '' for t in p.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}t')]
            line = ''.join(runs).strip()
            if line:
                texts.append(line)
        print(f"\n===== {os.path.basename(n)} =====")
        print('\n'.join(texts))

    notes = [n for n in z.namelist() if re.match(r'ppt/notesSlides/notesSlide\d+\.xml$', n)]
    notes.sort(key=lambda n: int(re.search(r'(\d+)', os.path.basename(n)).group(1)))
    for n in notes:
        root = ET.fromstring(z.read(n))
        texts = []
        for p in root.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}p'):
            runs = [t.text or '' for t in p.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}t')]
            line = ''.join(runs).strip()
            if line:
                texts.append(line)
        print(f"\n===== {os.path.basename(n)} =====")
        print('\n'.join(texts))
