"""Mechanical invariants for a coordinated lesson; not a pedagogical approval."""
import argparse,json,re
from pathlib import Path,PurePosixPath
from crossword import validate_crossword
from lesson_locale import locale,variant_name
from html.parser import HTMLParser
from teacher_format import validate_teacher_content,narration_stats

def validate(L,base,draft=False):
 locale(L)
 if isinstance(L.get('version'),int) and L['version']>=5:assert L.get('lesson_flow')=='theory_then_workbook','New packs must use the theory-first structure.'
 tasks={t['id']:t for t in L['tasks']};slides={s['id']:s for s in L['slides']};outs={o['id'] for o in L['outcomes']}
 assert len(tasks)==len(L['tasks']) and len(slides)==len(L['slides'])
 assert [s['n'] for s in L['slides']]==list(range(1,len(slides)+1))
 used=set();phase_slides=[];nominal=0;ranges=[];assessment=[]
 for p in L['phases']:
  assert p['minutes']>0;nominal+=p['minutes']
  assert set(p['task_ids'])<=tasks.keys()
  assert set(p['slide_ids'])<=slides.keys();used.update(p['task_ids']);phase_slides+=p['slide_ids']
  if 'steps' in p:
   lo,hi=p['duration_estimate'];assert 0<lo<=p['minutes']<=hi and p['estimate_basis'].strip();ranges.append((lo,hi))
   assert p['steps'];covered=set();step_tasks=set()
   for step in p['steps']:
    assert step['cue'].strip() and step['say'].strip()
    if p['slide_ids']:assert step['on_screen'].strip()
    assert set(step['slide_ids'])<=set(p['slide_ids']);covered.update(step['slide_ids'])
    assert set(step.get('task_ids',[]))<=set(p['task_ids']);step_tasks.update(step.get('task_ids',[]))
    for q in step.get('qa',[]):assert q['question'].strip() and q['expected'].strip()
   assert covered==set(p['slide_ids']) and step_tasks==set(p['task_ids'])
  else:
   assert p['say'].strip() and p['actions']
  if p.get('kind')=='assessment':
   assert p.get('work_minutes',L['test_minutes'])==L['test_minutes']
   assert p['minutes']>=L['test_minutes']+p.get('setup_minutes',0)+p.get('collect_minutes',0)
   assessment.append(p['id'])
  for q in p.get('qa',[]):assert q['question'].strip() and q['expected'].strip()
 assert used==tasks.keys();assert phase_slides==list(slides)
 assigned=[tid for page in L['student_pages'] for tid in page];assert len(assigned)==len(tasks) and set(assigned)==tasks.keys()
 for page,ids in enumerate(L['student_pages'],1):
  for tid in ids:assert L['task_pages'][tid]==page
 practiced=set();core_practiced=set()
 for t in tasks.values():
  assert t['answer'] and t['criterion'] and t['blocks'];assert set(t['outcome_ids'])<=outs;practiced.update(t['outcome_ids'])
  assert t.get('role','core') in ('core','extension')
  if t.get('role','core')=='core':core_practiced.update(t['outcome_ids'])
 assert practiced==outs and core_practiced==outs
 for term in L.get('glossary',[]):assert term['term'].strip() and term['definition'].strip() and term['example'].strip() and term['definition']!=term['example']
 signatures=[]
 for letter,qs in L['tests'].items():
  variant_name(L,letter)
  assert sum(q['points'] for q in qs)==L['test_max_points']
  signatures.append([(q['kind'],q['points'],q['outcome_id']) for q in qs])
  for q in qs:
   assert q['outcome_id'] in outs and q['points']>0
   if q['kind']=='mc':assert len(q['options'])>=2 and len(set(q['options']))==len(q['options']) and 0<=q['correct']<len(q['options']) and q['why']
   elif q['kind']=='tf':assert isinstance(q['correct'],bool) and q['why']
   elif q['kind']=='open':
    assert isinstance(q.get('answer'),str) and q['answer'].strip(),'Open answer needs nonempty text.'
    assert isinstance(q.get('rubric'),list) and q['rubric'] and all(isinstance(x,str) and x.strip() for x in q['rubric']),'Open rubric must be a nonempty list of nonempty strings.'
   else:raise ValueError(q['kind'])
 assert all(x==signatures[0] for x in signatures)
 for s in slides.values():
  assert set(s['task_ids'])<=tasks.keys() and s['title'] and s['content']
  if not draft:assert (base/s['svg']).is_file(),s['id']
 if L.get('crossword_terms'):validate_crossword(L['crossword'],[x['word'].upper() for x in L['crossword_terms']])
 if L.get('lesson_flow')=='theory_then_workbook':validate_theory_flow(L)
 if L.get('series'):validate_series_part(L)
 validate_games(L,base,draft)
 if isinstance(L.get('version'),int) and L['version']>=6:validate_learning_support(L)
 from curriculum_context import validate_lesson_reference
 validate_lesson_reference(L)
 validate_teacher_content(L)
 return {'valid':True,'narration':narration_stats(L),'target_minutes':L['duration_minutes'],'nominal_route_minutes':nominal,'sum_of_stage_ranges':[sum(x[0] for x in ranges),sum(x[1] for x in ranges)] if ranges else None,'timing_status':L.get('timing_status','author_estimate'),'slides':len(slides),'phases':len(L['phases']),'tasks':len(tasks),'student_pages':len(L['student_pages']),'test_variants':len(L['tests']),'test_max_points':L['test_max_points'],'homework_tasks':len(L.get('homework',{}).get('tasks',[])),'reserve_tasks':len(L.get('reserve',[])),'lesson_flow':L.get('lesson_flow','historical'),'limitation':'Mechanical consistency only. Timing, difficulty, semantic novelty of homework and balanced content need author review and classroom use.'}

