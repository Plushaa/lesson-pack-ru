"""Package teacher-ready files only after review of their current bytes.
Semantic judgments remain the author-agent's responsibility; this gate prevents
missing, failed, or stale judgments from silently becoming a released ZIP.
"""
import argparse,hashlib,json
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZIP_DEFLATED
from validate_lesson import validate
from lesson_locale import stem,locale
from teacher_format import document_formats,has_expanded_teacher
REQUIRED_CHECKS=('teaching_support','independent_practice','assessment','homework','reserve','teacher_navigation','scope_and_sources','pace_and_sequence','rendered_formats')
def required_review_checks(model):
 return REQUIRED_CHECKS+(('games',) if model.get('games') else ())+(('teacher_narrative',) if has_expanded_teacher(model) else ())+(('language_consistency',) if locale(model)=='en' else ())
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def delivery_files(model,base,fonts=None):
 base=Path(base);fonts=Path(fonts) if fonts else Path(__file__).resolve().parent.parent/'assets/fonts'
 names=[stem(model,'presentation')+'.pptx',stem(model,'presentation')+'.pdf',stem(model,'guide')+'.txt']
 document_stems=[stem(model,k) for k in ('teacher','workbook','answers','homework','reserve')]+[stem(model,'test',str(letter)) for letter in model['tests']]
 if has_expanded_teacher(model):document_stems.append(stem(model,'expanded'))
 names=[*names,*[stem(model,'materials')+'/'+document_stem+'.'+extension for document_stem in document_stems for extension in document_formats(model)]]
 files={name:base/name for name in names}
 for game in model.get('games',[]):
  path=PurePosixPath(game['file'])
  if path.is_absolute() or '..' in path.parts or '\\' in str(path) or path.suffix!='.html' or str(path) in files:raise ValueError('Invalid or duplicate declared game path.')
  files[str(path)]=base/path
 if fonts.is_dir():
  for path in sorted(fonts.iterdir()):
   if path.is_file() and path.suffix.lower() in ('.ttf','.otf','.txt'):files[stem(model,'fonts')+'/'+path.name]=path
 missing=[str(path) for path in files.values() if not path.is_file()]
 if missing:raise ValueError('Missing lesson deliverables: '+', '.join(missing))
 return files

def verify_review(model_path,review,files):
 if review.get('model_sha256')!=digest(model_path):raise ValueError('Review is stale: the lesson model changed.')
 expected={name:digest(path) for name,path in files.items()}
 if review.get('file_sha256')!=expected:raise ValueError('Review is stale or incomplete: the current delivery files do not match it.')
 checks=review.get('checks',{})
 model=json.loads(Path(model_path).read_text())
 for key in required_review_checks(model):
  check=checks.get(key,{})
  if check.get('status')!='pass' or not str(check.get('evidence','')).strip():raise ValueError('Missing or failed author review: '+key)
 return expected

def release(model_path,review_path,out,fonts=None):
 model_path=Path(model_path);model=json.loads(model_path.read_text());validate(model,model_path.parent)
 files=delivery_files(model,model_path.parent,fonts);review=json.loads(Path(review_path).read_text());expected=verify_review(model_path,review,files)
 out=Path(out);out.parent.mkdir(parents=True,exist_ok=True);temporary=out.with_name(out.name+'.building');prefix=model_path.parent.name+'/'
 try:
  with ZipFile(temporary,'w',ZIP_DEFLATED,compresslevel=6) as archive:
   for name,path in files.items():archive.write(path,prefix+name)
  with ZipFile(temporary) as archive:
   if archive.testzip() is not None:raise ValueError('ZIP integrity failed.')
   if set(archive.namelist())!={prefix+n for n in files}:raise ValueError('ZIP contents differ from the requested lesson.')
   for name,sha in expected.items():
    if hashlib.sha256(archive.read(prefix+name)).hexdigest()!=sha:raise ValueError('ZIP bytes differ: '+name)
  temporary.replace(out)
 except BaseException:
  temporary.unlink(missing_ok=True);raise
 return {'path':str(out),'entries':len(files),'bytes':out.stat().st_size,'sha256':digest(out),'crc':'pass','all_files_match_review':True,'includes_skill':False}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--lesson',required=True);p.add_argument('--review',required=True);p.add_argument('--out',required=True);p.add_argument('--fonts');a=p.parse_args()
 try:result=release(a.lesson,a.review,a.out,a.fonts)
 except (ValueError,AssertionError,FileNotFoundError,KeyError) as error:raise SystemExit('Release blocked: '+str(error))
 print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
