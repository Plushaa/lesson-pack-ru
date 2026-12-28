"""Local Tesseract OCR and review hints. Recognition is never a math proof."""
import csv,hashlib,io,json,os,re,shutil,subprocess
from pathlib import Path

PIPELINE_VERSION=3

def file_hash(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def engine_info(command=None,languages='rus+eng'):
 executable=command or shutil.which('tesseract')
 if not executable:raise ValueError('Scanned pages need local Tesseract with rus+eng. No external service was called.')
 executable=str(Path(executable).resolve())
 try:
  version=subprocess.run([executable,'--version'],capture_output=True,text=True,check=True,timeout=15).stdout.splitlines()[0]
  proc=subprocess.run([executable,'--list-langs'],capture_output=True,text=True,check=True,timeout=15)
 except (OSError,subprocess.SubprocessError) as error:raise ValueError('Local OCR is unavailable: '+str(error)) from error
 listing=proc.stdout+'\n'+proc.stderr;available={x.strip() for x in listing.splitlines()};missing=set(languages.split('+'))-available
 if missing:raise ValueError('Tesseract language data missing: '+', '.join(sorted(missing)))
 directory=re.search(r'in "([^"]+)"',listing);models={}
 if directory:
  for lang in languages.split('+'):
   path=Path(directory[1])/(lang+'.traineddata')
   if path.is_file():models[lang]=file_hash(path)
 return {'name':'tesseract','executable':executable,'version':version,'languages':languages,'language_models':models}

def recognize(image,engine,psm=3,dpi=300):
 image=Path(image);base=image.with_suffix('');env=dict(os.environ);env['OMP_THREAD_LIMIT']='1'
 command=[engine['executable'],str(image),str(base),'-l',engine['languages'],'--oem','1','--psm',str(psm),'--dpi',str(dpi),'txt','tsv']
 try:subprocess.run(command,env=env,capture_output=True,text=True,check=True,timeout=120)
 except (OSError,subprocess.SubprocessError) as error:raise ValueError('OCR failed for '+image.name+': '+str(error)) from error
 text=base.with_suffix('.txt').read_text(encoding='utf-8')
 words=[]
 for row in csv.DictReader(io.StringIO(base.with_suffix('.tsv').read_text()),delimiter='\t',quoting=csv.QUOTE_NONE):
  if row.get('level')!='5' or not row.get('text','').strip():continue
  words.append({'text':row['text'],'confidence':float(row['conf']),'bbox':[int(row[k]) for k in ['left','top','width','height']],'line':[int(row[k]) for k in ['block_num','par_num','line_num']]})
 return text,words

def review_hints(text,words,width,height):
 groups={}
 for word in words:groups.setdefault(tuple(word['line']),[]).append(word)
 regions=[];reasons=set();conf=[w['confidence'] for w in words if w['confidence']>=0]
 for line in groups.values():
  line=sorted(line,key=lambda w:w['bbox'][0]);value=' '.join(w['text'] for w in line)
  reasons_here=[]
  if re.search(r'[=<>¬∧∨⊕↔→]|\b[A-Za-zА-Я]\s*[+*·]|\b(?:if|for|while|print)\b',value):reasons_here.append('math_or_code_notation')
  if re.search(r'формул|таблиц|инверси|импликаци|логическ.*схем',value,re.I):reasons_here.append('notation_or_table_context')
  caption=bool(re.match(r'^(?:Рис\.?|Puc\.?|Табл\.?|Таблица|Рисунок)\s*\d',value,re.I))
  if caption:reasons_here.append('figure_or_table_caption')
  if any(w['confidence']<60 for w in line):reasons_here.append('low_confidence_line')
  if not reasons_here:continue
  reasons.update(reasons_here)
  x0=min(w['bbox'][0] for w in line);y0=min(w['bbox'][1] for w in line);x1=max(w['bbox'][0]+w['bbox'][2] for w in line);y1=max(w['bbox'][1]+w['bbox'][3] for w in line)
  if caption:y0=max(0,y0-int(height*.28))
  if set(reasons_here)=={'notation_or_table_context'}:continue
  regions.append({'bbox':[max(0,x0-24),max(0,y0-30),min(width,x1+24),min(height,y1+30)],'reasons':reasons_here})
 # Merge neighbouring full-width strips, retaining the source image if a hint misses a figure.
 merged=[]
 for region in sorted(regions,key=lambda r:r['bbox'][1]):
  box=region['bbox']
  if merged and box[1]<=merged[-1]['bbox'][3]+36:
   prev=merged[-1];prev['bbox']=[min(prev['bbox'][0],box[0]),prev['bbox'][1],max(prev['bbox'][2],box[2]),max(prev['bbox'][3],box[3])];prev['reasons']=sorted(set(prev['reasons'])|set(region['reasons']))
  else:merged.append(region)
 if words and not text.strip():reasons.add('no_usable_text')
 if len(text.strip())<40:reasons.add('little_or_no_text')
 return {'reasons':sorted(reasons),'regions':merged,'word_count':len(words),'confidence_mean':round(sum(conf)/len(conf),2) if conf else None,'low_confidence_words':sum(x<60 for x in conf),'confidence_note':'Engine scores are review hints, not a guarantee of recognition correctness.','math_transcription_verified':False,'figure_geometry_verified':False,'needs_visual_review':bool(reasons)}
