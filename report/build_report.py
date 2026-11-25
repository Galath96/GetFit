"""Raport DOCX editabil: coperta originală, OMML, TOC și câmpuri Zotero/CSL.

Rulare cu Python-ul de documente din mediul de lucru, după prepare_assets.py.
"""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import base64,hashlib,html,json,math,re,subprocess,sys,uuid,zipfile
from lxml import etree as ET
from lxml import html as LH
from docx import Document
from docx.shared import Cm,Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_BREAK,WD_TAB_ALIGNMENT,WD_TAB_LEADER
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/artifacts/GetFit-raport')
ASSETS=OUT/'assets'
TEMPLATE=Path('/workspace/attachments/24b6b3c6-3619-4855-b838-67ebca9b8420/Foaie de Titlu IAFPS.docx')
TITLE='GetFit – aplicație pentru optimizarea și generarea programelor personalizate de antrenament'
ENGLISH='GetFit – an application for optimizing and generating personalized workout programs'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'm':'http://schemas.openxmlformats.org/officeDocument/2006/math'}

def fnum(x,n=2):
    return f'{x:.{n}f}'.replace('.',',')

def clean(text):
    return html.unescape(re.sub('<[^>]+>','',text)).strip()

def font(run,name='Times New Roman',size=12,bold=None):
    run.font.name=name;run.font.size=Pt(size)
    if bold is not None:run.bold=bold
    run.font.color.rgb=__import__('docx').shared.RGBColor(0,0,0)
    rf=run._r.get_or_add_rPr().get_or_add_rFonts()
    for k in ['ascii','hAnsi','eastAsia','cs']:rf.set(qn('w:'+k),name)
    return run

def field_nodes(p,instruction,text='',size=12):
    r=p.add_run();font(r,size=size)
    begin=OxmlElement('w:fldChar');begin.set(qn('w:fldCharType'),'begin');r._r.append(begin)
    instr=OxmlElement('w:instrText');instr.set(qn('xml:space'),'preserve');instr.text=instruction;r._r.append(instr)
    sep=OxmlElement('w:fldChar');sep.set(qn('w:fldCharType'),'separate');r._r.append(sep)
    if text:font(p.add_run(text),size=size)
    end=OxmlElement('w:fldChar');end.set(qn('w:fldCharType'),'end');p.add_run()._r.append(end)

def bookmark(p,name,index):
    start=OxmlElement('w:bookmarkStart');start.set(qn('w:id'),str(index));start.set(qn('w:name'),name)
    end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),str(index))
    p._p.insert(1 if p._p.pPr is not None else 0,start);p._p.append(end)

