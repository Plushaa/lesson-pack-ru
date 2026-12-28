"""Read explicitly selected PDF pages: native text first, local cached OCR for scans."""
import argparse,hashlib,json,re,shutil,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from ocr_support import engine_info,recognize,review_hints,file_hash,PIPELINE_VERSION

def page_selection(spec,total):
 pages=set()
 for part in spec.replace('–','-').replace('—','-').split(','):
  match=re.fullmatch(r'\s*(\d+)\s*(?:-\s*(\d+)\s*)?',part)
  if not match:raise ValueError('Use PDF pages such as 9-11,14 with 1-based numbering.')
  first=int(match[1]);last=int(match[2] or match[1])
  if not 1<=first<=last<=total:raise ValueError(f'PDF pages must satisfy 1 <= first <= last <= {total}.')
  pages.update(range(first,last+1))
 return sorted(pages)

def normalize(value):return re.sub(r'\s+',' ',value.strip().casefold().replace('ё','е'))

def usable_text(text):
 value=text.strip();return len(value)>=40 and value.count('\ufffd')<=max(1,len(value)//100) and sum(c.isalpha() for c in value)>=len(value)*.2

def cache_valid(folder):
 try:
  metadata=json.loads((folder/'page.json').read_text())
  required={'page.png','page.txt'}|({'page.tsv','words.json'} if metadata.get('method')=='ocr' else set())
  if not required<=metadata['file_sha256'].keys():return None
  return metadata if all((folder/name).is_file() and file_hash(folder/name)==sha for name,sha in metadata['file_sha256'].items()) else None
 except (OSError,ValueError,KeyError,TypeError):return None

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--catalog',type=Path,required=True);parser.add_argument('--list',action='store_true');parser.add_argument('--source');parser.add_argument('--pages');parser.add_argument('--outdir',type=Path)
 parser.add_argument('--ocr',choices=['auto','always','never'],default='auto');parser.add_argument('--cache-dir',type=Path);parser.add_argument('--tesseract');parser.add_argument('--languages',default='rus+eng');parser.add_argument('--dpi',type=int,default=300);parser.add_argument('--psm',type=int,choices=range(3,14),default=3);parser.add_argument('--jobs',type=int,default=3)
 args=parser.parse_args();started=time.monotonic();catalog=json.loads(args.catalog.read_text())
 if args.list:
  print(json.dumps([{'id':s['id'],'title':s['title'],'authors':s.get('authors',[]),'year':s.get('year'),'aliases':s.get('aliases',[]),'pdf_pages':s.get('pdf_page_count')} for s in catalog['sources']],ensure_ascii=False,indent=2));return
 if not (args.source and args.pages and args.outdir):parser.error('Reading needs an explicitly selected --source, --pages and --outdir.')
 if not 72<=args.dpi<=600 or not 1<=args.jobs<=8:parser.error('Use dpi72–600 and jobs1–8.')
 matches=[s for s in catalog['sources'] if normalize(args.source) in {normalize(x) for x in [s['id'],*s.get('aliases',[])]}]
 if len(matches)!=1:parser.error('Source is missing or ambiguous; select a source from --list.')
 source=matches[0];path=Path(source['path']);path=path if path.is_absolute() else args.catalog.resolve().parent/path
 if not path.is_file():parser.error('Registered PDF is unavailable: '+str(path))
 checksum=file_hash(path)
 if source.get('sha256') and checksum!=source['sha256']:parser.error('PDF differs from the registered edition; inspect and re-register it first.')
 from pypdf import PdfReader
 reader=PdfReader(path)
 if source.get('pdf_page_count') and len(reader.pages)!=source['pdf_page_count']:parser.error('PDF page count differs from the catalogue.')
 try:pages=page_selection(args.pages,len(reader.pages))
 except ValueError as error:parser.error(str(error))
 if args.outdir.exists() and any(args.outdir.iterdir()):parser.error('Choose an empty output folder to avoid mixing source selections.')
 import pypdfium2 as pdfium
 native={};native_extractors={};image_coverage={};native_document=pdfium.PdfDocument(path)
 for n in pages:
  page=native_document[n-1];width,height=page.get_size();areas=[]
  for obj in page.get_objects():
   if obj.type==pdfium.raw.FPDF_PAGEOBJ_IMAGE:
    x0,y0,x1,y1=obj.get_bounds();areas.append(max(0,min(x1,width)-max(x0,0))*max(0,min(y1,height)-max(y0,0))/(width*height))
  image_coverage[n]=max(areas,default=0)
  text_page=page.get_textpage();value=text_page.get_text_range();text_page.close();page.close()
  if usable_text(value):native[n]=value;native_extractors[n]='pdfium'
  else:native[n]=reader.pages[n-1].extract_text() or '';native_extractors[n]='pypdf_fallback'
 native_document.close()
 methods={n:('ocr' if args.ocr=='always' or args.ocr=='auto' and (not usable_text(native[n]) or image_coverage[n]>=.35) else 'native_text') for n in pages}
 engine=None
 if 'ocr' in methods.values():
  try:engine=engine_info(args.tesseract,args.languages)
  except ValueError as error:parser.error(str(error))
 config={'pipeline_version':PIPELINE_VERSION,'ocr_mode':args.ocr,'dpi':args.dpi,'psm':args.psm,'engine':engine};config_hash=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()[:20]
 cache_root=(args.cache_dir or args.catalog.resolve().parent/'ocr-cache')/checksum/config_hash;cache_root.mkdir(parents=True,exist_ok=True);args.outdir.mkdir(parents=True,exist_ok=True)
 # PDFium rendering remains sequential because its C API is not thread-safe. OCR processes run in parallel.
 import pypdfium2 as pdfium
 from PIL import Image,ImageStat
 document=pdfium.PdfDocument(path);pending=[];metadata={};hits=set()
 for n in pages:
  folder=cache_root/f'page-{n:04}';cached=cache_valid(folder)
  if cached and cached.get('pdf_page')==n and cached.get('source_sha256')==checksum and cached.get('configuration_key')==config_hash:
   metadata[n]=cached;hits.add(n);continue
  folder.mkdir(parents=True,exist_ok=True);page=document[n-1];bitmap=page.render(scale=args.dpi/72);picture=bitmap.to_pil().convert('RGB').copy();bitmap.close();page.close();picture.save(folder/'page.png')
  variation=ImageStat.Stat(picture.convert('L')).stddev[0]
  meta={'pdf_page':n,'source_sha256':checksum,'configuration_key':config_hash,'method':methods[n],'image_size':list(picture.size),'image_status':'blank_or_unreadable_check_original' if variation<.5 else 'source_image_available','render_variation':round(variation,3),'native_text_characters':len(native[n].strip()),'native_text_extractor':native_extractors[n],'largest_embedded_image_fraction':round(image_coverage[n],4)}
  if variation<.5:
   meta['method']='blank_or_render_failed';(folder/'page.txt').write_text('');meta['review']={'needs_visual_review':True,'reasons':['blank_or_render_failed'],'regions':[]}
  elif methods[n]=='ocr':pending.append((n,folder,meta))
  else:
   (folder/'page.txt').write_text(native[n]);meta['review']={'needs_visual_review':bool(re.search(r'[=¬∧∨⊕↔→]|формул|таблиц|рис\.',native[n],re.I)),'reasons':['native_notation_or_layout_review'] if re.search(r'[=¬∧∨⊕↔→]|формул|таблиц|рис\.',native[n],re.I) else [],'note':'Native text extracted; notation and geometry are not automatically verified.'}
   if not usable_text(native[n]):meta['review']={'needs_visual_review':True,'reasons':['no_usable_native_text_ocr_disabled'],'regions':[]}
  metadata[n]=meta
 document.close()
 def do_ocr(job):
  n,folder,meta=job;t=time.monotonic();text,words=recognize(folder/'page.png',engine,args.psm,args.dpi)
  if usable_text(native[n]) and image_coverage[n]>=.35:
   (folder/'page.native.txt').write_text(native[n]);(folder/'page.ocr.txt').write_text(text)
   (folder/'page.txt').write_text('[Native text layer]\n'+native[n]+'\n\n[OCR of page; duplicates possible]\n'+text)
   meta['mixed_page']=True
  (folder/'words.json').write_text(json.dumps(words,ensure_ascii=False));meta['review']=review_hints(text,words,*meta['image_size']);meta['ocr_seconds']=round(time.monotonic()-t,3)
  return n,meta
 try:
  with ThreadPoolExecutor(max_workers=args.jobs) as pool:
   for n,meta in pool.map(do_ocr,pending):metadata[n]=meta
 except ValueError as error:parser.error(str(error))
 output_pages=[];combined=[]
 for n in pages:
  folder=cache_root/f'page-{n:04}';meta=metadata[n]
  if n not in hits:
   picture=Image.open(folder/'page.png')
   for i,region in enumerate(meta['review'].get('regions',[]),1):
    name=f'review-{i:02}.png';picture.crop(region['bbox']).save(folder/name);region['image']=name
   names=['page.png','page.txt']+(['page.native.txt','page.ocr.txt'] if meta.get('mixed_page') else [])+(['page.tsv','words.json'] if meta['method']=='ocr' else [])+[x['image'] for x in meta['review'].get('regions',[])]
   meta['file_sha256']={name:file_hash(folder/name) for name in names};(folder/'page.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
  base=f'pdf-page-{n:03}';output={**meta,'cache_hit':n in hits,'image':str((args.outdir/(base+'.png')).resolve()),'text':str((args.outdir/(base+'.txt')).resolve())}
  for name in meta['file_sha256']:
   destination=args.outdir/((base+'.'+name.split('.',1)[1]) if name.startswith('page.') else base+'-'+name)
   shutil.copy2(folder/name,destination)
  output['review']={**meta['review'],'regions':[{**region,'image':str((args.outdir/(base+'-'+region['image'])).resolve())} for region in meta['review'].get('regions',[])]}
  text=(folder/'page.txt').read_text();output['text_characters']=len(text.strip());output_pages.append(output)
  combined.append(f"## PDF-страница {n} · {meta['method']}\n\nПроверить по изображению: "+(', '.join(meta['review'].get('reasons',[])) or 'при необходимости проверить значимые формулы и рисунки')+'\n\n'+text)
 manifest={'source_id':source['id'],'title':source['title'],'authors':source.get('authors',[]),'year':source.get('year'),'source_path':str(path.resolve()),'sha256':checksum,'pdf_numbering':'1-based physical page order','pdf_pages':pages,'status':'text_prepared; flagged_notation_and_figures_need_visual_review; not_content_approved','configuration':config,'cache_key':str(cache_root),'cache_hits':len(hits),'ocr_pages':sum(x['method']=='ocr' and not x['cache_hit'] for x in output_pages),'elapsed_seconds':round(time.monotonic()-started,3),'external_uploads':False,'pages':output_pages}
 (args.outdir/'source-text.md').write_text('\n\n'.join(combined));mp=args.outdir/'source-manifest.json';mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 print(json.dumps({'manifest':str(mp.resolve()),'text':str((args.outdir/'source-text.md').resolve()),'pdf_pages':pages,'cache_hits':len(hits),'ocr_pages':manifest['ocr_pages'],'elapsed_seconds':manifest['elapsed_seconds'],'needs_visual_review':[x['pdf_page'] for x in output_pages if x['review']['needs_visual_review']]},ensure_ascii=False))
if __name__=='__main__':main()
