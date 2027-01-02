"""Render coordinated A4 worksheets and teacher materials from lesson.json.
No pilot-specific question counts, slide numbers or task ids are embedded here.
"""
import argparse,json,html,re,uuid,io,copy
from pathlib import Path
from lesson_locale import locale, choose, stem, document_language
from document_locale import label as msg, count_en, test_directions_en, write_english_guide
from teacher_format import document_formats,has_expanded_teacher,validate_teacher_content
from zipfile import ZipFile,ZIP_DEFLATED
from xml.etree import ElementTree as ET
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ROW_HEIGHT_RULE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether,Flowable,CondPageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor as _HexColor,white
def HexColor(s):return _HexColor("#"+s if len(s)==6 else s)
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1];FONT=ROOT/'assets/fonts'
INK='302D2B';CORAL='C84A3F';BORDER='E9B8AF';MUTED='766B66';PALE='FFF8F4'
DIFFICULTIES={'basic':'Базовый уровень','advanced':'Чуть сложнее','high':'Высокий уровень'}
def difficulty(lesson, level):
 return msg(lesson,DIFFICULTIES[level]) if level in DIFFICULTIES else ''

PAGE_W,PAGE_H=595.2756,841.8898;M=42.52;CONTENT=PAGE_W-2*M
pdfmetrics.registerFont(TTFont('Nunito',str(FONT/'Nunito-Regular.ttf')))
pdfmetrics.registerFont(TTFont('NunitoB',str(FONT/'Nunito-Bold.ttf')))
pdfmetrics.registerFont(TTFont('LessonSymbols',str(FONT/'LessonSymbols-Regular.ttf')))
MATH_SYMBOLS=set('∧∨⊕→↔⇒⇔≠≡∈∩∪')
pdfmetrics.registerFontFamily('Nunito',normal='Nunito',bold='NunitoB',italic='Nunito',boldItalic='NunitoB')
ST={
 'body':ParagraphStyle('body',fontName='Nunito',fontSize=11.3,leading=14.8,textColor=HexColor(INK),spaceAfter=5.5),
 'small':ParagraphStyle('small',fontName='Nunito',fontSize=9.2,leading=12.5,textColor=HexColor(MUTED),spaceAfter=6),
 'title':ParagraphStyle('title',fontName='NunitoB',fontSize=21,leading=25,textColor=HexColor('000000'),spaceAfter=9),
 'h':ParagraphStyle('h',fontName='NunitoB',fontSize=14.2,leading=18,textColor=HexColor(CORAL),spaceBefore=7,spaceAfter=8),
 'label':ParagraphStyle('label',fontName='NunitoB',fontSize=11.3,leading=15,textColor=HexColor(CORAL),spaceAfter=5),
 'cell':ParagraphStyle('cell',fontName='Nunito',fontSize=10.5,leading=13.8,textColor=HexColor(INK)),
 'cellh':ParagraphStyle('cellh',fontName='NunitoB',fontSize=10.4,leading=13.5,textColor=HexColor(CORAL))}
for _name in ['title','h','label']:ST[_name].keepWithNext=True
ST['body'].allowWidows=0
ST['body'].allowOrphans=0

def markup(s):
 return ''.join('<br/>' if c=='\n' else '<font name="LessonSymbols">'+html.escape(c)+'</font>' if c in MATH_SYMBOLS else html.escape(c) for c in str(s))

def para(s,style='body'):
 return Paragraph(markup(s),ST[style])

class AnswerLines(Flowable):
 def __init__(self,n):super().__init__();self.n=n
 def wrap(self,w,h):self.width=w;self.height=self.n*20;return w,self.height
 def draw(self):
  self.canv.setStrokeColor(HexColor(BORDER));self.canv.setLineWidth(.55);self.canv.setDash(2.5,2.5)
  for i in range(self.n):self.canv.line(0,self.height-(i+1)*20+3,self.width,self.height-(i+1)*20+3)
  self.canv.setDash()

class Card(Flowable):
 def __init__(self,title,children):super().__init__();self.title=title;self.children=children
 def wrap(self,w,h):
  self.width=w;self.titlep=para(self.title,'h');self.tw,self.th=self.titlep.wrap(w-28,1000);self.parts=[];height=self.th+25
  for f in self.children:
   fw,fh=f.wrap(w-28,10000);self.parts.append((f,fh));height+=fh+5
  self.height=height+12;return w,self.height
 def draw(self):
  c=self.canv;c.setStrokeColor(HexColor(BORDER));c.setLineWidth(.8);c.roundRect(0,0,self.width,self.height,9,stroke=1,fill=0)
  y=self.height-12-self.th;self.titlep.drawOn(c,14,y)
  c.setStrokeColor(HexColor(BORDER));c.line(0,y-7,self.width,y-7);y-=18
  for f,h in self.parts:f.drawOn(c,14,y-h);y-=h+5

class Crossword(Flowable):
 def __init__(self,cw,solved=False):super().__init__();self.cw=cw;self.solved=solved
 def wrap(self,w,h):
  self.cell=min(18,w/len(self.cw['grid'][0]));self.width=len(self.cw['grid'][0])*self.cell;self.height=len(self.cw['grid'])*self.cell;return self.width,self.height
 def draw(self):
  c=self.canv;starts={(p['r'],p['c']):p['number'] for p in self.cw['placements']}
  for r,row in enumerate(self.cw['grid']):
   for col,ch in enumerate(row):
    x=col*self.cell;y=self.height-(r+1)*self.cell
    c.setFillColor(white if ch else HexColor('F1EBE8'));c.setStrokeColor(HexColor(BORDER));c.setLineWidth(.45);c.rect(x,y,self.cell,self.cell,stroke=1,fill=1)
    if (r,col) in starts:c.setFont('Nunito',7);c.setFillColor(HexColor(CORAL));c.drawString(x+1.5,y+self.cell-6,str(starts[r,col]))
    if self.solved and ch:c.setFont('NunitoB',11);c.setFillColor(HexColor(INK));c.drawCentredString(x+self.cell/2,y+3.4,ch)

def pdf_table(b,width=CONTENT-28):
 headers=b['header'];rows=[headers]+b['rows'];weights=b.get('widths',[1]*len(headers));ws=[width*x/sum(weights) for x in weights]
 data=[[para(v,'cellh' if i==0 else 'cell') for v in row] for i,row in enumerate(rows)]
 minimum=b.get('row_min_heights',[24]*len(rows))
 assert len(minimum)==len(rows) and all(isinstance(x,(int,float)) and x>0 for x in minimum)
 t=Table(data,colWidths=ws,repeatRows=1,hAlign='LEFT',minRowHeights=minimum)
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor(PALE)),('GRID',(0,0),(-1,-1),.45,HexColor(BORDER)),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
 return t