def validate_learning_support(L):
 methods=L.get('learning_methods',[])
 ids={m['id'] for m in methods};assert methods and len(ids)==len(methods),'Declare specific taught methods.'
 slides={s['id']:s for s in L['slides']}
 for method in methods:
  assert method.get('action','').strip()
  if method.get('source')=='this_lesson':
   assert method.get('slide_ids') and set(method['slide_ids'])<=slides.keys(),'Current method needs existing theory slides.'
  else:
   assert method.get('source')=='prior_learning' and method.get('basis','').strip(),'Prior knowledge needs a concrete basis.'
 for task in L['tasks']:
  ref=task.get('teaching_reference',{})
  assert ref.get('label','').strip() and (ref.get('slide_ids') or ref.get('prior_note','').strip()),'Workbook needs a short teacher-facing teaching reference.'
  assert set(ref.get('slide_ids',[]))<=slides.keys()
 items=L['tasks']+L.get('homework',{}).get('tasks',[])+L.get('reserve',[])
 for variant in L['tests'].values():items+=variant
 for item in items:
  assert item.get('method_ids') and set(item['method_ids'])<=ids,'Every assessed/practised method needs a teaching reference.'
 reserve=L.get('reserve',[]);assert reserve,'A new full pack needs a separate reserve.'
 assert len({r['id'] for r in reserve})==len(reserve)
 assert not {r['id'] for r in reserve}&{t['id'] for t in L['tasks']+L['homework']['tasks']}
 for item in reserve:
  assert item.get('blocks') and item.get('answer','').strip() and item.get('criterion','').strip()
  assert item.get('difficulty') in {'basic','advanced','high'}
 for clarification in L.get('request_clarifications',[]):
  assert clarification['request'].strip() and clarification['effect'].strip()
 # Links establish a reviewable teaching basis, not semantic coverage by themselves.

def validate_batch(models):
 for current,nxt in zip(models,models[1:]):
  assert current.get('next_topic')==nxt['topic'],'Reports must follow the actual ordered lessons, including repeated topics.'
  assert 2<=len(current.get('next_reports',[]))<=3
 return {'valid':True,'ordered_lessons':len(models),'next_reports_chain':'checked against the next model; final topic remains user supplied'}

def content_signature(task):
 blocks=[b for b in task['blocks'] if b['kind']!='response']
 return re.sub(r'\s+',' ',json.dumps(blocks,ensure_ascii=False,sort_keys=True).casefold()).strip()

def validate_theory_flow(L):
 assert isinstance(L.get('glossary'),list),'Keep the teacher glossary explicit in each new full pack.'
 if not L['glossary']:assert L.get('glossary_omission_reason','').strip(),'An omitted glossary needs a substantive author reason.'
 ranks={'theory':0,'practice':1,'assessment':2,'closing':3}
 order=[ranks[p['kind']] for p in L['phases']]
 assert order==sorted(order) and {0,1,2}<=set(order),'Expected theory, then workbook, then assessment.'
 for p in L['phases']:
  assert 'steps' in p
  if p['kind']=='theory':
   assert p['slide_ids'] and not p['task_ids'],'Theory cannot include workbook work.'
   for step in p['steps']:assert len(step['slide_ids'])==1 and not step.get('task_ids',[])
  else:
   assert not p['slide_ids'],'Practice and assessment do not have presentation slides.'
 for slide in L['slides']:
  assert slide.get('kind')=='theory' and not slide['task_ids'],'The presentation is theoretical only.'
  assert isinstance(slide['student_notes'],list) and all(isinstance(x,str) and x.strip() for x in slide['student_notes'])
 for task in L['tasks']:
  assert task.get('difficulty') in {'basic','advanced','high'} and task.get('difficulty_reason','').strip()
 H=L.get('homework',{}).get('tasks',[]);assert H,'Every new full pack needs homework.'
 ids={t['id'] for t in H};assert len(ids)==len(H) and not ids&{t['id'] for t in L['tasks']}
 outs={o['id'] for o in L['outcomes']};classwork={content_signature(t) for t in L['tasks']}
 for task in H:
  assert task['blocks'] and task['answer'].strip() and task['criterion'].strip()
  assert task['outcome_ids'] and set(task['outcome_ids'])<=outs
  assert task.get('distinct_from_classwork','').strip()
  assert content_signature(task) not in classwork,'Homework copies a workbook condition.'
  if task.get('difficulty'):assert task['difficulty'] in {'basic','advanced','high'}
 if L.get('next_topic'):
  reports=L.get('next_reports',[]);assert 2<=len(reports)<=3
  assert all(r['title'].strip() and r['focus'].strip() for r in reports)
  assert len({r['title'].strip().casefold() for r in reports})==len(reports)
 else:assert not L.get('next_reports'), 'Do not invent a next topic for report suggestions.'

