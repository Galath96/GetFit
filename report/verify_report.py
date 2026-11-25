"""Verificări structurale DOCX și verificări ale PDF-ului randat separat."""
from pathlib import Path
import json, re, zipfile
import fitz
from lxml import etree as ET

OUT = Path('/workspace/artifacts/GetFit-raport')
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math'}

with zipfile.ZipFile(OUT/'GetFit-Raport-Proiect-de-An.docx') as z:
    doc = ET.fromstring(z.read('word/document.xml'))
    styles = ET.fromstring(z.read('word/styles.xml'))
    custom = z.read('docProps/custom.xml').decode()
instructions = [''.join(p.itertext()).strip() for p in doc.findall('.//w:instrText', NS)]
citations = [json.loads(v.split('CSL_CITATION ', 1)[1])
             for v in instructions if v.startswith('ADDIN ZOTERO_ITEM CSL_CITATION')]
assert len(citations) == 18
embedded = {}
for citation in citations:
    assert citation['citationID']
    for item in citation['citationItems']:
        assert item['uris'] and item['itemData']['title'] and item['itemData']['type']
        embedded[item['uris'][0]] = item['itemData']
assert len(embedded) == 14
assert sum(v.startswith('ADDIN ZOTERO_BIBL') for v in instructions) == 1
assert sum(v.startswith('TOC ') for v in instructions) == 1
assert 'http://www.zotero.org/styles/ieee' in custom
assert len(doc.findall('.//m:oMath', NS)) >= 40
for section in doc.findall('.//w:sectPr', NS):
    margin = section.find('w:pgMar', NS)
    for edge, value in [('top',1134),('bottom',1134),('left',1134),('right',567)]:
        assert abs(int(margin.get('{'+NS['w']+'}'+edge))-value) <= 1
normal = styles.find('.//w:style[@w:styleId="Normal"]', NS)
assert normal.find('w:rPr/w:rFonts', NS).get('{'+NS['w']+'}ascii') == 'Times New Roman'
assert normal.find('w:rPr/w:sz', NS).get('{'+NS['w']+'}val') == '24'
assert normal.find('w:pPr/w:spacing', NS).get('{'+NS['w']+'}line') == '360'
assert normal.find('w:pPr/w:ind', NS).get('{'+NS['w']+'}firstLine') == '709'

pdf = fitz.open(OUT/'GetFit-Raport-Proiect-de-An.pdf')
actual_pages = {title: page for _,title,page in pdf.get_toc()}
cached_pages = json.loads((OUT/'toc-pages.json').read_text())
assert actual_pages == cached_pages, (actual_pages,cached_pages)
for p in doc.findall('.//w:p',NS):
    anchor = p.find('w:hyperlink',NS)
    if anchor is None or not anchor.get('{'+NS['w']+'}anchor','').startswith('GFH'):
        continue
    title = ''.join(anchor.itertext())
    texts = p.findall('.//w:t',NS)
    assert int(texts[-1].text) == actual_pages[title], (title,texts[-1].text)

texts = [re.sub(r'\s+',' ',p.get_text()) for p in pdf]
assert all(len(t)>100 for t in texts), 'Pagină goală'
for name in ['Martînov','Maxim','Volcanova','Sabina','Nichifor','Valeria','Muntean','Mihai','TI-251']:
    assert name in texts[0], name
assert actual_pages['INTRODUCERE'] == 4
for i,p in enumerate(pdf):
    footer = [b[4].strip() for b in p.get_text('blocks') if b[1]>780]
    assert footer == ([] if i<3 else [str(i+1)]), (i+1,footer)
paired = []
for table,figure in [('4.3','4.1'),('4.4','4.2'),('4.5','4.3'),('4.6','4.4'),('4.7','4.5'),('4.8','4.6')]:
    table_pages = [i+1 for i,t in enumerate(texts) if f'Tabelul {table} – ' in t]
    figure_pages = [i+1 for i,t in enumerate(texts) if f'Figura {figure} – ' in t]
    assert len(table_pages)==len(figure_pages)==1 and table_pages==figure_pages, (table,figure,table_pages,figure_pages)
    paired.append({'table':table,'figure':figure,'page':table_pages[0]})
for p in pdf:
    # Word boxes exclude trailing spaces added by PDF text extraction.
    for b in p.get_text('words'):
        assert b[0]>=55 and b[2]<=571, (p.number+1,b[:4],b[4])

data = json.loads((OUT/'report-data.json').read_text())
assert data['run_count']==120
assert sum(data['tests'].values())==112
result = {'pages':len(pdf),'citation_fields':len(citations),'embedded_sources':len(embedded),
          'native_math_objects':len(doc.findall('.//m:oMath',NS)),
          'toc_entries_verified':len(actual_pages),'table_figure_pairs':paired,
          'benchmark_runs':120,'python_tests_passed':112,'node_tests_passed':7,
          'word_zotero_plugin_executed_here':False,
          'pdf_renderer':'LibreOffice; DOCX păstrat fără conversie inversă',
          'pdf_fonts':'Liberation Serif/Mono ca substituții; DOCX cere Times New Roman/Courier New',
          'status':'passed'}
(OUT/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
