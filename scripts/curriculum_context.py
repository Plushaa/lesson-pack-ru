"""Return a pinned official informatics level reference for grades9–11 only."""
import argparse,hashlib,json,re,os
from pathlib import Path
from lesson_locale import locale
DEFAULT_CATALOG=Path(os.environ.get('LESSON_PACK_CURRICULUM_CATALOG') or Path(__file__).resolve().parent.parent/'references/curriculum/catalog.json').expanduser()

def require_catalog(path):
 if not Path(path).is_file():
  raise ValueError('Curriculum catalog not found. Set LESSON_PACK_CURRICULUM_CATALOG; see references/curriculum.md. No fallback to a different edition.')

def norm(value):return re.sub(r'\s+',' ',value.strip().casefold().replace('ё','е'))

def subject_name(value):
 if norm(value) not in {'информатика','informatics','computer science'}:raise ValueError('Only informatics is connected; no other subject is substituted.')
 return 'Информатика'

def level_name(value):
 names={'basic':'basic','базовый':'basic','базовый уровень':'basic','advanced':'advanced','углубленный':'advanced','углубленный уровень':'advanced'}
 if norm(value) not in names:raise ValueError('Choose basic/базовый or advanced/углублённый.')
 return names[norm(value)]

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load_profile(subject,grade,level='basic',catalog_path=DEFAULT_CATALOG):
 catalog_path=Path(catalog_path);require_catalog(catalog_path);catalog=json.loads(catalog_path.read_text());subject=subject_name(subject)
 if grade not in catalog['supported_grades']:raise ValueError('Only grades9,10,11 are connected; no neighbouring grade is substituted.')
 level=level_name(level);matches=[p for p in catalog['profiles'] if p['grade']==grade and p['level']==level and p['subject']==subject]
 if len(matches)!=1:raise ValueError('Curriculum profile is missing or ambiguous.')
 entry=matches[0];path=catalog_path.parent/entry['path']
 if digest(path)!=entry['sha256']:raise ValueError('Curriculum profile changed; rebuild and verify its index.')
 profile=json.loads(path.read_text());source=next(s for s in catalog['sources'] if s['id']==profile['source_id'])
 if digest(catalog_path.parent/source['path'])!=source['sha256']:raise ValueError('Official source PDF differs from the pinned edition.')
 return profile,path,source

STOP={'и','в','на','по','к','для','из','с','о','об','тема','урок','основы','изучение','информатика','компьютерный'}
ENDINGS=sorted(['иями','ями','ами','ого','его','ому','ему','ыми','ими','ией','иям','иях','ый','ий','ой','ая','яя','ое','ее','ые','ие','ов','ев','ам','ям','ах','ях','ом','ем','а','я','ы','и','у','ю','е','о','ь'],key=len,reverse=True)
def stem(word):
 if word.startswith('логич') or word=='логика':return 'логик'
 for ending in ENDINGS:
  if word.endswith(ending) and len(word)-len(ending)>=3:return word[:-len(ending)]
 return word

def tokens(text):return {stem(w) for w in re.findall(r'[a-zа-яё0-9]+',norm(text)) if len(w)>=3 and w not in STOP}

def topic_excerpts(profile,topic):
 if not topic.strip():return []
 expanded={'по':'программное обеспечение','ии':'искусственный интеллект','sql':'базы данных sql'}.get(norm(topic),topic)
 query=tokens(expanded);candidates=[]
 for unit in profile['units']:
  lines=unit['text'].splitlines()
  for i in range(len(lines)):
   first=max(0,i-1);last=min(len(lines),i+5);text=' '.join(line.strip() for line in lines[first:last]);matched=query&tokens(text)
   if not matched:continue
   candidates.append({'heading':unit['heading'],'pdf_pages':unit['pdf_pages'],'excerpt':text,'matched_query_terms':sorted(matched),'query_terms':sorted(query),'coverage':round(len(matched)/max(1,len(query)),3),'line_span':[first+1,last]})
 candidates.sort(key=lambda x:(-x['coverage'],-len(x['matched_query_terms']),len(x['excerpt'])))
 candidates=[x for x in candidates if x['coverage']>=max(.5,(candidates[0]['coverage']*.8 if candidates else .5))]
 selected=[]
 for item in candidates:
  if any(old['heading']==item['heading'] and abs(old['line_span'][0]-item['line_span'][0])<5 for old in selected):continue
  selected.append(item)
  if len(selected)==3:break
 return selected