class Report:
    def __init__(self,pages=None):
        self.data=json.loads((OUT/'report-data.json').read_text())
        self.sources=json.loads((ROOT/'report/sources.json').read_text())
        self.source_map={s['id']:s for s in self.sources}
        self.csl=json.loads((OUT/'bibliography-rendered.json').read_text())
        self.clusters=json.loads((OUT/'citation-clusters.json').read_text())
        self.citation_index=0;self.headings=[];self.math={};self.figures=[];self.table_log=[]
        self.d=Document(TEMPLATE);self.pages=pages or {}
        self.setup();self.cover();self.toc();self.abbreviations();self.compile_math()

    def setup(self):
        d=self.d
        for section in d.sections:
            section.page_width=Cm(21);section.page_height=Cm(29.7)
            section.top_margin=Cm(2);section.bottom_margin=Cm(2)
            section.left_margin=Cm(2);section.right_margin=Cm(1)
        def style(name,size=12,bold=False,align=WD_ALIGN_PARAGRAPH.JUSTIFY,line=1.5):
            s=d.styles[name] if name in d.styles else d.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
            s.font.name='Times New Roman';s.font.size=Pt(size);s.font.bold=bold
            s.font.color.rgb=__import__('docx').shared.RGBColor(0,0,0)
            s.paragraph_format.alignment=align;s.paragraph_format.line_spacing=line
            s.paragraph_format.space_before=Pt(0);s.paragraph_format.space_after=Pt(0)
            s.paragraph_format.first_line_indent=Cm(1.25 if name=='Normal' else 0)
            s.paragraph_format.widow_control=True
            return s
        style('Normal')
        for name,size in [('Heading 1',13),('Heading 2',12)]:
            s=style(name,size,True,WD_ALIGN_PARAGRAPH.CENTER if name=='Heading 1' else WD_ALIGN_PARAGRAPH.LEFT)
            s.paragraph_format.keep_with_next=True;s.paragraph_format.keep_together=True
            s.paragraph_format.page_break_before=name=='Heading 1'
            s.paragraph_format.space_before=Pt(0 if name=='Heading 1' else 12)
            ppr=s.element.get_or_add_pPr();level=OxmlElement('w:outlineLvl');level.set(qn('w:val'),'0' if name=='Heading 1' else '1');ppr.append(level)
        style('FrontHeading',13,True,WD_ALIGN_PARAGRAPH.CENTER)
        style('CaptionGetFit',12,True,WD_ALIGN_PARAGRAPH.CENTER,1)
        style('TableTitle',12,False,WD_ALIGN_PARAGRAPH.RIGHT,1)
        style('TableText',11,False,WD_ALIGN_PARAGRAPH.JUSTIFY,1)
        style('CodeGetFit',10,False,WD_ALIGN_PARAGRAPH.LEFT,1)
        d.styles['CodeGetFit'].font.name='Courier New'
        style('BibliographyGetFit',12,False,WD_ALIGN_PARAGRAPH.JUSTIFY,1)
        b=d.styles['BibliographyGetFit'].paragraph_format;b.left_indent=Cm(.75);b.first_line_indent=Cm(-.75);b.space_after=Pt(6)
        style('ContentsGetFit',12,False,WD_ALIGN_PARAGRAPH.LEFT,1.5)
        for name,left in [('TOC 1',0),('TOC 2',.65)]:
            s=style(name,12,False,WD_ALIGN_PARAGRAPH.LEFT,1.5)
            s.paragraph_format.left_indent=Cm(left)
            s.paragraph_format.tab_stops.add_tab_stop(Cm(17.9),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
        style('AbbrevGetFit',12,False,WD_ALIGN_PARAGRAPH.LEFT,1.5)
        style('SmallNote',10,False,WD_ALIGN_PARAGRAPH.LEFT,1)
        d.core_properties.title=TITLE
        d.core_properties.subject='Proiect de an — optimizarea programelor de antrenament'
        d.core_properties.author='Martînov Maxim; Volcanova Sabina; Nichifor Valeria'
        d.core_properties.last_modified_by='GetFit'
        d.core_properties.keywords='GetFit, SA, TS, ACO, programe de antrenament, Zotero, IEEE'
        settings=d.settings.element
        update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');settings.append(update)
        for style_name in ['Hyperlink','FollowedHyperlink']:
            if style_name not in d.styles:d.styles.add_style(style_name,WD_STYLE_TYPE.CHARACTER)
            d.styles[style_name].font.color.rgb=__import__('docx').shared.RGBColor(0,0,0)
            d.styles[style_name].font.underline=False

    def cover(self):
        # Normal a fost configurat pentru corp; coperta păstrează interlinierea sa originală.
        for p in self.d.paragraphs:
            p.paragraph_format.line_spacing=1
            p.paragraph_format.first_line_indent=Cm(0)
        for t in self.d.tables:
            for row in t.rows:
                for c in row.cells:
                    for p in c.paragraphs:
                        p.paragraph_format.line_spacing=1
                        p.paragraph_format.first_line_indent=Cm(0)
        for i,text in [(14,TITLE),(15,ENGLISH),(28,'Chișinău, 2026')]:
            p=self.d.paragraphs[i]
            for r in p.runs:r.text=''
            r=font(p.add_run(text),size=18 if i!=28 else 16,bold=True)
            p.paragraph_format.first_line_indent=Cm(0)
            p.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing=1
        cells=self.d.tables[0].rows
        for cell,text in [(cells[0].cells[0],'Studenți:'),(cells[0].cells[1],'gr. TI-251\nMartînov Maxim\nVolcanova Sabina\nNichifor Valeria'),(cells[1].cells[1],'Muntean Mihai, asist. univ.')]:
            cell.text=text
            for p in cell.paragraphs:
                p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1
                p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0)
                for r in p.runs:font(r,size=16)
        for i in [3,4,5,6]:
            p=self.d.paragraphs[i];p.paragraph_format.line_spacing=Pt(6)
            for r in p.runs:font(r,size=6)
        for sec in self.d.sections:
            for p in sec.footer.paragraphs:p.clear()
        self.d.add_page_break()

    def gap(self):
        p=self.d.add_paragraph();p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.line_spacing=Pt(12);p.paragraph_format.space_after=Pt(0)
        p.paragraph_format.space_before=Pt(0);p.paragraph_format.keep_with_next=True
        font(p.add_run(''),size=12)
        return p

    def heading(self,text,level=1,front=False):
        p=self.d.add_paragraph(text,f'Heading {level}')
        if front:p.paragraph_format.page_break_before=False
        name=f'GFH{len(self.headings)+1:03}'
        bookmark(p,name,2000+len(self.headings));self.headings.append((level,text,name))
        for r in p.runs:font(r,size=13 if level==1 else 12,bold=True)
        if level==1:self.gap()
        return p

    def toc(self):
        p=self.d.add_paragraph('CUPRINS','FrontHeading');self.gap()
        self.toc_start=self.d.add_paragraph(style='ContentsGetFit')
        b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'begin');self.toc_start.add_run()._r.append(b)
        ins=OxmlElement('w:instrText');ins.set(qn('xml:space'),'preserve');ins.text=' TOC \\o "1-2" \\h \\z \\u ';self.toc_start.add_run()._r.append(ins)
        sep=OxmlElement('w:fldChar');sep.set(qn('w:fldCharType'),'separate');self.toc_start.add_run()._r.append(sep)
        self.toc_marker=self.d.add_paragraph(style='ContentsGetFit')
        for p in [self.toc_start,self.toc_marker]:
            p.paragraph_format.line_spacing=Pt(1)
            p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0)
            for r in p.runs:font(r,size=1)
        end=OxmlElement('w:fldChar');end.set(qn('w:fldCharType'),'end');self.toc_marker.add_run()._r.append(end)

    def abbreviations(self):
        p=self.heading('ABREVIERI ȘI DEFINIȚII',front=True)
        p.paragraph_format.page_break_before=True
        values=[('ACO','Ant Colony Optimization; optimizare prin colonii de furnici'),
          ('AES','Advanced Encryption Standard; algoritm de criptare simetrică'),
          ('API','Application Programming Interface; interfață de programare'),
          ('CPU','Central Processing Unit; unitate centrală de procesare'),
          ('CSS','Cascading Style Sheets; foi de stil pentru interfață'),
          ('DOM','Document Object Model; reprezentarea structurată a paginii'),
          ('GCM','Galois/Counter Mode; mod de criptare autentificată'),
          ('HTML','HyperText Markup Language; limbajul structurii paginilor'),
          ('HTTP / HTTPS','protocoale de transfer; varianta securizată utilizează TLS'),
          ('ID','identificator al unei înregistrări'),('JSON','JavaScript Object Notation; format de schimb al datelor'),
          ('KiB','kibioctet; 1024 de octeți'),
          ('PBKDF2','Password-Based Key Derivation Function 2; derivarea cheii din PIN'),
          ('PIN','Personal Identification Number; cod numeric de acces'),
          ('RNG','Random Number Generator; generator de numere pseudoaleatoare'),
          ('RSS','Resident Set Size; memorie rezidentă a procesului'),
          ('SA','Simulated Annealing; călire simulată'),('SHA','Secure Hash Algorithm; familie de funcții hash'),
          ('SQL','Structured Query Language; limbaj de interogare relațională'),
          ('SVG','Scalable Vector Graphics; format de grafică vectorială'),
          ('TS','Tabu Search; căutare tabu'),('UI','User Interface; interfață cu utilizatorul'),
          ('WASM','WebAssembly; format executabil utilizat în browser'),
          ('benchmark','experiment controlat de comparare a implementărilor'),
          ('hash / amprentă','rezumat determinist folosit la verificarea identității datelor'),
          ('runtime','mediu de execuție al programului'),('seed','valoare de inițializare a generatorului pseudoaleator'),
          ('snapshot','copie a stării sau prescripției la un anumit moment'),
          ('WebView','componentă Android pentru afișarea conținutului web'),
          ('worker','context de execuție separat de firul principal al interfeței')]
        for a,b in values:
            p=self.d.add_paragraph(style='AbbrevGetFit');font(p.add_run(a+' – '),bold=True);font(p.add_run(b))

    def compile_math(self):
        source=(ROOT/'report/manuscript.md').read_text()
        formulas=[m.group(1) for m in re.finditer(r'\\\((.+?)\\\)',source)]
        formulas += [m.group(1) for m in re.finditer(r'^\[EQ:[^|]+\|(.+)\]$',source,re.M)]
        formulas=list(dict.fromkeys(formulas))
        (OUT/'formulas.md').write_text('\n\n'.join('$$\n'+t+'\n$$' for t in formulas))
        subprocess.run(['pandoc',str(OUT/'formulas.md'),'-o',str(OUT/'formulas.docx')],check=True)
        with zipfile.ZipFile(OUT/'formulas.docx') as z:
            tree=ET.fromstring(z.read('word/document.xml'))
        nodes=tree.findall('.//m:oMath',NS);assert len(nodes)==len(formulas),(len(nodes),len(formulas))
        for tex,node in zip(formulas,nodes):
            for run in node.findall('.//m:r',NS):
                rp=run.find('w:rPr',NS)
                if rp is None:rp=ET.SubElement(run,qn('w:rPr'))
                for tag,val in [('sz','24'),('szCs','24')]:
                    size=ET.SubElement(rp,qn('w:'+tag));size.set(qn('w:val'),val)
                fonts=ET.SubElement(rp,qn('w:rFonts'));fonts.set(qn('w:ascii'),'Cambria Math');fonts.set(qn('w:hAnsi'),'Cambria Math')
            self.math[tex]=node

    def citation(self,p,ids):
        cluster=self.clusters[self.citation_index];self.citation_index+=1
        assert cluster['items']==ids,(cluster,ids)
        result=self.csl['citations'][cluster['id']]
        entries=[]
        alphabet='23456789ABCDEFGHIJKLMNPQRSTUVWXYZ'
        for key in ids:
            obj=deepcopy(self.source_map[key]);numeric=next(i+1 for i,v in enumerate(self.sources) if v['id']==key)
            obj['id']=numeric
            digest=hashlib.sha256(key.encode()).digest();itemkey=''.join(alphabet[b%len(alphabet)] for b in digest[:8])
            entries.append({'id':numeric,'uris':[f'http://zotero.org/users/local/GETFIT26/items/{itemkey}'],'itemData':obj})
        payload={'citationID':cluster['id'],'properties':{'formattedCitation':result,'plainCitation':clean(result),'noteIndex':0},
          'citationItems':entries,'schema':'https://github.com/citation-style-language/schema/raw/master/csl-citation.json'}
        field_nodes(p,' ADDIN ZOTERO_ITEM CSL_CITATION '+json.dumps(payload,ensure_ascii=False,separators=(',',':'))+' ',clean(result))

    def inline(self,p,text):
        parts=re.split(r'(\[CITE:[^\]]+\]|\\\(.+?\\\)|`[^`]+`)',text)
        for part in parts:
            if not part:continue
            if part.startswith('[CITE:'):self.citation(p,part[6:-1].split(','))
            elif part.startswith('\\('):p._p.append(deepcopy(self.math[part[2:-2]]))
            elif part.startswith('`'):font(p.add_run(part[1:-1]),'Courier New',10)
            else:font(p.add_run(part))

    def para(self,text,style=None,keep=False):
        p=self.d.add_paragraph(style=style or 'Normal');self.inline(p,text)
        p.paragraph_format.keep_with_next=keep
        return p

    def equation(self,number,tex):
        p=self.d.add_paragraph();p.paragraph_format.first_line_indent=Cm(0)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(9),WD_TAB_ALIGNMENT.CENTER)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(18),WD_TAB_ALIGNMENT.RIGHT)
        p.paragraph_format.keep_with_next=True
        font(p.add_run('\t'));p._p.append(deepcopy(self.math[tex]));font(p.add_run('\t('+number+')'))

    def caption(self,text,table=False,keep=False):
        p=self.d.add_paragraph(text,'TableTitle' if table else 'CaptionGetFit')
        p.paragraph_format.keep_with_next=keep
        for r in p.runs:font(r,bold=not table)
        return p

    def table(self,number,title,headers,rows,widths=None,keep=False,continuation=False):
        title_text=('Continuarea tabelului '+number) if continuation else ('Tabelul '+number+' – '+title)
        self.caption(title_text,table=True,keep=True)
        self.gap()
        table=self.d.add_table(rows=1,cols=len(headers));table.autofit=False
        if widths is None:widths=[18/len(headers)]*len(headers)
        for c,w in zip(table.columns,widths):c.width=Cm(w)
        pr=table._tbl.tblPr
        borders=OxmlElement('w:tblBorders')
        for k in ['top','left','bottom','right','insideH','insideV']:
            e=OxmlElement('w:'+k);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'000000');borders.append(e)
        pr.append(borders)
        margins=OxmlElement('w:tblCellMar')
        for k in ['top','bottom','left','right']:
            padding=('0' if number.startswith('C.') else '30') if k in ['top','bottom'] else '70'
            v=OxmlElement('w:'+k);v.set(qn('w:w'),padding);v.set(qn('w:type'),'dxa');margins.append(v)
        pr.append(margins)
        for cell,text in zip(table.rows[0].cells,headers):cell.text=str(text)
        header=OxmlElement('w:tblHeader');table.rows[0]._tr.get_or_add_trPr().append(header)
        for data in rows:
            cells=table.add_row().cells
            for c,text in zip(cells,data):c.text=str(text)
        for ri,row in enumerate(table.rows):
            cant=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(cant)
            for c,w in zip(row.cells,widths):
                c.width=Cm(w)
                for p in c.paragraphs:
                    p.style=self.d.styles['TableText'];p.paragraph_format.first_line_indent=Cm(0)
                    p.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.CENTER if ri==0 else WD_ALIGN_PARAGRAPH.JUSTIFY
                    p.paragraph_format.keep_with_next=keep or ri<len(table.rows)-1
                    for r in p.runs:font(r,size=11,bold=ri==0)
        self.table_log.append({'number':number,'title':title,'headers':headers,'rows':rows})
        return table

    def figure(self,key,number,title,keep=False,height=None):
        path=ASSETS/(key+'.png')
        p=self.d.add_paragraph();p.paragraph_format.first_line_indent=Cm(0);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing=1;p.paragraph_format.keep_with_next=True
        p.paragraph_format.space_before=Pt(6)
        r=p.add_run()
        if height:r.add_picture(str(path),height=Cm(height))
        else:r.add_picture(str(path),width=Cm(17.7))
        self.caption('Figura '+number+' – '+title,keep=keep)
        self.figures.append({'number':number,'title':title,'asset':key})

    def static_table(self,key):
        if key=='requirements':
            self.table('1.1','Cerințele funcționale principale',['Cod','Cerință','Comportament verificabil'],[
              ['CF1','Profil local','Cel mult 4 profiluri, acces cu PIN de 6 cifre'],
              ['CF2','Profil sportiv','Date validate, disponibilitate și echipament coerente'],
              ['CF3','Generare','3 variante valide, același obiectiv și orar'],
              ['CF4','Program','8 săptămâni; exerciții și instrucțiuni pe zile'],
              ['CF5','Jurnal','Serii, cantități, greutate externă și dificultate'],
              ['CF6','Adaptare','Propunere explicată și confirmare înainte de aplicare'],
              ['CF7','Alimentație','Meniu și rețete filtrate după preferințe'],
              ['CF8','Persistență','Salvare locală, export și import criptat']],[1.3,4.2,12.5])
        elif key=='catalog-counts':
            self.table('1.2','Catalogul exercițiilor după grupa principală',['Grupă','Exerciții','Grupă','Exerciții'],[
              ['Piept',10,'Lanț posterior',9],['Spate',9,'Biceps',8],['Umeri',9,'Triceps',9],['Cvadricepși',10,'Trunchi',10]],[6,3,6,3])
        elif key=='algorithm-design':
            self.table('1.4','Diferențe de strategie între metode',['Metodă','Decizia principală','Memorie specifică'],[
              ['SA','Acceptarea unui vecin în funcție de scor și temperatură','Starea curentă și temperatura'],
              ['TS','Alegerea celui mai bun vecin admisibil','Atribute tabu și expirări'],
              ['ACO','Construcția probabilistică a programelor','Feromoni pentru zile, poziții și prescripții']],[2,8,8])
        elif key=='constraints':
            self.table('1.3','Reguli obligatorii și codurile validatorului',['Cod','Regulă verificată'],[
              ['frequency / duplicate_day','Frecvența cerută și unicitatea zilelor'],
              ['ineligible','Nivel, echipament, mediu, excluderi și limitări'],
              ['duplicate_family','Cel mult o variantă din aceeași familie în sesiune'],
              ['prescription','Serii, cantitate și pauză din opțiunile admise'],
              ['set_cap / muscle_cap','Limită totală pe sesiune și maximum 8 serii principale pe grupă'],
              ['warmup / order','Încălzire de 300 s și ordine compatibilă'],
              ['time','Durata estimată nu depășește bugetul zilei']],[6,12])
        elif key=='weights':
            vals=[('Obiectiv',.20,'Afinitatea exercițiilor, ponderată cu seriile'),('Echilibru muscular',.15,'Apropierea proporțiilor de volum de cele țintă'),('Volum',.15,'Apropierea volumelor absolute de ținte'),('Varietate',.10,'Familii distincte raportate la prescripții'),('Utilizarea timpului',.10,'Timp estimat raportat la buget'),('Recuperare',.15,'Distanța dintre zilele relevante pentru grupă'),('Preferințe',.10,'Prezența preferințelor eligibile'),('Nivel',.05,'Apropierea nivelului exercițiului de profil')]
            self.table('2.1','Componentele și ponderile implicite',['Componentă','Pondere','Interpretare'],[[a,fnum(b),c] for a,b,c in vals],[4,2.3,11.7])
        elif key.endswith('-config'):
            configs={
             'sa-config':('2.2','Parametrii SA',[['Temperatură inițială','20','Scara inițială a acceptării deteriorărilor'],['Răcire','0,995','Multiplicator după fiecare vecin evaluat'],['Temperatură minimă','0,000001','Prag suplimentar de oprire'],['Iterații maxime','10 000','Limită suplimentară, distinctă de buget']]),
             'ts-config':('2.3','Parametrii TS',[['Durată tabu','15','Iterații până la expirarea atributelor'],['Vecinătate','20','Candidați evaluați într-o iterație completă'],['Stagnare maximă','10 000','Iterații fără îmbunătățirea celui mai bun scor'],['Iterații maxime','10 000','Limită suplimentară de căutare']]),
             'aco-config':('2.4','Parametrii ACO',[['Furnici','10','Programe construite într-o colonie completă'],['Influență feromon α','1','Exponentul feromonului'],['Influență euristică β','2','Exponentul utilității euristice'],['Evaporare','0,2','Fracțiunea eliminată la actualizare'],['Depunere q','1','Factorul cantității depuse'],['Limite feromon','0,01–10','Intervalul numeric menținut']])}
            number,title,rows=configs[key];self.table(number,title,['Parametru','Valoare','Semnificație'],rows,[5,3,10])
        elif key=='modules':
            self.table('3.1','Responsabilități în organizarea surselor',['Componentă','Responsabilitate'],[
              ['getfit/domain.py și catalog.py','Modele, limite și exerciții'],['getfit/optimization/','Problemă, construcție, validare, scor și 3 algoritmi'],['device/engine/engine.py','Acțiuni locale, jurnal și recomandări'],['device/web/engine-worker.js','Inițializare Pyodide și schimb de mesaje'],['device/web/storage.mjs','Profiluri, criptare, revizii și copii'],['device/web/nutrition.mjs','Filtrare și clasament pentru meniuri'],['device/windows/ și device/android/','Integrarea cu platformele de dispozitiv']],[6.3,11.7])
        elif key=='environment':
            e=self.data['environment'];py=e['python'].split()[0]
            self.table('4.1','Mediul și instrumentarea experimentului',['Element','Valoare'],[
              ['Interpretor','CPython '+py],['Sistem',e['platform']],['Procesor vizibil',e['cpu']],
              ['Execuție','Un proces nou pentru fiecare pereche algoritm–seed'],
              ['Timp','perf_counter; secunde în regiunea instrumentată'],
              ['Memorie','tracemalloc; vârf alocări Python, nu memoria totală a aplicației'],
              ['Seed-uri de bază','7000–7009'],['Verificare cod','Amprente SHA-256 păstrate în materialele experimentale']],[4.2,13.8])
        elif key=='profiles':
            self.table('4.2','Profilurile sintetice ale comparației principale',['Profil','Obiectiv / nivel','Orar și durată','Echipament / condiții'],[
              ['P1','Condiție fizică; nivel 1','3 zile: L, Mi, V; 45 min','Fără echipament; fără priorități'],
              ['P2','Masă musculară; nivel 2','4 zile alese din L–S; 60 min','Toate cele 8 categorii de echipament'],
              ['P3','Condiție fizică; nivel 1','2 zile: Ma, V; 30 min','Bandă; fără sprijin pe încheieturi și fără mișcări deasupra capului; priorități spate și trunchi']],[1.4,4,5.1,7.5])
        elif key=='test-results':
            counts=self.data['tests']
            groups=[('Modele, catalog și restricții',['tests.test_core']),('Optimizatori și benchmark',['tests.test_optimizers','tests.test_benchmark']),('Programe, jurnal și recomandări',['tests.test_programs']),('Interfața web inițială',['tests.test_web','tests.test_browser']),('Dispozitiv, aspect, transfer și pornire',[x for x in counts if x.startswith('tests.test_device') or x=='tests.test_windows_repair'])]
            rows=[[name,sum(counts[k] for k in keys),'Trecute'] for name,keys in groups]
            rows.append(['Total Python',sum(counts.values()),'112 trecute; 0 eșuate'])
            rows.append(['Node.js: nutriție și pornire',7,'7 trecute; 0 eșuate'])
            self.table('4.9','Rezultatele verificărilor automate executate',['Categorie','Teste','Rezultat'],rows,[10,2,6])
        elif key=='roadmap':
            self.table('4.10','Priorități și criterii pentru dezvoltări viitoare',['Prioritate','Dezvoltare propusă','Criteriu viitor de verificare'],[
              ['Ridicată','Măsurători pe dispozitive','Pornire, generare și salvare măsurate separat pe configurații documentate'],
              ['Ridicată','Reducerea costului ACO','Comparații fără instrumentare și păstrarea validității, a bugetului și a distribuției scorurilor'],
              ['Medie','Ingrediente structurate','Comparare cu documentul sursă; termeni și alergeni verificați explicit'],
              ['Medie','Materiale pentru exerciții','Demonstrații revizuite și disponibile offline pentru exercițiile documentate'],
              ['Ulterioară','Localizare suplimentară','Traduceri verificate, aceeași logică și aceleași unități'],
              ['Ulterioară','Sincronizare opțională','Rezolvarea conflictelor și recuperarea datelor fără pierderea versiunilor']],[2.5,5,10.5])
        else:raise KeyError(key)

    def experiment(self,key):
        D=self.data
        if key in ['P1','P2','P3']:
            index=int(key[1]);tn=f'4.{index+2}';fn=f'4.{index}'
            label={'P1':'începător fără echipament','P2':'sală, nivel intermediar','P3':'timp redus și limitări'}[key]
            self.para(f'Pentru profilul {key} ({label}), tabelul {tn} și figura {fn} prezintă cele zece rulări ale fiecărei metode, cu buget 100.',keep=True)
            s=D['summary'][key]
            rows=[[n,str(s[n]['valid'])+'/'+str(s[n]['n']),fnum(s[n]['min']),fnum(s[n]['mean']),fnum(s[n]['max']),fnum(s[n]['std'])] for n in ['SA','TS','ACO']]
            self.table(tn,'Scoruri valide pentru profilul '+key,['Metodă','Valide','Minim','Medie','Maxim','Abatere std.'],rows,[2.3,2.1,3.4,3.4,3.4,3.4],keep=True)
            self.figure('quality-'+key,fn,'Scorurile '+key+': media, minimul, maximul și rulările individuale')
            best=max(s,key=lambda n:s[n]['mean']);worst=min(s,key=lambda n:s[n]['mean']);gap=s[best]['mean']-s[worst]['mean']
            self.para(f'În acest lot, {best} are media cea mai mare, {fnum(s[best]["mean"])} puncte. Diferența față de media {worst} este {fnum(gap)} puncte. Intervalul observat pentru {best} este {fnum(s[best]["min"])}–{fnum(s[best]["max"])}, iar abaterea standard a eșantionului este {fnum(s[best]["std"])}. Graficul folosește un interval vertical adaptat scorurilor observate; numerele din tabel oferă valorile absolute pe scara scorului valid.')
            ordered=sorted(s,key=lambda n:s[n]['mean'],reverse=True)
            if s[ordered[0]]['mean']-s[ordered[1]]['mean']<.1:
                self.para(f'Diferența dintre primele două medii, {ordered[0]} și {ordered[1]}, este de numai {fnum(s[ordered[0]]["mean"]-s[ordered[1]]["mean"])} puncte. Această apropiere nu justifică tratarea ordinii mediilor drept o separare categorică a performanței. Dispersia și costul calculului trebuie examinate împreună cu media.')
            overlap=max(v['min'] for v in s.values())<=min(v['max'] for v in s.values())
            self.para(('Intervalele celor trei metode au o zonă comună. ' if overlap else 'Intervalele celor trei metode nu au toate o zonă comună. ')+
             'Această constatare este descriptivă și nu înlocuiește un test de semnificație. Variabilitatea provine din căutarea pseudoaleatoare pe aceeași instanță, nu din modificarea ponderilor între metode. Toate valorile prezentate sunt păstrate în runs.jsonl; niciun seed nu a fost eliminat pentru obținerea unei medii mai favorabile.')
        elif key=='convergence':
            checkpoints=[1,25,50,75,100]
            rows=[[k,*[fnum(D['convergence'][n][k-1]) for n in ['SA','TS','ACO']]] for k in checkpoints]
            self.table('4.6','Repere ale medianei celui mai bun scor valid, P2',['Evaluări','SA','TS','ACO'],rows,[3,5,5,5],keep=True)
            self.figure('convergence','4.4','Convergența P2: mediana celui mai bun scor valid, 10 seed-uri')
        elif key=='sensitivity':
            rows=[]
            for b in [30,60,100]:
                for n in ['SA','TS','ACO']:
                    s=D['sensitivity'][str(b)][n];rows.append([b,n,fnum(s['min']),fnum(s['mean']),fnum(s['max'])])
            self.table('4.7','Sensibilitatea la buget, P2, cinci seed-uri comune',['Buget','Metodă','Minim','Medie','Maxim'],rows,[2,2.5,4.5,4.5,4.5],keep=True)
            self.figure('sensitivity','4.5','Media și intervalul minim–maxim la bugete diferite, P2')
        elif key=='resources':
            s=D['summary']['P2']
            self.table('4.8','Costul instrumentat pentru P2, buget 100',['Metodă','Rulări','Timp mediu, s','Vârf Python mediu, KiB'],[[n,s[n]['n'],fnum(s[n]['seconds'],3),fnum(s[n]['memory_kib'],1)] for n in ['SA','TS','ACO']],[2.4,2,6.6,7],keep=True)
            self.figure('resources','4.6','Timpul și memoria P2; timpul este reprezentat pe scară logaritmică')
        else:raise KeyError(key)

    def result_text(self,key):
        D=self.data
        if key=='overview':
            self.para(f'Lotul principal conține 90 de rulări: trei profiluri, trei metode și zece seed-uri. Studiul bugetului adaugă 30 de rulări, pentru un total de {D["run_count"]}. În comparația principală sunt folosite numai rezultatele valide care au consumat bugetul 100. Validitatea fiecărei rulări și numărul evaluărilor pot fi verificate în fișierele brute și în manifestele loturilor.')
        elif key=='budget':
            parts=[]
            for n in ['SA','TS','ACO']:
                a=D['sensitivity']['30'][n]['mean'];b=D['sensitivity']['100'][n]['mean']
                parts.append(f'{n}: {fnum(a)} la 30 și {fnum(b)} la 100')
            self.para('Mediile observate pe cele cinci seed-uri sunt '+('; '.join(parts))+'. Aceste valori descriu reacția implementării la buget în profilul P2. Numărul redus de seed-uri al acestui studiu suplimentar impune interpretarea sa drept analiză descriptivă de sensibilitate, nu drept estimare definitivă a performanței în toate configurațiile.')
        elif key=='resources':
            s=D['summary']['P2'];fast=min(s,key=lambda n:s[n]['seconds']);slow=max(s,key=lambda n:s[n]['seconds'])
            self.para(f'În acest experiment, timpul instrumentat mediu este cel mai mic pentru {fast}, {fnum(s[fast]["seconds"],3)} s, și cel mai mare pentru {slow}, {fnum(s[slow]["seconds"],3)} s. Raportul mediilor este aproximativ {fnum(s[slow]["seconds"]/s[fast]["seconds"],1)}. Diferența include costurile strategiei și ale instrumentării. Construirea repetată, serializarea reprezentărilor și menținerea structurilor pot avea costuri diferite chiar la același număr de apeluri ale funcției obiectiv.')
        elif key=='conclusion':
            facts=[]
            for p in ['P1','P2','P3']:
                s=D['summary'][p];n=max(s,key=lambda k:s[k]['mean']);facts.append(f'{p}: {n}, media {fnum(s[n]["mean"])}')
            self.para('În loturile de bază, cele mai mari medii au fost '+('; '.join(facts))+f'. Comparația este susținută de {D["run_count"]} rulări păstrate, iar verificarea funcțională a înregistrat 112 teste Python și șapte teste Node.js trecute. Rezultatele susțin funcționarea traseelor verificate și diferențele observate între metode, fără a demonstra un optim global sau rezultate fizice pentru utilizatori.')
            p2=D['summary']['P2']
            self.para(f'În P2, mediile ACO și TS diferă cu {fnum(abs(p2["ACO"]["mean"]-p2["TS"]["mean"]))} puncte, în timp ce timpii instrumentați medii sunt {fnum(p2["ACO"]["seconds"],3)} s și {fnum(p2["TS"]["seconds"],3)} s. Pentru acest profil, observația arată importanța costului construirii candidaților: o medie apropiată nu implică același cost. Interpretarea rămâne limitată la instrumentarea și scenariul măsurate.')
        else:raise KeyError(key)

    def body(self):
        section=self.d.add_section(WD_SECTION_START.NEW_PAGE)
        section.footer.is_linked_to_previous=False
        section.different_first_page_header_footer=False
        footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
        footer.paragraph_format.first_line_indent=Cm(0)
        field_nodes(footer,' PAGE ','4')
        source=(ROOT/'report/manuscript.md').read_text()
        paragraphs=re.split(r'\n\s*\n',source.strip())
        for part in paragraphs:
            text=part.strip()
            if text.startswith('## '):self.heading(text[3:],2)
            elif text.startswith('# '):
                p=self.heading(text[2:]);
                if text=='# INTRODUCERE':p.paragraph_format.page_break_before=False
            elif text.startswith('[TABLE:'):self.static_table(text[7:-1])
            elif text.startswith('[FIG:'):
                key,number,title=text[5:-1].split('|',2)
                self.figure(key,number,title,height=14.4 if key.startswith('screens-') else None)
            elif text.startswith('[EQ:'):
                number,tex=text[4:-1].split('|',1);self.equation(number,tex)
            elif text.startswith('[RESULTS:'):self.result_text(text[9:-1])
            elif text.startswith('[EXPERIMENT:'):self.experiment(text[12:-1])
            else:self.para(text.replace('\n',' '))
        assert self.citation_index==len(self.clusters)

    def bibliography(self):
        self.heading('BIBLIOGRAFIE')
        for i,entry in enumerate(self.csl['entries']):
            p=self.d.add_paragraph(style='BibliographyGetFit')
            if i==0:
                b=OxmlElement('w:fldChar');b.set(qn('w:fldCharType'),'begin');p.add_run()._r.append(b)
                ins=OxmlElement('w:instrText');ins.set(qn('xml:space'),'preserve');ins.text=' ADDIN ZOTERO_BIBL {"uncited":[],"omitted":[],"custom":[]} CSL_BIBLIOGRAPHY ';p.add_run()._r.append(ins)
                sep=OxmlElement('w:fldChar');sep.set(qn('w:fldCharType'),'separate');p.add_run()._r.append(sep)
            tree=LH.fromstring(entry)
            left=tree.xpath('.//div[@class="csl-left-margin"]')
            right=tree.xpath('.//div[@class="csl-right-inline"]')
            label=left[0].text_content() if left else f'[{i+1}]'
            font(p.add_run(label+'\t'))
            p.paragraph_format.tab_stops.add_tab_stop(Cm(.75))
            htmlnode=right[0] if right else tree
            def walk(node,italic=False,bold=False):
                if node.text:font(p.add_run(node.text),bold=bold).italic=italic
                for child in node:
                    walk(child,italic or child.tag in ['i','em'],bold or child.tag in ['b','strong'])
                    if child.tail:font(p.add_run(child.tail),bold=bold).italic=italic
            walk(htmlnode)
            if i==len(self.csl['entries'])-1:
                end=OxmlElement('w:fldChar');end.set(qn('w:fldCharType'),'end');p.add_run()._r.append(end)

    def appendices(self):
        self.heading('ANEXA A')
        self.caption('Fragmente din implementarea algoritmilor și a scorului')
        for file in ['simulated_annealing.py','tabu_search.py','ant_colony.py','objective.py']:
            self.para('getfit/optimization/'+file,style='CaptionGetFit')
            text=(ROOT/'getfit/optimization'/file).read_text()
            for line in text.splitlines():
                p=self.d.add_paragraph(style='CodeGetFit');p.paragraph_format.keep_together=True
                p.paragraph_format.first_line_indent=Cm(0)
                font(p.add_run(line if line else ' '),'Courier New',10)
        self.heading('ANEXA B')
        self.caption('Profiluri și comenzi pentru reproducerea experimentelor')
        self.para('Profilurile de mai jos sunt intrările sintetice furnizate utilitarului. Câmpurile omise primesc valorile implicite validate de UserProfile. Fișierele JSON complete, manifestele și rezultatele pe seed se află în pachetul de verificare al raportului.')
        for key in ['P1','P2','P3']:
            self.para(key,style='CaptionGetFit')
            value=json.loads((OUT/'evidence'/f'{key}.json').read_text())
            lines=['{']
            for k,v in value.items():lines.append('  '+json.dumps(k)+': '+json.dumps(v,ensure_ascii=False,separators=(',', ':'))+',')
            lines[-1]=lines[-1].rstrip(',');lines.append('}')
            for line in lines:
                p=self.d.add_paragraph(style='CodeGetFit');font(p.add_run(line),'Courier New',10)
        self.para('Comanda de bază pentru P1, din rădăcina proiectului:',keep=True)
        p=self.d.add_paragraph(style='CodeGetFit');font(p.add_run('python -m scripts.run_benchmarks --profile P1.json --runs 10 --budget 100 --seed 7000 --output var/benchmarks/P1-B100'),'Courier New',10)
        self.para('Pentru P2 și P3 se schimbă profilul și directorul de ieșire. Studiul bugetului folosește P2, cinci seed-uri și bugetele 30, 60, 100; pentru 100 se extrage același subset din lotul de bază. Un director de experiment existent nu este suprascris de utilitar.')
        self.heading('ANEXA C')
        self.caption('Catalogul celor 74 de exerciții ale aplicației')
        self.para('Lista este extrasă din catalogul aplicației. Variantele aceleiași familii sunt intrări distincte; într-o sesiune este permisă o singură variantă.')
        catalog=json.loads((OUT/'evidence/catalog.json').read_text())
        labels={'chest':'Piept','back':'Spate','shoulders':'Umeri','quads':'Cvadricepși','posterior':'Lanț posterior','biceps':'Biceps','triceps':'Triceps','core':'Trunchi'}
        gear={'dumbbells':'gantere','band':'bandă','bench':'bancă','barbell':'halteră','rack':'rack','cable':'cablu','pullup':'bară tracțiuni','machine':'aparat'}
        rows=[[i+1,e['name'],labels[e['muscle']],', '.join(gear[g] for g in sorted(e['equipment'])) or 'fără echipament'] for i,e in enumerate(catalog)]
        self.table('C.1','Exercițiile și condițiile de echipament',['Nr.','Exercițiu','Grupă','Echipament'],rows[:37],[1,9,3.5,4.5])
        self.d.add_page_break()
        self.table('C.1','',['Nr.','Exercițiu','Grupă','Echipament'],rows[37:],[1,9,3.5,4.5],continuation=True)
        self.heading('ANEXA D')
        self.caption('Capturi ale interfeței GetFit')
        self.para('Capturile au fost realizate în Chromium, cu date fictive și motorul local al aplicației. Ele documentează ecranele și nu constituie un studiu cu participanți sau o măsurare pe un telefon fizic.')
        self.figure('screens-program','D.1','Propunerea variantelor și programul selectat',height=17.7)
        self.d.add_page_break()
        self.para('Figura D.2 prezintă consemnarea seriilor și recomandarea de ajustare. Dificultatea și greutatea din exemplu sunt date fictive, folosite pentru verificarea fluxului de confirmare.')
        self.figure('screens-adaptation','D.2','Jurnalul și recomandarea explicată',height=17.7)
        self.d.add_page_break()
        self.para('Figura D.3 prezintă un meniu salvat și o rețetă deschisă. Informațiile sunt încărcate din catalogul local importat din documentul furnizat pentru proiect.')
        self.figure('screens-nutrition','D.3','Meniul și rețeta cu fotografie, ingrediente și preparare',height=17.7)

    def fill_toc(self):
        for level,text,name in self.headings:
            p=self.d.add_paragraph(style='ContentsGetFit')
            p.paragraph_format.left_indent=Cm(.65 if level==2 else 0)
            p.paragraph_format.first_line_indent=Cm(0)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(17.9),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
            h=OxmlElement('w:hyperlink');h.set(qn('w:anchor'),name)
            r=OxmlElement('w:r');rp=OxmlElement('w:rPr');fonts=OxmlElement('w:rFonts');fonts.set(qn('w:ascii'),'Times New Roman');fonts.set(qn('w:hAnsi'),'Times New Roman');rp.append(fonts)
            sz=OxmlElement('w:sz');sz.set(qn('w:val'),'24');rp.append(sz);r.append(rp)
            t=OxmlElement('w:t');t.text=text;r.append(t);h.append(r);p._p.append(h)
            font(p.add_run('\t'))
            field_nodes(p,' PAGEREF '+name+' \\h ',str(self.pages.get(text,1)))
            self.toc_marker._p.addprevious(p._p)

    def save(self):
        self.body();self.bibliography();self.appendices();self.fill_toc()
        target=OUT/'GetFit-Raport-Proiect-de-An.docx';self.d.save(target)
        prefs='<data data-version="3" zotero-version="7.0.15"><session id="GETFIT26"/><style id="http://www.zotero.org/styles/ieee" locale="en-US" hasBibliography="1" bibliographyStyleHasBeenSet="1"/><prefs><pref name="fieldType" value="Field"/><pref name="automaticJournalAbbreviations" value="true"/></prefs></data>'
        custom=ET.Element('{http://schemas.openxmlformats.org/officeDocument/2006/custom-properties}Properties',nsmap={None:'http://schemas.openxmlformats.org/officeDocument/2006/custom-properties','vt':'http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes'})
        for i in range(0,len(prefs),250):
            v=ET.SubElement(custom,'{http://schemas.openxmlformats.org/officeDocument/2006/custom-properties}property',fmtid='{D5CDD505-2E9C-101B-9397-08002B2CF9AE}',pid=str(i//250+2),name='ZOTERO_PREF_'+str(i//250+1))
            ET.SubElement(v,'{http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes}lpwstr').text=prefs[i:i+250]
        with zipfile.ZipFile(target) as z:files={n:z.read(n) for n in z.namelist()}
        files['docProps/custom.xml']=ET.tostring(custom,xml_declaration=True,encoding='UTF-8',standalone=True)
        types=ET.fromstring(files['[Content_Types].xml']);ns='http://schemas.openxmlformats.org/package/2006/content-types'
        if not any(e.get('PartName')=='/docProps/custom.xml' for e in types):ET.SubElement(types,'{'+ns+'}Override',PartName='/docProps/custom.xml',ContentType='application/vnd.openxmlformats-officedocument.custom-properties+xml')
        files['[Content_Types].xml']=ET.tostring(types,xml_declaration=True,encoding='UTF-8',standalone=True)
        rels=ET.fromstring(files['_rels/.rels']);rn='http://schemas.openxmlformats.org/package/2006/relationships'
        if not any(e.get('Type','').endswith('/custom-properties') for e in rels):ET.SubElement(rels,'{'+rn+'}Relationship',Id='rIdGetFitCustom',Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties',Target='docProps/custom.xml')
        files['_rels/.rels']=ET.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
        with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
            for n,b in files.items():z.writestr(n,b)
        (OUT/'document-structure.json').write_text(json.dumps({'headings':self.headings,'figures':self.figures,'tables':self.table_log,'citations':self.citation_index,'sources':len(self.csl['entries']),'formulae_unique':len(self.math)},ensure_ascii=False,indent=2))
        print(target,flush=True)

if __name__=='__main__':
    pages=json.loads((OUT/'toc-pages.json').read_text()) if (OUT/'toc-pages.json').exists() else {}
    Report(pages).save()
