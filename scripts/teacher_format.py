"""Teacher outputs and narration measurements; semantic sufficiency needs review."""
import math,re
from pathlib import Path
from lesson_locale import choose,locale

def has_expanded_teacher(lesson):
 return isinstance(lesson.get('version'),int) and lesson['version']>=7

def document_formats(lesson):
 formats=lesson.get('document_formats',['pdf'] if has_expanded_teacher(lesson) else ['docx','pdf'])
 assert isinstance(formats,list) and formats and all(isinstance(x,str) and x in {'pdf','docx'} for x in formats),'Document formats must be pdf and optionally docx.'
 assert len(set(formats))==len(formats) and 'pdf' in formats,'PDF is required; duplicate formats are not allowed.'
 return formats

def theory_steps(lesson):
 return [step for phase in lesson['phases'] if phase.get('kind')=='theory' for step in phase['steps']]

def validate_teacher_content(lesson):
 locale(lesson);document_formats(lesson)
 version=tuple(int(x) for x in re.findall(r"\d+",lesson.get("skill_version","0.0.0"))[:3])
 if version>=(0,13,0):assert has_expanded_teacher(lesson),"Skill0.13+ requires lesson schema7 or newer."
 if not has_expanded_teacher(lesson):return
 assert lesson.get('lesson_flow')=='theory_then_workbook','Two teacher files require the theory-first structure.'
 for step in theory_steps(lesson):
  full=step.get('expanded_say')
  assert isinstance(full,str) and full.strip(),'Every theory step needs expanded_say for the second teacher PDF.'
  assert re.sub(r'\s+',' ',full).strip()!=re.sub(r'\s+',' ',step['say']).strip(),'Expanded narration cannot simply copy the short explanation.'
 pacing=lesson.get('narration_pacing',{})
 def interval(value,positive=False):
  return isinstance(value,list) and len(value)==2 and all(type(x) in (int,float) and math.isfinite(x) for x in value) and (0<value[0] if positive else 0<=value[0]) and value[0]<=value[1]
 assert interval(pacing.get('assumed_wpm'),True),'Declare the assumed speaking-rate range; it is not a measured class rate.'
 assert interval(pacing.get('additional_minutes')),'Declare a nonnegative range for demonstrations, notes and discussion.'
 assert isinstance(pacing.get('basis'),str) and pacing['basis'].strip(),'Relate non-speech time to concrete lesson actions.'

def narration_stats(lesson):
 if not has_expanded_teacher(lesson):return None
 validate_teacher_content(lesson)
 words=sum(len(re.findall(r'\b\w+\b',step['expanded_say'])) for step in theory_steps(lesson))
 pacing=lesson['narration_pacing'];slow,fast=pacing['assumed_wpm'];extra=pacing['additional_minutes']
 speech=[words/fast,words/slow];estimated=[speech[i]+extra[i] for i in range(2)]
 declared=[sum(p['duration_estimate'][i] for p in lesson['phases'] if p.get('kind')=='theory') for i in range(2)]
 return {'spoken_words':words,'assumed_wpm':[slow,fast],'pure_speech_minutes':[round(x,1) for x in speech],
         'additional_minutes':extra,'estimated_theory_minutes':[round(x,1) for x in estimated],
         'declared_theory_minutes':declared,'estimate_ranges_overlap':max(estimated[0],declared[0])<=min(estimated[1],declared[1]),
         'limitation':'Arithmetic plausibility only, not proof of pedagogical depth or measured lesson time.'}

def sync_teacher_notes(lesson,project):
 """Generate slide notes from the same narration and student records as the PDFs."""
 if not has_expanded_teacher(lesson):return []
 validate_teacher_content(lesson);folder=Path(project)/'notes';folder.mkdir(parents=True,exist_ok=True);written=[]
 for slide in lesson['slides']:
  steps=[step for step in theory_steps(lesson) if slide['id'] in step['slide_ids']]
  assert steps,'Slide has no teacher explanation.'
  speech=[]
  for step in steps:
   speech.append(step['expanded_say'])
   for qa in step.get('qa',[]):speech.extend([choose(lesson,'Вопрос: ','Question: ')+qa['question'],choose(lesson,'Возможный ответ: ','Possible answer: ')+qa['expected']])
  text='# '+slide['title']+'\n\n'+choose(lesson,'Что рассказать','What to explain')+'\n\n'+'\n\n'.join(speech)+'\n\n'+choose(lesson,'Что записать ученикам','What students should write')+'\n\n'
  text+='\n'.join(slide['student_notes']) or choose(lesson,'Дополнительная запись не требуется.','No additional notes are needed.')
  path=folder/(Path(slide['svg']).stem+'.md');path.write_text(text+'\n');written.append(str(path))
 return written