def pdf_blocks(bs,L,width=CONTENT-28):
 fs=[]
 for b in bs:
  k=b['kind']
  if k=='text':fs.append(para(b['text']))
  elif k=='table':fs.append(pdf_table(b,width))
  elif k=='response':
   if b.get('label'):fs.append(para(b['label'],'small'))
   fs.append(AnswerLines(b.get('lines',2)))
  elif k=='code':
   t=Table([[para(b['text'].replace(' ','\u00a0'))]],colWidths=[width]);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),HexColor(PALE)),('BOX',(0,0),(-1,-1),.5,HexColor(BORDER)),('LEFTPADDING',(0,0),(-1,-1),12),('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),10)]));fs.append(t)
  elif k=='crossword':
   fs.append(Crossword(L['crossword']))
   for name,dr in [(msg(L,'По горизонтали'),0),(msg(L,'По вертикали'),1)]:
    fs.append(para(name,'label'))
    for p in L['crossword']['placements']:
     if p['dr']==dr:fs.append(para(f"{p['number']}. {p['clue']}",'small'))
  else:raise ValueError(k)
 return fs

def document_header(L,kind):
 text=choose(L,f"{L['subject']} · {L['grade']} класс",f"{L['subject']} · Grade {L['grade']}")
 if L.get('series') and kind in {msg(L,'Конспект преподавателя'),msg(L,'Развёрнутое объяснение'),msg(L,'Ответы и критерии')}:
  text+=choose(L,f" · часть {L['series']['index']} из {L['series']['count']}",f" · Part {L['series']['index']} of {L['series']['count']}")
 return text

def base_doc(L,kind):
 d=Document();s=d.sections[0];s.page_width=Cm(21);s.page_height=Cm(29.7)
 s.header_distance=Cm(.65);s.footer_distance=Cm(.65);s.top_margin=Cm(1.5);s.bottom_margin=Cm(1.5);s.left_margin=Cm(1.5);s.right_margin=Cm(1.5)
 for name,size,color,bold in [('Normal',11.3,INK,False),('Title',21,'000000',True),('Heading 1',14.2,CORAL,True),('Heading 2',11.3,CORAL,True)]:
  st=d.styles[name];st.font.name='Nunito';st.font.size=Pt(size);st.font.bold=bold;st.font.color.rgb=RGBColor.from_string(color)
  st.paragraph_format.line_spacing=Pt(14.8);st.paragraph_format.space_after=Pt(4);st.paragraph_format.space_before=Pt(0)
  if name!='Normal':st.paragraph_format.keep_with_next=True
  pr=st.element.find(qn('w:pPr'))
  if pr is not None:
   for e in list(pr):
    if e.tag==qn('w:pBdr'):pr.remove(e)
  rp=st.element.find(qn('w:rPr'))
  if rp is not None:
   rf=rp.find(qn('w:rFonts'))
   if rf is not None:
    for key in list(rf.attrib):
     if 'Theme' in key or 'theme' in key:del rf.attrib[key]
 small=d.styles.add_style('Lesson Small',1);small.font.name='Nunito';small.font.size=Pt(9.5);small.font.color.rgb=RGBColor.from_string(MUTED);small.paragraph_format.line_spacing=Pt(12.8);small.paragraph_format.space_after=Pt(4)
 if locale(L)=='en':
  # The template sets default text language; also mark the document itself for accessibility.
  d.core_properties.language=document_language(L);d.core_properties.title=L['topic']+' — '+kind;d.core_properties.author='Lesson Pack'
  for lang in d.styles.element.iter(qn('w:lang')):lang.set(qn('w:val'),document_language(L))
 h=s.header.paragraphs[0];h.text=document_header(L,kind);h.runs[0].font.size=Pt(8);h.runs[0].font.color.rgb=RGBColor.from_string(MUTED)
 f=s.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.RIGHT;f.add_run(kind+' · ').font.size=Pt(8)
 el=OxmlElement('w:fldSimple');el.set(qn('w:instr'),'PAGE');f._p.append(el)
 return d

def dp(d,s,style=None,bold=None):
 p=d.add_paragraph(style=style);p.add_run(s).bold=bold;return p

def borders(t,color=BORDER):
 pr=t._tbl.tblPr;b=OxmlElement('w:tblBorders')
 for side in ['top','left','bottom','right','insideH','insideV']:
  e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),color);b.append(e)
 pr.append(b)

def dt(d,b):
 t=d.add_table(rows=1,cols=len(b['header']));t.autofit=False
 weights=b.get('widths',[1]*len(b['header']));ws=[18*x/sum(weights) for x in weights]
 for i,w in enumerate(ws):t.columns[i].width=Cm(w)
 for i,row in enumerate([b['header']]+b['rows']):
  cells=t.rows[0].cells if i==0 else t.add_row().cells
  for j,v in enumerate(row):
   cells[j].width=Cm(ws[j]);p=cells[j].paragraphs[0];p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
   run=p.add_run(str(v));run.font.size=Pt(10.3);run.bold=i==0
   if i==0:
    run.font.color.rgb=RGBColor.from_string(CORAL);sh=OxmlElement('w:shd');sh.set(qn('w:fill'),PALE);cells[j]._tc.get_or_add_tcPr().append(sh)
  t.rows[i]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
  if b.get('row_min_heights'):
   assert len(b['row_min_heights'])==len(b['rows'])+1
   t.rows[i].height=Pt(b['row_min_heights'][i]);t.rows[i].height_rule=WD_ROW_HEIGHT_RULE.AT_LEAST
 borders(t);d.add_paragraph().paragraph_format.space_after=Pt(1);return t

