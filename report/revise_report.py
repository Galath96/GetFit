"""Revizuire pe copia corectată de autor; păstrează câmpurile Zotero actualizate."""
from pathlib import Path
from copy import deepcopy
import json,re,zipfile,hashlib
from lxml import etree as ET
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt,Cm

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/artifacts/GetFit-raport-revizuit')
SOURCE=Path('/workspace/attachments/4f0bdcca-c1be-441e-bd97-829e9b9a143d/GetFit-Raport-Proiect-de-An.docx')
TARGET=OUT/'GetFit-Raport-revizuit.docx'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}

def runfont(run,size=12,bold=False):
    run.font.name='Times New Roman';run.font.size=Pt(size);run.bold=bold
    rf=run._r.get_or_add_rPr().get_or_add_rFonts()
    for k in ['ascii','hAnsi','eastAsia','cs']:rf.set(qn('w:'+k),'Times New Roman')
    return run

def textp(doc,text,style='Normal'):
    p=Paragraph(OxmlElement('w:p'),doc._body);p.style=doc.styles[style]
    runfont(p.add_run(text));return p

def insert_before(doc,anchor,text,style='Normal'):
    p=textp(doc,text,style);anchor._p.addprevious(p._p);return p

def insert_after(doc,anchor,text,style='Normal'):
    p=textp(doc,text,style);anchor._p.addnext(p._p);return p

def find(doc,prefix,exact=False):
    matches=[p for p in doc.paragraphs if p.style.style_id!='ContentsGetFit'
             and (p.text==prefix if exact else p.text.startswith(prefix))]
    assert len(matches)==1,(prefix,len(matches));return matches[0]

def before(doc,prefix,texts):
    p=find(doc,prefix)
    for text in texts:insert_before(doc,p,text)

def after(doc,prefix,texts):
    p=find(doc,prefix)
    for text in texts:p=insert_after(doc,p,text)

def fields(path):
    with zipfile.ZipFile(path) as z:
        r=ET.fromstring(z.read('word/document.xml'))
        citations=[''.join(p.itertext()).strip() for p in r.findall('.//w:instrText',NS) if 'ZOTERO_' in ''.join(p.itertext())]
        props=z.read('docProps/custom.xml')
    return citations,props

def revise():
    OUT.mkdir(exist_ok=True);d=Document(SOURCE)
    intros=json.loads((ROOT/'report/chapter-introductions.json').read_text())
    for chapter,paras in intros.items():
        head=find(d,chapter+' ');first=find(d,chapter+'.1 ')
        node=head._p.getnext()
        # Remove only the old short preamble and empty gap, never the chapter title/bookmark.
        while node is not first._p:
            nxt=node.getnext();node.getparent().remove(node);node=nxt
        for text in paras:insert_before(d,first,text)
        first.paragraph_format.page_break_before=True

    # Explanations added below are based on the existing implementation and measured data.
    extras=json.loads((ROOT/'report/revision-additions.json').read_text()) if (ROOT/'report/revision-additions.json').exists() else {}
    for key,value in extras.get('glossary',[]):
        p=textp(d,'',style='AbbrevGetFit')
        runfont(p.add_run(key+' – '),bold=True);runfont(p.add_run(value))
        anchor=find(d,'CSS – ' if key=='CSL' else 'JSON – ')
        anchor._p.addprevious(p._p)
    for entry in extras.get('before',[]):before(d,entry['anchor'],entry['paragraphs'])
    for entry in extras.get('after',[]):after(d,entry['anchor'],entry['paragraphs'])
    for prefix in extras.get('page_before',[]):find(d,prefix).paragraph_format.page_break_before=True
    continuation=find(d,'Continuarea tabelului C.1')
    previous=continuation._p.getprevious()
    if previous is not None and previous.tag==qn('w:p') and previous.find('.//w:br',NS) is not None:
        previous.getparent().remove(previous)
    continuation.paragraph_format.page_break_before=True
    # Keep each small table together, preserving the original author's grouping.
    for t in d.tables[1:]:
        for i,row in enumerate(t.rows):
            for cell in row.cells:
                for p in cell.paragraphs:
                    if p.text and p.style.style_id=='TableText':p.paragraph_format.keep_with_next=i<len(t.rows)-1
    # Catalog tables use the same readable cell padding as the other body tables.
    for t in d.tables[-2:]:
        margins=t._tbl.tblPr.find('w:tblCellMar',NS)
        if margins is not None:
            for side in ['top','bottom']:
                m=margins.find('w:'+side,NS)
                if m is None:m=ET.SubElement(margins,qn('w:'+side))
                m.set(qn('w:w'),'30');m.set(qn('w:type'),'dxa')
        for row in t.rows:
            for c in row.cells:
                cellm=c._tc.get_or_add_tcPr().find('w:tcMar',NS)
                if cellm is not None:
                    for side in ['top','bottom']:
                        m=cellm.find('w:'+side,NS)
                        if m is not None:m.set(qn('w:w'),'30')
    # Restore keep chains solely for the six experimental table/plot pairs.
    for number in ['4.3','4.4','4.5','4.6','4.7','4.8']:
        caption=find(d,'Tabelul '+number+' – ')
        node=caption._p.getnext()
        while node is not None:
            if node.tag==qn('w:tbl'):
                for p in node.findall('.//w:p',NS):
                    pp=p.find('w:pPr',NS)
                    if pp is None:pp=ET.Element(qn('w:pPr'));p.insert(0,pp)
                    keep=pp.find('w:keepNext',NS)
                    if keep is None:keep=ET.SubElement(pp,qn('w:keepNext'))
                    keep.set(qn('w:val'),'1')
                break
            node=node.getnext()
    # Update cached TOC page results without round-tripping the DOCX through LibreOffice.
    pages=json.loads((OUT/'toc-pages.json').read_text()) if (OUT/'toc-pages.json').exists() else {}
    for p in d.paragraphs:
        if p.style.style_id!='ContentsGetFit':continue
        h=p._p.find('w:hyperlink',NS)
        if h is None:continue
        title=''.join(t.text or '' for t in h.findall('.//w:t',NS));ts=p._p.findall('.//w:t',NS)
        if title in pages:ts[-1].text=str(pages[title])
    d.save(TARGET)
    a,ap=fields(SOURCE);b,bp=fields(TARGET)
    assert a==b,'Câmpurile Zotero au fost schimbate'
    assert ap==bp,'Preferințele Zotero ale autorului au fost schimbate'
    (OUT/'zotero-preservation.json').write_text(json.dumps({'citation_and_bibliography_fields_preserved':len(a),
      'preferences_identical':True,'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest()},indent=2))
    print(TARGET)

if __name__=='__main__':revise()