def lesson_reference(profile,source):
 return {'profile_id':profile['id'],'subject':profile['subject'],'grade':profile['grade'],'level':profile['level'],'source_id':source['id'],'source_sha256':source['sha256'],'source_url':source['url'],'content_pdf_pages':profile['content']['pdf_pages'],'results_pdf_pages':profile['subject_results']['pdf_pages'],'use':'level_reference_not_teacher_rpd'}

def validate_lesson_reference(L):
 ref=L.get('curriculum_reference')
 subject=norm(L.get('subject',''));connected=subject in {'информатика','informatics','computer science'} and L.get('grade') in (9,10,11)
 try:version=tuple(int(x) for x in L.get('skill_version','0.0.0').split('.')[:3])
 except ValueError:version=(0,0,0)
 needs=locale(L)=='ru' and connected and version>=(0,9,0) and L.get('source_plan',{}).get('mode','topic_only')=='topic_only'
 assert ref or not needs,'Topic-only informatics9–11 needs the connected curriculum level reference.'
 if not ref:return
 assert connected,'Do not substitute the connected reference for another subject or grade.'
 profile,_,source=load_profile(L['subject'],L['grade'],ref.get('level','basic'))
 expected=lesson_reference(profile,source)
 for key in ('profile_id','subject','grade','level','source_id','source_sha256','source_url','content_pdf_pages','results_pdf_pages','use'):assert ref.get(key)==expected[key],'Curriculum reference differs: '+key

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--catalog',type=Path,default=DEFAULT_CATALOG);parser.add_argument('--list',action='store_true');parser.add_argument('--subject',default='Информатика');parser.add_argument('--grade',type=int);parser.add_argument('--level');parser.add_argument('--topic',default='');parser.add_argument('--full',action='store_true');parser.add_argument('--out',type=Path);a=parser.parse_args()
 try:
  if a.list:
   require_catalog(a.catalog);data=json.loads(a.catalog.read_text());result={'supported_subjects':data['supported_subjects'],'supported_grades':data['supported_grades'],'default_level':data['default_level'],'profiles':[{k:p[k] for k in ['id','subject','grade','level']} for p in data['profiles']]}
  else:
   if a.grade is None:parser.error('--grade is required for selecting a level reference.')
   profile,path,source=load_profile(a.subject,a.grade,a.level or 'basic',a.catalog);matches=topic_excerpts(profile,a.topic)
   result={'lesson_reference':lesson_reference(profile,source),'level_defaulted':a.level is None,'topic':a.topic,'topic_search_status':'lexical_matches_need_author_reading' if matches else 'no_direct_match_in_selected_grade' if a.topic else 'grade_overview','units':profile['navigation_candidates'],'topic_excerpts':matches,'grade_subject_results':profile['subject_results'],'full_profile':str(path.resolve()),'official_source':source,'interpretation':profile['interpretation'],'missing_topic_policy':'Keep the teacher topic and actual prior-learning requirements; do not force a different grade, topic, or calendar sequence.'}
   if a.full:result['grade_content']=profile['content']
 except (ValueError,OSError,KeyError) as error:parser.error(str(error))
 text=json.dumps(result,ensure_ascii=False,indent=2)
 if a.out:a.out.parent.mkdir(exist_ok=True,parents=True);a.out.write_text(text)
 print(text)
if __name__=='__main__':main()