def dblocks(d,bs,L,solved=False):
 for b in bs:
  k=b['kind']
  if k=='text':dp(d,b['text'])
  elif k=='table':dt(d,b)
  elif k=='response':
   if b.get('label'):dp(d,b['label'])
   for _ in range(b.get('lines',2)):
    p=dp(d,' ');p.paragraph_format.line_spacing=1;p.paragraph_format.space_after=Pt(7)
    pr=p._p.get_or_add_pPr();bdr=OxmlElement('w:pBdr')
    for side in ['bottom','between']:
     bot=OxmlElement('w:'+side);bot.set(qn('w:val'),'dotted');bot.set(qn('w:sz'),'4');bot.set(qn('w:color'),BORDER);bdr.append(bot)
    pr.append(bdr)
  elif k=='code':
   for line in b['text'].splitlines():
    p=dp(d,line);p.paragraph_format.space_after=Pt(1);p.paragraph_format.keep_with_next=True
    p.runs[0].font.name='Courier New';p.runs[0].font.size=Pt(11)
   d.add_paragraph()
  elif k=='crossword':
   g=L['crossword']['grid'];t=d.add_table(rows=len(g),cols=len(g[0]));t.autofit=False
   starts={(p['r'],p['c']):p['number'] for p in L['crossword']['placements']}
   for c in t.columns:c.width=Cm(.47)
   for i,row in enumerate(t.rows):
    row.height=Cm(.47);row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
    for j,c in enumerate(row.cells):
     c.width=Cm(.47);m=OxmlElement('w:tcMar')
     for side in ['top','bottom','left','right']:
      el=OxmlElement('w:'+side);el.set(qn('w:w'),'0');el.set(qn('w:type'),'dxa');m.append(el)
     c._tc.get_or_add_tcPr().append(m);p=c.paragraphs[0];p.paragraph_format.space_after=Pt(0);p.paragraph_format.space_before=Pt(0);p.paragraph_format.line_spacing=1
     if not g[i][j]:sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'F1EBE8');c._tc.get_or_add_tcPr().append(sh)
     if (i,j) in starts and not solved:
      rr=p.add_run(str(starts[i,j]));rr.font.size=Pt(7)
     if solved and g[i][j]:
      rr=p.add_run(g[i][j]);rr.font.size=Pt(11);rr.bold=True;p.alignment=WD_ALIGN_PARAGRAPH.CENTER
   borders(t)
   for title,dr in ([] if b.get('only_grid') else [(msg(L,'По горизонтали'),0),(msg(L,'По вертикали'),1)]):
    dp(d,title,'Heading 2')
    for p in L['crossword']['placements']:
     if p['dr']==dr:dp(d,f"{p['number']}. {p['clue']}")
  else:raise ValueError(k)

