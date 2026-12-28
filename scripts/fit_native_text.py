"""Give native SVG-derived text frames measured font headroom for Office renderers.
Keeps authored breaks, font sizes, editable text, and alignment; changes frames only.
"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import re
NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
ROOT=Path(__file__).resolve().parents[1]

def fit(path):
 for fam,f in [('Nunito','Nunito-Regular.ttf'),('NunitoB','Nunito-Bold.ttf'),('LessonSymbols','LessonSymbols-Regular.ttf')]:
  if fam not in pdfmetrics.getRegisteredFontNames():pdfmetrics.registerFont(TTFont(fam,str(ROOT/'assets/fonts'/f)))
 with ZipFile(path) as z:files={n:z.read(n) for n in z.namelist()}
 count=0
 for name in files:
  if not re.fullmatch(r'ppt/slides/slide\d+\.xml',name):continue
  root=E.fromstring(files[name])
  for sp in root.findall('.//p:sp',NS):
   tx=sp.find('p:txBody',NS);xf=sp.find('p:spPr/a:xfrm',NS)
   if tx is None or xf is None:continue
   widths=[];line=0.;maxsize=0.;alignment='l'
   for paragraph in tx.findall('a:p',NS):
    pr=paragraph.find('a:pPr',NS)
    if pr is not None:alignment=pr.get('algn','l')
    for child in paragraph:
     if child.tag=='{'+NS['a']+'}br':widths.append(line);line=0;continue
     if child.tag!='{'+NS['a']+'}r':continue
     rp=child.find('a:rPr',NS);t=child.find('a:t',NS)
     if t is None:continue
     size=float(rp.get('sz','2100'))/100*96/72;maxsize=max(maxsize,size);bold=rp.get('b')=='1'
     lf=rp.find('a:latin',NS);typeface=lf.get('typeface','') if lf is not None else ''
     font='LessonSymbols' if 'Lesson Symbols' in typeface else 'Courier' if 'Courier' in typeface else 'NunitoB' if bold else 'Nunito'
     line+=pdfmetrics.stringWidth(t.text or '',font,size)
    widths.append(line);line=0
   if not widths:continue
   ext=xf.find('a:ext',NS);off=xf.find('a:off',NS)
   old=int(ext.get('cx'));new=max(old,int((max(widths)*1.04+maxsize*.45)*9525));delta=new-old
   if delta:
    ext.set('cx',str(new))
    if alignment=='ctr':off.set('x',str(int(off.get('x'))-delta//2))
    elif alignment=='r':off.set('x',str(int(off.get('x'))-delta))
    count+=1
  files[name]=E.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
 with ZipFile(path,'w',ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(n,b)
 return count
if __name__=='__main__':
 import sys
 print(fit(Path(sys.argv[1])))