def validate_series_part(L):
 s=L['series'];assert s['id'].strip() and s['topic'].strip() and L['topic'].strip()
 mode=s.get('title_mode','same_topic');assert mode in {'same_topic','distinct_lessons'}
 if mode=='same_topic':assert L['topic']==s['topic'],'Repeated-topic parts retain the shared title.'
 assert 1<=s['index']<=s['count'] and s['count']>=2
 assert s['minutes_per_lesson']>0 and L['duration_minutes']==s['minutes_per_lesson'],'Each part needs its own full duration.'
 assert s['part_focus'].strip() and s['balance_note'].strip()
 if s['index']>1:assert s.get('previous_learning') and all(x.strip() for x in s['previous_learning'])

def validate_series(models):
 assert len(models)>=2
 for lesson in models:validate_series_part(lesson)
 first=models[0]['series'];assert len(models)==first['count']
 assert [m['series']['index'] for m in models]==list(range(1,first['count']+1))
 for m in models:
  assert locale(m)==locale(models[0]),'Series parts need the same language profile.'
  for key in ['id','topic','count','minutes_per_lesson']:assert m['series'][key]==first[key]
  assert m['series'].get('title_mode','same_topic')==first.get('title_mode','same_topic')
 if first.get('title_mode')=='distinct_lessons':
  assert len({m['topic'].strip().casefold() for m in models})==len(models),'Section lessons need distinct content titles.'
 assert len({m['series']['part_focus'].strip().casefold() for m in models})==len(models),'Parts need distinct content focuses.'
 def main_content(model):
  data={'theory':[s['content'] for s in model['slides']],
        'practice':[t['blocks'] for t in model['tasks'] if t.get('role','core')=='core']}
  return re.sub(r'\s+',' ',json.dumps(data,ensure_ascii=False,sort_keys=True).casefold()).strip()
 assert len({main_content(m) for m in models})==len(models),'Different part labels cannot hide duplicated main content.'
 return {'valid':True,'parts':len(models),'minutes_each':first['minutes_per_lesson'],'total_target_minutes':sum(m['duration_minutes'] for m in models),'limitation':'Sequence and declared durations only; meaningful balance and sufficiency require author review.'}

def validate_games(L,base,draft=False):
 files=set()
 version=tuple(int(x) for x in re.findall(r'\d+',L.get('skill_version','0.0.0'))[:3])
 for game in L.get('games',[]):
  assert game.get('title','').strip() and game.get('instructions','').strip() and game.get('when','').strip()
  assert game.get('kind') in {'quiz','pairs','sort','board'}
  if version>=(0,13,1):
   assert isinstance(game.get('selection_reason'),str) and game['selection_reason'].strip(),'New game needs a pedagogical selection_reason for the chosen mechanic.'
  path=PurePosixPath(game.get('file',''))
  assert str(path) not in {'','.'} and not path.is_absolute() and '..' not in path.parts and '\\' not in str(path)
  assert path.suffix=='.html' and str(path) not in files,'Each game needs a unique relative HTML file.'
  files.add(str(path))
  if not draft:
   html_file=base/path;assert html_file.is_file(),'Declared lesson game is missing.'
   if locale(L)=='en':
    class GameLanguage(HTMLParser):
     language=None
     def handle_starttag(self,tag,attrs):
      if tag=='html':self.language=dict(attrs).get('lang')
    parser=GameLanguage();parser.feed(html_file.read_text(encoding='utf-8'))
    assert parser.language=='en','English lesson needs an English game shell.'
if __name__=='__main__':
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--lesson');g.add_argument('--sequence',nargs='+');g.add_argument('--batch',nargs='+');p.add_argument('--base');p.add_argument('--draft',action='store_true');a=p.parse_args()
 paths=[Path(x) for x in (a.sequence or a.batch)] if (a.sequence or a.batch) else [Path(a.lesson)];models=[json.loads(x.read_text()) for x in paths]
 checks=[validate(model,Path(a.base) if a.base else path.parent,a.draft) for model,path in zip(models,paths)]
 result={'lessons':checks,'series':validate_series(models)} if a.sequence else {'lessons':checks,'batch':validate_batch(models)} if a.batch else checks[0]
 print(json.dumps(result,ensure_ascii=False))