def save_doc(d,path):
 # Split only simple text runs; preserve fields, drawings and line breaks intact.
 for run in list(d.element.iter(qn('w:r'))):
  children=[x for x in run if x.tag!=qn('w:rPr')]
  if len(children)!=1 or children[0].tag!=qn('w:t'):continue
  value=children[0].text or ''
  if not any(c in MATH_SYMBOLS for c in value):continue
  chunks=[]
  for char in value:
   mathematical=char in MATH_SYMBOLS
   if chunks and chunks[-1][0]==mathematical:chunks[-1][1]+=char
   else:chunks.append([mathematical,char])
  parent=run.getparent();index=parent.index(run)
  for mathematical,text in chunks:
   new=copy.deepcopy(run);node=new.find(qn('w:t'));node.text=text;node.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
   if mathematical:
    props=new.find(qn('w:rPr'))
    if props is None:props=OxmlElement('w:rPr');new.insert(0,props)
    fonts=props.find(qn('w:rFonts'))
    if fonts is None:fonts=OxmlElement('w:rFonts');props.insert(0,fonts)
    for key in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+key),'Lesson Symbols')
   parent.insert(index,new);index+=1
  parent.remove(run)
 d.save(path)
 # Embedded OFL fonts preserve editable text in Office; PDF still carries its own fonts.
 ns='http://schemas.openxmlformats.org/wordprocessingml/2006/main';rn='http://schemas.openxmlformats.org/officeDocument/2006/relationships';pn='http://schemas.openxmlformats.org/package/2006/relationships'
 with ZipFile(path) as z:files={n:z.read(n) for n in z.namelist()}
 ft=ET.fromstring(files['word/fontTable.xml']);rels=ET.Element('{'+pn+'}Relationships')
 for family,name,file,rid,suffix in [('Nunito','Regular','Nunito-Regular.ttf','rIdNunitoRegular','66'),('Nunito','Bold','Nunito-Bold.ttf','rIdNunitoBold','67'),('Lesson Symbols','Regular','LessonSymbols-Regular.ttf','rIdLessonSymbols','68')]:
  if name=='Regular':font=ET.SubElement(ft,'{'+ns+'}font',{'{'+ns+'}name':family})
  key=uuid.UUID('9bbd40ca-77ca-4c50-858e-11889af923'+suffix)
  data=bytearray((FONT/file).read_bytes());k=key.bytes[::-1]
  for i in range(32):data[i]^=k[i%16]
  target='fonts/'+file.replace('.ttf','.odttf');files['word/'+target]=bytes(data)
  ET.SubElement(font,'{'+ns+'}embed'+name,{'{'+rn+'}id':rid,'{'+ns+'}fontKey':'{'+str(key).upper()+'}'})
  ET.SubElement(rels,'{'+pn+'}Relationship',{'Id':rid,'Type':rn+'/font','Target':target})
 files['word/fontTable.xml']=ET.tostring(ft,encoding='utf-8',xml_declaration=True);files['word/_rels/fontTable.xml.rels']=ET.tostring(rels,encoding='utf-8',xml_declaration=True)
 ct=ET.fromstring(files['[Content_Types].xml']);ET.SubElement(ct,'{http://schemas.openxmlformats.org/package/2006/content-types}Default',{'Extension':'odttf','ContentType':'application/vnd.openxmlformats-officedocument.obfuscatedFont'});files['[Content_Types].xml']=ET.tostring(ct,encoding='utf-8',xml_declaration=True)
 with ZipFile(path,'w',ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(n,b)
 # Normalize the OPC package after adding font relationships.
 Document(path).save(path)

def pdfwrite(path,story,L,kind):
 def page(c,d):
  c.setFont('Nunito',8);c.setFillColor(HexColor(MUTED));c.drawString(M,PAGE_H-27,document_header(L,kind))
  c.drawRightString(PAGE_W-M,24,f'{kind} · {d.page}')
 doc=SimpleDocTemplate(str(path),pagesize=(PAGE_W,PAGE_H),rightMargin=M,leftMargin=M,topMargin=42,bottomMargin=38,title=L['topic']+' — '+kind,author=msg(L,'Учебный комплект'),lang=document_language(L) if locale(L)=='en' else None)
 doc.build(story,onFirstPage=page,onLaterPages=page)

def write_pair(out,name,story,d,L,kind):
 formats=document_formats(L)
 if 'docx' in formats:save_doc(d,out/(name+'.docx'))
 if 'pdf' in formats:pdfwrite(out/(name+'.pdf'),story,L,kind)

def expanded_teacher(L,out):
 if not has_expanded_teacher(L):return
 validate_teacher_content(L)
 fs=[];d=base_doc(L,msg(L,'Развёрнутое объяснение'))
 for name,leading in [('Title',26),('Heading 1',18),('Heading 2',15)]:d.styles[name].paragraph_format.line_spacing=Pt(leading)
 def add(text,style='body'):
  fs.append(para(text,style));dp(d,text,{'title':'Title','h':'Heading 1','label':'Heading 2','small':'Lesson Small'}.get(style))
 add(L['topic'],'title');add(msg(L,'Развёрнутое объяснение по слайдам'),'label')
 add(msg(L,'Готовый рассказ для теоретической части. Краткий конспект помогает ориентироваться на занятии; разбор тетради и материалы к завершению занятия находятся в нём. Самостоятельная работа начинается после всей презентации.'),'small')
 if L.get('series',{}).get('part_focus'):add(msg(L,'Содержание этой части: ')+L['series']['part_focus'],'small')
 for phase in L['phases']:
  if phase.get('kind')!='theory':continue
  for sid in phase['slide_ids']:
   slide=next(s for s in L['slides'] if s['id']==sid)
   fs.append(CondPageBreak(100));add(choose(L,f"Слайд {slide['n']}. {slide['title']}",f"Slide {slide['n']}. {slide['title']}"),'h')
   for step in phase['steps']:
    if sid not in step['slide_ids']:continue
    for text in step['expanded_say'].split('\n'):
     if text.strip():add(text)
    for qa in step.get('qa',[]):add(msg(L,'Вопрос: ')+qa['question'],'label');add(msg(L,'Возможный ответ: ')+qa['expected'])
   add(msg(L,'Что записать ученикам'),'label')
   if slide['student_notes']:
    for note in slide['student_notes']:add(note)
   else:add(msg(L,'Дополнительная запись на этом слайде не требуется.'),'small')
 write_pair(out,stem(L,'expanded'),fs,d,L,msg(L,'Развёрнутое объяснение'))

def student(L,out):
 fs=[];d=base_doc(L,msg(L,'Рабочая тетрадь'));ts={t['id']:t for t in L['tasks']}
 for i,ids in enumerate(L['student_pages']):
  if i:fs.append(PageBreak());d.add_page_break()
  if i==0:
   fs.append(para(L['topic'],'title'));dp(d,L['topic'],'Title')
  page_ref=choose(L,f"{L['grade']} класс · задания {', '.join(x[1:] for x in ids)}",f"Grade {L['grade']} · {'Task' if len(ids) == 1 else 'Tasks'} {', '.join(x[1:] for x in ids)}")
  fs.append(para(page_ref,'small'));dp(d,page_ref,'Lesson Small')
  if i==0:
   who=msg(L,'Фамилия и имя __________________________________  Дата ______________')
   fs.extend([para(who,'small'),Spacer(1,4)]);dp(d,who)
  for tid in ids:
   t=ts[tid];hint=msg(L,'Дополнительное закрепление · ')+t.get('mode',msg(L,'по темпу класса')) if t.get('role')=='extension' else ''
   level=difficulty(L,t.get('difficulty'))
   blocks=t['blocks'];children=([para(level,'small')] if level else [])+([para(hint,'small')] if hint else [])+pdf_blocks(blocks,L)
   fs.append(Card(tid[1:]+'. '+t['title'],children));fs.append(Spacer(1,13))
   # The editable version uses a clean coral heading and task boundary; content remains native.
   p=dp(d,tid[1:]+'. '+t['title'],'Heading 1');pr=p._p.get_or_add_pPr();b=OxmlElement('w:pBdr');e=OxmlElement('w:bottom');e.set(qn('w:val'),'single');e.set(qn('w:sz'),'6');e.set(qn('w:color'),BORDER);b.append(e);pr.append(b)
   if level:dp(d,level,'Lesson Small')
   if hint:dp(d,hint,'Lesson Small')
   dblocks(d,blocks,L)
 write_pair(out,stem(L,'workbook'),fs,d,L,msg(L,'Рабочая тетрадь'))

def teacher_theory_flow(L,out):
 fs=[];d=base_doc(L,msg(L,'Конспект преподавателя'))
 for name,line,before,after in [('Title',26,10,8),('Heading 1',18,7,6),('Heading 2',15,4,4)]:
  fmt=d.styles[name].paragraph_format;fmt.line_spacing=Pt(line);fmt.space_before=Pt(before);fmt.space_after=Pt(after)
 def add(s,style='body',keep_next=False):
  st=ParagraphStyle('theory-teacher-'+style,parent=ST[style],spaceAfter=3.5 if style=='body' else ST[style].spaceAfter)
  if keep_next:st.keepWithNext=True
  fs.append(Paragraph(markup(s),st));p=dp(d,s,{'title':'Title','h':'Heading 1','label':'Heading 2','small':'Lesson Small'}.get(style))
  if keep_next:p.paragraph_format.keep_with_next=True
 add(L['topic'],'title')
 subtitle=choose(L,f"{L['grade']} класс · {L['duration_minutes']} минут",f"Grade {L['grade']} · {count_en(L['duration_minutes'], 'minute')}")
 if L.get('series'):
  series=L['series'];subtitle+=choose(L,f" · занятие {series['index']} из {series['count']}",f" · Lesson {series['index']} of {series['count']}")
 add(subtitle,'label')
 if L.get('series',{}).get('part_focus'):add(msg(L,'Содержание этой части: ')+L['series']['part_focus'])
 if L.get('series',{}).get('title_mode')=='distinct_lessons':add(msg(L,'Общий раздел: ')+L['series']['topic'],'small')
 add(L.get('teacher_intro',msg(L,'Цель: ')+'; '.join(L['goals'])+'.'))
 if L.get('source_notes'):add(msg(L,'Источники и дополнения: ')+L['source_notes'],'small')
 if L.get('series',{}).get('previous_learning'):add(msg(L,'Опора на предыдущее занятие: ')+'; '.join(L['series']['previous_learning']),'small')
 slides={s['id']:s for s in L['slides']}
 for phase in L['phases']:
  fs.extend([Spacer(1,12),CondPageBreak(140)]);add(phase['title'],'title')
  if phase['kind']=='theory':
   for sid in phase['slide_ids']:
    slide=slides[sid];add(choose(L,f"Слайд {slide['n']}. {slide['title']}",f"Slide {slide['n']}. {slide['title']}"),'h')
    add(msg(L,'Что рассказать'),'label')
    for step in phase['steps']:
     if sid not in step['slide_ids']:continue
     for text in step['say'].split('\n'):add(text)
     for q in step.get('qa',[]):add(msg(L,'Вопрос: ')+q['question'],'small');add(msg(L,'Ожидаемый ответ: ')+q['expected'],'small')
    add(msg(L,'Что записать ученикам'),'label')
    notes=slide['student_notes']
    if notes:
     for note in notes:add(note)
    else:add(msg(L,'Дополнительная запись на этом слайде не требуется.'),'small')
  else:
   if phase['task_ids']:
    add(msg(L,'Рабочая тетрадь: ')+', '.join(choose(L,f"задание {x[1:]}, с. {L['task_pages'][x]}",f"task {x[1:]}, p. {L['task_pages'][x]}") for x in phase['task_ids']),'small')
   for step in phase['steps']:
    if step.get('cue'):add(step['cue'],'h')
    for tid in step.get('task_ids',[]):
     task=next(t for t in L['tasks'] if t['id']==tid);ref=task.get('teaching_reference')
     if ref:
      nums=sorted({slides[sid]['n'] for sid in ref.get('slide_ids',[])})
      groups=[];start=end=None
      for n in nums+[None]:
       if start is None:start=end=n
       elif n is not None and n==end+1:end=n
       else:
        groups.append(str(start) if start==end else f'{start}–{end}');start=end=n
      where=(msg(L,'слайд ') if len(nums)==1 else msg(L,'слайды '))+', '.join(groups) if nums else ''
      if ref.get('prior_note'):where+=('; ' if where else '')+ref['prior_note']
      add(choose(L,f"Опора №{tid[1:]}: {where} — {ref['label']}.",f"Teaching reference for task {tid[1:]}: {where} — {ref['label']}."),'small',keep_next=True)
    for text in step['say'].split('\n'):add(text)
    for q in step.get('qa',[]):add(msg(L,'Вопрос: ')+q['question'],'label');add(msg(L,'Ожидаемый ответ: ')+q['expected'],'small')
    if step.get('support'):add(msg(L,'Помощь: ')+step['support'],'small')
 if L.get('reserve'):
  fs.extend([Spacer(1,10),CondPageBreak(95)]);add(msg(L,'Если основная работа закончена раньше'),'h')
  add(msg(L,'Предложите отдельный лист «Резервные задания»: можно выбрать одно задание по затруднениям или интересу ученика. Это дополнительная практика уже объяснённых способов. Сохраните время на тест; резерв не обязателен для всех. Ответы и критерии — в общем ключе.'),'small')
 if L.get('glossary'):
  fs.extend([Spacer(1,15),CondPageBreak(120)]);add(msg(L,'Словарь преподавателя'),'title')
  for term in L['glossary']:
   entry_start=len(fs);paragraph_start=len(d.paragraphs)
   add(term['term'],'h');add(term['definition']);add(msg(L,'Пример: ')+term['example'],'small')
   if term.get('distinction'):add(msg(L,'Различие: ')+term['distinction'],'small')
   entry=fs[entry_start:];del fs[entry_start:];fs.append(KeepTogether(entry))
   paragraphs=d.paragraphs[paragraph_start:]
   for paragraph in paragraphs:paragraph.paragraph_format.keep_together=True
   for paragraph in paragraphs[:-1]:paragraph.paragraph_format.keep_with_next=True
   paragraphs[-1].paragraph_format.keep_with_next=False
 if L.get('homework',{}).get('tasks'):
  fs.extend([Spacer(1,15),CondPageBreak(120)]);add(msg(L,'Домашнее задание'),'title')
  add(msg(L,'Выдайте отдельный лист «Домашнее задание».'))
  if L['homework'].get('intro'):add(L['homework']['intro'])
  for i,t in enumerate(L['homework']['tasks'],1):add(f"{i}. {t['title']}",'small')
  add(msg(L,'Решения и критерии находятся в учительском файле «Ответы и критерии».'),'small')
 if L.get('next_topic') and L.get('next_reports'):
  report_start=len(fs);word_start=len(d.paragraphs)
  fs.extend([Spacer(1,15),CondPageBreak(120)]);add(msg(L,'Доклады к следующему занятию'),'title')
  add(msg(L,'Тема следующего занятия: ')+L['next_topic'],'label')
  if L.get('next_lesson_focus'):add(msg(L,'На следующем занятии: ')+L['next_lesson_focus'],'small')
  for i,report in enumerate(L['next_reports'],1):
   add(f"{i}. {report['title']}",'h');add(report['focus'])
   if report.get('example'):add(msg(L,'Можно показать: ')+report['example'],'small')
  group=fs[report_start:];del fs[report_start:];fs.append(KeepTogether(group))
  for paragraph in d.paragraphs[word_start:-1]:paragraph.paragraph_format.keep_with_next=True
 write_pair(out,stem(L,'teacher'),fs,d,L,msg(L,'Конспект преподавателя'))

def teacher(L,out):
 if L.get('lesson_flow')=='theory_then_workbook':return teacher_theory_flow(L,out)
 fs=[];d=base_doc(L,msg(L,'Конспект преподавателя'))
 def add(s,style='body',keep_next=False):
  st=ParagraphStyle('teacher-'+style,parent=ST[style],spaceAfter=3.5 if style=='body' else ST[style].spaceAfter)
  if keep_next:st.keepWithNext=True
  fs.append(Paragraph(markup(s),st));paragraph=dp(d,s,{'title':'Title','h':'Heading 1','label':'Heading 2','small':'Lesson Small'}.get(style))
  if keep_next:paragraph.paragraph_format.keep_with_next=True
 add(L['topic'],'title');add(choose(L,f"Подробный сценарий · {L['grade']} класс · {L['duration_minutes']} минут",f"Lesson plan · Grade {L['grade']} · {count_en(L['duration_minutes'], 'minute')}"),'label')
 add(L.get('teacher_intro',msg(L,'Цель занятия: ')+ '; '.join(L['goals'])+'.'))
 add(msg(L,'Что подготовить'),'h')
 for s in [msg(L,'Проектор с PowerPoint или локальным PDF; доступ к сети для основной части не нужен.'),msg(L,'На каждого: рабочая тетрадь, один из вариантов теста, ручка. Учителю: ключ и критерии.'),msg(L,'Необходимые предпосылки: ')+ '; '.join(L['prerequisites'])+'.']:add(s)
 add(msg(L,'Основа и границы'),'h')
 add(L['source_mode']+'. '+L.get('source_notes',''))
 for s in L['assumptions']:add(s,'small')
 add(msg(L,'Результаты'),'h')
 for x in L['outcomes']:add(x['section']+' · '+x['action'])
 fs.append(PageBreak());d.add_page_break();add(msg(L,'Маршрут пары'),'title')
 rows=[]
 for p in L['phases']:
  nums=[int(x[1:]) for x in p['slide_ids']];sr=str(nums[0]) if len(nums)==1 else f'{nums[0]}–{nums[-1]}'
  refs=', '.join(choose(L,f"{x[1:]} (с. {L['task_pages'][x]})",f"{x[1:]} (p. {L['task_pages'][x]})")+(msg(L,' доп.') if next(t for t in L['tasks'] if t['id']==x).get('role')=='extension' else '') for x in p['task_ids']) or (msg(L,'Тест') if p.get('kind')=='assessment' else msg(L,'Устно'))
  est=p.get('duration_estimate');tm=f"≈{p['minutes']} ({est[0]}–{est[1]})" if est else str(p['minutes'])
  rows.append([tm,sr,p['title'],refs])
 b={'header':[msg(L,'Ориентир, мин'),msg(L,'Слайды'),msg(L,'Этап'),msg(L,'Задания')],'rows':rows,'widths':[3.4,2.4,6.7,5.5]};fs.append(pdf_table(b,CONTENT));dt(d,b)
 add(msg(L,'Организация работы'),'h');add(L.get('pacing_notes',msg(L,'Учитывайте фактический темп класса. Резерв не входит автоматически в основное время.')))
 for p in L['phases']:
  fs.extend([Spacer(1,18),CondPageBreak(220)]);nums=[str(int(x[1:])) for x in p['slide_ids']]
  add(p['title'],'title');est=p.get('duration_estimate');tm=choose(L,f"Около {p['minutes']} минут; ориентировочно {est[0]}–{est[1]}",f"About {count_en(p['minutes'], 'minute')}; suggested range: {est[0]}–{est[1]}") if est else choose(L,f"Около {p['minutes']} минут",f"About {count_en(p['minutes'], 'minute')}")
  add(tm+choose(L,f" · слайды {', '.join(nums)}",f" · {'slide' if len(nums) == 1 else 'slides'} {', '.join(nums)}"),'label')
  if p['task_ids']:add(msg(L,'Тетрадь: ')+', '.join(choose(L,f"задание {x[1:]}, с. {L['task_pages'][x]}",f"task {x[1:]}, p. {L['task_pages'][x]}") for x in p['task_ids']),'small',keep_next=True)
  if p.get('estimate_basis'):add(msg(L,'Основание оценки: ')+p['estimate_basis'],'small',keep_next=True)
  if 'steps' in p:
   for step in p['steps']:
    add(step['cue'],'h');add(msg(L,'На экране: ')+step['on_screen'],'small',keep_next=True)
    for s in step['say'].split('\n'):add(s)
    for q in step.get('qa',[]):add(msg(L,'Вопрос: ')+q['question'],'label');add(msg(L,'Ожидаемый ответ: ')+q['expected'],'small')
    if step.get('support'):add(msg(L,'Помощь: ')+step['support'],'small')
   for key,label in [('slower',msg(L,'Если нужно больше времени')),('faster',msg(L,'Если справились быстрее')),('shorten',msg(L,'Что можно сократить'))]:
    if p.get('pace',{}).get(key):add(label,'label');add(p['pace'][key],'small')
  else:
   add(msg(L,'Объяснение и реплики'),'h')
   for s in p['say'].split('\n'):add(s)
   add(msg(L,'Как провести'),'h')
   for s in p['actions']:add(s,'small')
  for q in p.get('qa',[]):
   add(msg(L,'Вопрос: ')+q['question'],'label');add(msg(L,'Ожидаемый ответ: ')+q['expected'],'small')
  if p.get('support'):add(msg(L,'Если возникло затруднение'),'label');add(p['support'],'small')
 if L.get('glossary'):
  fs.append(PageBreak());d.add_page_break();add(msg(L,'Словарь преподавателя'),'title');add(msg(L,'Опоры для объяснения и различения близких понятий.'),'small')
  for term in L['glossary']:
   start=len(fs)
   add(term['term'],'h');fs[-1].style=ParagraphStyle('glossary-heading',parent=ST['h'],spaceBefore=3,spaceAfter=3)
   add(term['definition']);add(msg(L,'Пример: ')+term['example'],'small')
   if term.get('distinction'):add(msg(L,'Различие: ')+term['distinction'],'small')
   part=fs[start:];del fs[start:];fs.append(KeepTogether(part))
 write_pair(out,stem(L,'teacher'),fs,d,L,msg(L,'Конспект преподавателя'))

def tests(L,out):
 for letter,qs in L['tests'].items():
  fs=[];d=base_doc(L,msg(L,'Тест ')+letter)
  fs.extend([para(L['topic'],'title'),para(choose(L,f"Вариант {letter} · {L['test_minutes']} минут · {L['test_max_points']} баллов",f"Version {letter} · {count_en(L['test_minutes'], 'minute')} · {count_en(L['test_max_points'], 'point')}"),'label'),para(msg(L,'Фамилия и имя __________________________________'),'small')]);dp(d,L['topic'],'Title');dp(d,choose(L,f"Вариант {letter} · {L['test_minutes']} минут · {L['test_max_points']} баллов",f"Version {letter} · {count_en(L['test_minutes'], 'minute')} · {count_en(L['test_max_points'], 'point')}"));dp(d,msg(L,'Фамилия и имя __________________________________'))
  directions=choose(L,'Выберите один ответ в заданиях с вариантами. В утверждениях отметьте В/Н и объясните. В открытых заданиях дайте краткий полный ответ.',test_directions_en(qs))
  fs.append(para(directions,'small'));dp(d,directions,'Lesson Small')
  broke=False
  for i,q in enumerate(qs,1):
   if q['kind']!='mc' and not broke and i>1 and any(prev['kind']=='mc' for prev in qs[:i-1]):
    fs.append(PageBreak());d.add_page_break();fs.append(para(msg(L,'Вариант ')+letter,'small'));dp(d,msg(L,'Вариант ')+letter,'Lesson Small');broke=True
   points=choose(L,f"{q['points']} "+('балл' if q['points']==1 else 'балла' if q['points'] in (2,3,4) else 'баллов'),count_en(q['points'],'point'))
   heading=f"{i}. {q['stem']} ({points})"
   bits=[para(heading,'label')];dp(d,heading,'Heading 2')
   if q.get('code'):
    bits.extend(pdf_blocks([{'kind':'code','text':q['code']}],L,CONTENT));dblocks(d,[{'kind':'code','text':q['code']}],L)
   if q['kind']=='mc':
    opts=[para(msg(L,'АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩ')[j]+') '+v,'body') for j,v in enumerate(q['options'])]
    ot=Table([opts[j:j+2]+([''] if len(opts[j:j+2])==1 else []) for j in range(0,len(opts),2)],colWidths=[CONTENT/2,CONTENT/2]);ot.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),4)]));bits.append(ot)
    tb=d.add_table(rows=(len(opts)+1)//2,cols=2)
    for j,v in enumerate(q['options']):
     cp=tb.cell(j//2,j%2).paragraphs[0];cp.add_run(msg(L,'АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩ')[j]+') '+v);cp.paragraph_format.space_after=Pt(3)
   else:
    if q['kind']=='tf':bits.append(para(msg(L,'Верно / Неверно. Объяснение:'),'small'));dp(d,msg(L,'Верно / Неверно. Объяснение:'))
    n=q.get('response_lines',3 if q['kind']=='tf' else 4);bits.append(AnswerLines(n));dblocks(d,[{'kind':'response','lines':n}],L)
   fs.extend([KeepTogether(bits),Spacer(1,7)])
  write_pair(out,stem(L,'test',letter),fs,d,L,msg(L,'Тест ')+letter)

def keys(L,out):
 fs=[];d=base_doc(L,msg(L,'Ответы и критерии'))
 def add(s,style='body'):
  fs.append(para(s,style));dp(d,s,{'title':'Title','h':'Heading 1','label':'Heading 2','small':'Lesson Small'}.get(style))
 add(msg(L,'Ответы и критерии'),'title');add(L['topic']+msg(L,' · только для преподавателя'),'small')
 for t in L['tasks']:
  start=len(fs);word_start=len(d.paragraphs)
  add(t['id'][1:]+'. '+t['title'],'h');add(t['answer']);add(msg(L,'Как проверять: ')+t['criterion'],'small')
  if any(b['kind']=='crossword' for b in t['blocks']):
   side=Table([[fs[start+1:],Crossword(L['crossword'],True)]],colWidths=[CONTENT-265,265]);side.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),8)]))
   heading=fs[start];del fs[start:];fs.append(KeepTogether([heading,side]));dblocks(d,[{'kind':'crossword','only_grid':True}],L,solved=True)
  else:
   part=fs[start:];del fs[start:];fs.append(KeepTogether(part))
  ps=d.paragraphs[word_start:]
  for paragraph in ps:
   paragraph.paragraph_format.keep_together=True
  for paragraph in ps[:-1]:paragraph.paragraph_format.keep_with_next=True
  if ps:ps[-1].paragraph_format.keep_with_next=False
 for vi,(letter,qs) in enumerate(L['tests'].items()):
  fs.append(PageBreak());d.add_page_break()
  add(msg(L,'Тест · вариант ')+letter,'title')
  for i,q in enumerate(qs,1):
   if q['kind']=='mc':answer=msg(L,'АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩ')[q['correct']];detail=q['why']
   elif q['kind']=='tf':answer=msg(L,'Верно') if q['correct'] else msg(L,'Неверно');detail=q['why']
   else:answer=q['answer'];detail='; '.join(q['rubric'])
   add(choose(L,f"{i}. {answer} · {q['points']} балл(а)",f"{i}. {answer} · {count_en(q['points'], 'point')}"),'label');add(detail,'small')
 add(msg(L,'Общий принцип оценивания'),'h');add(choose(L,f"Максимум {L['test_max_points']} баллов в каждом варианте. ",f"Each version is worth {count_en(L['test_max_points'], 'point')}. ")+L.get('grading_notes',msg(L,'Баллы указаны у каждого вопроса; открытые ответы оцениваются по критериям.')))
 add(msg(L,'Сопоставимость и обратная связь'),'h');add(L.get('assessment_notes',msg(L,'Сопоставьте проверяемые умения и ошибки по отдельным заданиям, а не только общую сумму баллов.')))
 if L.get('reserve'):
  fs.append(PageBreak());d.add_page_break();add(msg(L,'Ответы к резерву'),'title')
  for r in L['reserve']:
   add(r['title'],'h');add(r['answer'])
   if r.get('criterion'):add(msg(L,'Как проверять: ')+r['criterion'],'small')
 if L.get('homework',{}).get('tasks'):
  fs.append(PageBreak());d.add_page_break();add(msg(L,'Домашнее задание'),'title')
  for i,t in enumerate(L['homework']['tasks'],1):
   add(f"{i}. {t['title']}",'h');add(t['answer']);add(msg(L,'Как проверять: ')+t['criterion'],'small')
 write_pair(out,stem(L,'answers'),fs,d,L,msg(L,'Ответы и критерии'))

