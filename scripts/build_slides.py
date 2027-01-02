"""Compile authored SVGs with the configured PPT Master engine, then export PDF."""
import argparse,subprocess,sys,os,shutil,tempfile,json
from fit_native_text import fit
from pathlib import Path
from teacher_format import sync_teacher_notes
from lesson_locale import locale,stem
ROOT=Path(__file__).resolve().parents[1]
def run(args,log,env=None):
 p=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
 log.write_text(p.stdout)
 if p.returncode:raise RuntimeError(f'Command failed ({p.returncode}); see {log}')
def main():
 p=argparse.ArgumentParser();p.add_argument('--project',required=True);p.add_argument('--out');p.add_argument('--soffice');p.add_argument('--lesson');p.add_argument('--ppt-master', default=os.environ.get('PPT_MASTER_DIR') or (str(ROOT/'vendor/ppt-master') if (ROOT/'vendor/ppt-master/scripts/svg_to_pptx.py').is_file() else None));a=p.parse_args()
 project=Path(a.project).resolve();model=Path(a.lesson).resolve() if a.lesson else project.parent/'lesson.json'
 lesson=None
 if model.is_file():
  lesson=json.loads(model.read_text());locale(lesson);sync_teacher_notes(lesson,project)
 elif a.lesson:raise FileNotFoundError(model)
 if not a.out and lesson is None:p.error('Set --out when no lesson model is provided.')
 out=Path(a.out).resolve() if a.out else model.parent/(stem(lesson,'presentation')+'.pptx')
 val=project/'validation';val.mkdir(exist_ok=True)
 if not a.ppt_master:
  p.error('Set PPT_MASTER_DIR or pass --ppt-master with the PPT Master checkout.')
 eng=Path(a.ppt_master).expanduser().resolve()/'scripts'
 if not all((eng/name).is_file() for name in ('svg_quality_checker.py','svg_to_pptx.py')):
  p.error(f'PPT Master scripts are missing from {eng}.')
 run([sys.executable,eng/'svg_quality_checker.py',project,'--quick-generate','--canonical-authoring','--stage','final','--json'],val/'checker.log')
 run([sys.executable,eng/'svg_to_pptx.py',project,'--quick-generate','--with-notes','-t','fade','--transition-duration','0.25','-a','none','-o',out],val/'export.log')
 changed=fit(out)
 (val/'native-text-fit.json').write_text(json.dumps({'measured_frames_adjusted':changed}))
 office=a.soffice or shutil.which('soffice')
 if not office:raise RuntimeError('PPTX created; PDF requires the workspace LibreOffice/PowerPoint exporter. Supply --soffice.')
 with tempfile.TemporaryDirectory(prefix='lesson-slides-') as temp:
  t=Path(temp);shutil.copy2(out,t/'presentation.pptx');env=os.environ.copy();env['SAL_FONTPATH']=str(ROOT/'assets/fonts');env['TMPDIR']=tempfile.gettempdir()
  conf=t/'fonts.conf';conf.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>'+str(ROOT/'assets/fonts')+'</dir><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir><cachedir>'+str(t/'font-cache')+'</cachedir></fontconfig>');env['FONTCONFIG_FILE']=str(conf)
  run([office,'--headless','--convert-to','pdf','--outdir',t,t/'presentation.pptx'],val/'pdf-export.log',env)
  result=t/'presentation.pdf'
  if not result.exists():raise RuntimeError('Office did not produce a PDF; see pdf-export.log')
  shutil.copy2(result,out.with_suffix('.pdf'))
 print(json.dumps({'pptx':str(out),'pdf':str(out.with_suffix('.pdf'))},ensure_ascii=False))
if __name__=='__main__':main()
