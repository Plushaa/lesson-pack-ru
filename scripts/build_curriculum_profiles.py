"""Optional local import; do not redistribute source PDFs or generated profiles."""
from pathlib import Path
import json,re,hashlib
import pypdfium2 as pdfium
import argparse
parser=argparse.ArgumentParser(description="Build local grade profiles from four permitted copies of the pinned curriculum PDFs. No network access.")
parser.add_argument("--root", required=True, type=Path, help="Local work directory containing sources/; output is written here")
args=parser.parse_args();ROOT=args.root.resolve()
registry=json.loads((Path(__file__).resolve().parents[1]/'references/curriculum/source-registry.json').read_text());profiles=[]
for item in registry:
 path=ROOT/item['path']
 if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=item['sha256']:
  parser.error("Missing source or wrong edition: "+item['path']+"; see references/curriculum.md")

def clean(raw,page):
 lines=raw.replace('\r\n','\n').replace('\r','\n').splitlines();out=[]
 for i,line in enumerate(lines):
  line=line.rstrip()
  if i<6 and (line.startswith('Федеральная рабочая программа |') or line.strip()==str(page)):continue
  out.append(line)
 return '\n'.join(out).strip()
def actual_section(text,start,end):
 a=re.search(r'(?m)^'+start+r'\s*\d*\s*$',text)
 assert a,(start,'missing')
 b=re.search(r'(?m)^'+end+r'(?:[0-9]|\s|$)',text[a.end():]);assert b,(end,'missing')
 return a.end(),a.end()+b.start()
HEADINGS=['Цифровая грамотность','Теоретические основы информатики','Алгоритмы и программирование','Информационные технологии']
def unit_lines(text):return [line.strip() for line in text.splitlines() if line.strip() in HEADINGS]

for source in registry:
 path=ROOT/source['path'];document=pdfium.PdfDocument(path);raw=[]
 for i,page in enumerate(document,1):
  tp=page.get_textpage();raw.append(clean(tp.get_text_range(),i));tp.close();page.close()
 document.close();path.with_suffix('.pages.json').write_text(json.dumps(raw,ensure_ascii=False,indent=2))
 joined='';spans=[]
 for n,text in enumerate(raw,1):
  start=len(joined);joined+=text+'\n\n';spans.append((start,len(joined),n))
 content_start,content_end=actual_section(joined,'СОДЕРЖАНИЕ ОБУЧЕНИЯ','ПЛАНИРУЕМЫЕ РЕЗУЛЬТАТЫ')
 results_start,results_end=actual_section(joined,'ПРЕДМЕТНЫЕ РЕЗУЛЬТАТЫ','ТЕМАТИЧЕСКОЕ ПЛАНИРОВАНИЕ')
 headings=list(re.finditer(r'(?m)^(7|8|9|10|11) КЛАСС\s*$',joined[content_start:content_end]))
 results_text=joined[results_start:results_end]
 if source['id'].startswith('ooo'):
  result_heads=list(re.finditer(r'(?m)^К концу обучения в (7|8|9) классе[^\n]*',results_text))
  grades=[9]
 else:
  result_heads=list(re.finditer(r'(?m)^В процессе изучения[^\n]*?в (10|11) классе[^\n]*',results_text));grades=[10,11]
 def slice_data(a,b):
  return {'text':joined[a:b].strip(),'pdf_pages':[n for start,end,n in spans if a<end and b>start]}
 for grade in grades:
  index=next(i for i,h in enumerate(headings) if int(h[1])==grade);a=content_start+headings[index].end();b=content_start+headings[index+1].start() if index+1<len(headings) else content_end
  ridx=next(i for i,h in enumerate(result_heads) if int(h[1])==grade);ra=results_start+result_heads[ridx].start();rb=results_start+result_heads[ridx+1].start() if ridx+1<len(result_heads) else results_end
  content=slice_data(a,b);results=slice_data(ra,rb)
  assert len(content['text'])>800 and len(results['text'])>600
  assert not re.search(r'(?m)^(?:7|8|9|10|11) КЛАСС\s*$',content['text'])
  level='advanced' if 'advanced' in source['id'] else 'basic';pid=f'informatics-{grade}-{level}-2025'
  data={'id':pid,'subject':'Информатика','grade':grade,'level':level,'source_id':source['id'],'source_url':source['url'],'source_sha256':source['sha256'],'edition_year':2025,'retrieved_on':'2026-11-06','use':'level_reference_not_teacher_rpd','content':content,'subject_results':results,'navigation_candidates':unit_lines(content['text']),'extraction':'PDFium native text; source physical page numbers retained'}
  head_matches=list(re.finditer(r'(?m)^('+'|'.join(re.escape(h) for h in HEADINGS)+r')\s*$',content['text']))
  offset=a+joined[a:b].find(content['text']);units=[]
  for ui,match in enumerate(head_matches):
   end=head_matches[ui+1].start() if ui+1<len(head_matches) else len(content['text'])
   unit=slice_data(offset+match.start(),offset+end);unit['heading']=match[1];units.append(unit)
  data['units']=units;data['navigation_candidates']=unit_lines(content['text'])
  data['interpretation']='End-of-grade content and outcomes are a level reference, not proof that a pupil has already learned each item; teacher topic and actual prior learning take priority.'
  profiles.append(data)
(ROOT/'profiles').mkdir(exist_ok=True)
for profile in profiles:(ROOT/'profiles'/(profile['id']+'.json')).write_text(json.dumps(profile,ensure_ascii=False,indent=2))
catalog={'version':1,'supported_subjects':['Информатика'],'supported_grades':[9,10,11],'default_level':'basic','levels':['basic','advanced'],'selection_policy':'Teacher topic and provided source take priority; use as a level reference, never enforce calendar sequence.','official_index_url':'https://edsoo.ru/rabochie-programmy/','retrieved_on':'2026-11-06','sources':registry,'profiles':[{'id':p['id'],'subject':p['subject'],'grade':p['grade'],'level':p['level'],'path':'profiles/'+p['id']+'.json','sha256':hashlib.sha256((ROOT/'profiles'/(p['id']+'.json')).read_bytes()).hexdigest()} for p in profiles]}
(ROOT/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2))
print(json.dumps([{'id':p['id'],'content_pdf_pages':p['content']['pdf_pages'],'results_pdf_pages':p['subject_results']['pdf_pages'],'content_characters':len(p['content']['text']),'results_characters':len(p['subject_results']['text']),'headings':p['navigation_candidates'][:12]} for p in profiles],ensure_ascii=False,indent=2))