def homework(L,out):
 H=L.get('homework',{})
 if not H.get('tasks'):return
 fs=[para(msg(L,'Домашнее задание'),'title'),para(L['topic'],'label')];d=base_doc(L,msg(L,'Домашнее задание'))
 dp(d,msg(L,'Домашнее задание'),'Title');dp(d,L['topic'],'Heading 2')
 if H.get('intro'):fs.append(para(H['intro']));dp(d,H['intro'])
 for i,t in enumerate(H['tasks'],1):
  fs.extend([Card(f"{i}. {t['title']}",pdf_blocks(t['blocks'],L)),Spacer(1,13)])
  dp(d,f"{i}. {t['title']}",'Heading 1');dblocks(d,t['blocks'],L)
 write_pair(out,stem(L,'homework'),fs,d,L,msg(L,'Домашнее задание'))

def reserve(L,out):
 if not L.get('reserve'):return
 fs=[para(msg(L,'Резервные задания'),'title'),para(L['topic'],'label')];d=base_doc(L,msg(L,'Резервные задания'))
 dp(d,msg(L,'Резервные задания'),'Title');dp(d,L['topic'],'Heading 2')
 intro=msg(L,'Для дополнительной практики после основной работы. Выполните задание, выбранное преподавателем.')
 fs.append(para(intro,'small'));dp(d,intro,'Lesson Small')
 for i,r in enumerate(L['reserve'],1):
  label=f"{i}. {r['title']}"
  level=difficulty(L,r.get('difficulty'))
  blocks=([para(level,'small')] if level else [])+pdf_blocks(r['blocks'],L)
  fs.extend([Card(label,blocks),Spacer(1,13)])
  dp(d,label,'Heading 1')
  if level:dp(d,level,'Lesson Small')
  dblocks(d,r['blocks'],L)
 write_pair(out,stem(L,'reserve'),fs,d,L,msg(L,'Резервные задания'))

def write_teacher_guide(L,materials,pack=None):
 materials=Path(materials);pack=Path(pack) if pack is not None else materials.parent
 if locale(L)=='en':return write_english_guide(L,materials,pack)
 prefix=materials.relative_to(pack).as_posix()
 theory_first=L.get('lesson_flow')=='theory_then_workbook'
 def file(name):return (prefix+'/' if prefix!='.' else '')+name
 test_files=', '.join(file('Тест_вариант_'+str(letter)+'.pdf') for letter in L['tests'])
 parts=[
  'КАК ПОЛЬЗОВАТЬСЯ КОМПЛЕКТОМ',
  f"{L['subject']}, {L['grade']} класс. {L['topic']}. Ориентир занятия: {L['duration_minutes']} минут.",
  ('С ЧЕГО НАЧАТЬ\nДля подготовки прочитайте развёрнутое объяснение по слайдам. Во время занятия используйте краткий конспект рядом с презентацией. ' if has_expanded_teacher(L) else 'С ЧЕГО НАЧАТЬ\n')+'Откройте конспект преподавателя и презентацию рядом. Прочитайте объяснения и важные записи для учеников, затем просмотрите тетрадь, тесты и ключи. Фактический темп зависит от группы.',
  'ЧТО ЗДЕСЬ ЕСТЬ\n'
  + f"• Презентация.pptx и Презентация.pdf — {len(L['slides'])} слайдов для показа. PowerPoint можно редактировать; PDF удобно использовать для просмотра и показа с сохранённым оформлением.\n"
  + f"• {file('Конспект_преподавателя.pdf')} — руководство преподавателю: объяснения, последовательность этапов, вопросы и работа с заданиями.\n"
  + f"• {file('Рабочая_тетрадь.pdf')} — {len(L['student_pages'])} страниц заданий для учеников.\n"
  + f"• Самостоятельный контроль: {test_files}. На выполнение предусмотрено {L['test_minutes']} минут; каждый ученик получает один вариант.\n"
  + f"• {file('Ответы_и_критерии.pdf')} — решения и оценивание, только для преподавателя.\n"
  + (f"• {file('Резервные_задания.pdf')} — дополнительная работа, если она нужна по темпу группы.\n" if L.get('reserve') else '')
  + (f"• {file('Развёрнутое_объяснение.pdf')} — связный рассказ по каждому слайду для подготовки и объяснения теории. Краткий конспект служит опорой во время занятия.\n" if has_expanded_teacher(L) else '')
  + ('Для печатных материалов рядом лежат редактируемые версии Word.' if 'docx' in document_formats(L) else 'Текстовые материалы представлены в PDF.'),
  ('КАК ФАЙЛЫ РАБОТАЮТ ВМЕСТЕ\nСначала полностью пройдите теоретическую презентацию. Для каждого слайда в конспекте указано, что рассказать и что записать ученикам. Задания тетради в это время не выполняются. После завершения теории ученики работают в тетради, затем выполняют тест. Ответы и критерии нужны преподавателю для проверки после самостоятельной попытки.' if theory_first else 'КАК ФАЙЛЫ РАБОТАЮТ ВМЕСТЕ\nПрезентация показывает опоры для объяснения и разбора. Конспект задаёт последовательность работы. Ученики выполняют задания в тетради. Ответы и критерии нужны для проверки после самостоятельной попытки; не показывайте их заранее.'),
 ]
 slide_numbers={s['id']:str(i) for i,s in enumerate(L['slides'],1)}
 task_numbers={t['id']:str(i) for i,t in enumerate(L['tasks'],1)}
 example=next((p for p in L.get('phases',[]) if p.get('slide_ids') and p.get('task_ids')),None)
 if example:
  slides=', '.join(slide_numbers[s] for s in example['slide_ids'])
  tasks=', '.join(task_numbers[t] for t in example['task_ids'])
  parts.append(f"Например, для этапа «{example['title']}» используются слайды {slides}; задания тетради: {tasks}. Нужные страницы указаны в конспекте. Следуйте порядку объяснения, самостоятельной попытки и проверки, а не перелистывайте презентацию сразу до решения.")
 parts.extend([
  'ЧТО ПОДГОТОВИТЬ И РАСПЕЧАТАТЬ\nДля показа подготовьте презентацию. Каждому ученику выдайте рабочую тетрадь и один вариант теста. Конспект, ответы и критерии оставьте преподавателю. Резерв распечатывайте, если планируете его использовать. Перед занятием откройте файлы на том компьютере, с которого будет показ.',
  ('КАК ПРОВЕСТИ ЗАНЯТИЕ\nПорядок: теория с важными записями → рабочая тетрадь и обсуждение → тест → выдача ДЗ. Для теста оставьте полное время выполнения отдельно от раздачи и сбора. Резерв дополняет основную практику и не обязателен целиком.' if theory_first else 'КАК ПРОВЕСТИ ЗАНЯТИЕ\nСледуйте последовательности конспекта. Для теста заранее оставьте время выполнения отдельно от раздачи и сбора. После работы сверяйте ответы по ключам. Резерв дополняет основную работу.'),
 ])
 if any(t.get('difficulty') for t in L['tasks']):parts.append('УРОВНИ ЗАДАНИЙ\nУ каждого задания тетради отмечена сложность: «Базовый уровень», «Чуть сложнее», «Высокий уровень». Она относится к требуемому действию и самостоятельности решения; дополнительность задания отмечается отдельно.')
 if L.get('homework',{}).get('tasks'):parts.append('ДОМАШНЕЕ ЗАДАНИЕ\n'+file('Домашнее_задание.pdf')+' — небольшой отдельный лист по пройденному. Он дополняет главную практику в тетради и содержит другие ситуации и способы применения. Его решения находятся в общем учительском ключе. Время выполнения дома не входит во время пары.')
 if L.get('next_topic') and L.get('next_reports'):parts.append('К СЛЕДУЮЩЕМУ ЗАНЯТИЮ\nТема: '+L['next_topic']+'. В самом конце конспекта даны 2–3 темы докладов для подготовки; это не задания для выполнения во время текущей теоретической презентации.')
 if L.get('series'):
  series=L['series'];parts.append(f"ЧАСТЬ ОБЩЕЙ ТЕМЫ\nЭто занятие {series['index']} из {series['count']} по теме «{series['topic']}», длительность каждого — {series['minutes_per_lesson']} минут. Содержание этой части: {series['part_focus']}. Продолжение опирается на предыдущее, но имеет собственные объяснения и практику.")
 if L.get('games'):
  parts.append('ИГРЫ\n'+ '\n'.join('• '+g['file']+' — '+g['title']+'. '+g['instructions']+' Когда использовать: '+g['when'] for g in L['games'])+'\nРаспакуйте комплект и откройте HTML в браузере. Игра автономная; установка, регистрация и интернет не требуются. Она закрепляет уже объяснённое и не заменяет время самостоятельного теста.')
 topics=materials/'Темы_докладов.pdf'
 if topics.exists():
  parts.append('ТЕМЫ ДОКЛАДОВ\n'+file(topics.name)+' — отдельная подборка для выбора выступлений: у каждой темы есть вопрос для раскрытия и пример. Темы можно предложить для последующей подготовки; выступления автоматически не включены во время этой пары.')
 parts.append('ФОРМАТЫ ФАЙЛОВ\nДля печати используйте PDF, '+('для изменения текста — Word, ' if 'docx' in document_formats(L) else '')+'для изменения слайдов — PowerPoint. После правок заданий согласуйте условия, номера и ответы в связанных материалах. Для проведения занятия достаточно перечисленных материалов.')
 if all(t.get('teaching_reference') for t in L['tasks']):parts.append('УЧЕБНАЯ ОПОРА\nВ разделе тетради конспекта у каждого задания строка «Опора №…» указывает слайды и уже объяснённый приём. Если опора в прошлом занятии, оно названо явно.')
 path=pack/'Как_пользоваться_комплектом.txt';path.write_text('\n\n'.join(parts)+'\n',encoding='utf-8');return path

def main():
 p=argparse.ArgumentParser();p.add_argument('--lesson',required=True);p.add_argument('--outdir');a=p.parse_args();L=json.loads(Path(a.lesson).read_text())
 locale(L)  # Reject unknown profiles before creating output files.
 if L.get('version',0)>=6:
  from validate_lesson import validate
  validate(L,Path(a.lesson).parent,draft=True)
 out=Path(a.outdir) if a.outdir else Path(a.lesson).parent/stem(L,'materials');out.mkdir(parents=True,exist_ok=True)
 for f in [student,teacher,expanded_teacher,tests,keys,reserve,homework]:f(L,out)
 write_teacher_guide(L,out)
 print(json.dumps({'created':[x.name for x in out.iterdir()]},ensure_ascii=False))
if __name__=='__main__':main()
