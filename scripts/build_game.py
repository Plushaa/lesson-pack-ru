"""Build one portable HTML game from an authored bank and the bundled templates."""
from pathlib import Path
import argparse,json,hashlib,html
ASSETS=Path(__file__).resolve().parent.parent/'assets/games'
KINDS={'quiz','pairs','sort','board'}

def validate_game(g):
 assert g.get('kind') in KINDS,'Unknown game template.'
 assert all(isinstance(g.get(k),str) and g[k].strip() for k in ['title','topic','description']),'Game needs a title, topic and introduction.'
 key={'quiz':'questions','pairs':'pairs','sort':'items','board':'questions'}[g['kind']]
 items=g.get(key);assert isinstance(items,list) and items,'Game bank is empty.'
 assert len({i['id'] for i in items})==len(items),'Repeated item id.'
 for i in items:
  if g['kind']=='board':
   assert 'explanation' not in i or isinstance(i['explanation'],str),'Board explanation must be text when provided.'
  else:assert isinstance(i.get('explanation'),str) and i['explanation'].strip(),'Every item needs an explanation.'
  for block in i.get('blocks',[]):
   if block.get('kind')=='table':assert block.get('header') and isinstance(block.get('rows'),list) and block['rows'] and all(len(row)==len(block['header']) for row in block['rows']),'Table headers and rows do not align.'
   else:assert block.get('kind') in {'text','code'} and isinstance(block.get('text'),str) and block['text'].strip(),'Unsupported or empty content block.'
  if g['kind']=='quiz':assert i.get('question') and len(i['answers'])>=2 and len(set(i['answers']))==len(i['answers']) and type(i['correct']) is int and 0<=i['correct']<len(i['answers']),'Invalid quiz answer.'
  if g['kind']=='pairs':assert i.get('left') and i.get('right'),'Both sides of a pair are needed.'
  if g['kind']=='sort':assert i.get('blocks') and i.get('title'),'Sorting card needs readable content.'
  if g['kind']=='board':assert i.get('question') and i.get('answer') and type(i.get('points')) is int and i['points']>0,'Board question needs answer and positive points.'
 if g['kind']=='pairs':
  assert len({p['left'] for p in items})==len(items) and len({p['right'] for p in items})==len(items),'Duplicate pair faces.'
 if g['kind'] in {'sort','board'}:
  groups=g['groups'] if g['kind']=='sort' else g['categories'];ids={x['id'] for x in groups};assert len(ids)==len(groups)>=2 and all(x.get('title') and x['id'] for x in groups),'Need distinct named groups.'
  field='group_id' if g['kind']=='sort' else 'category_id';assert all(i[field] in ids for i in items),'Unknown group.'
  if g['kind']=='board':
   prices={i['points'] for i in items};assert len(items)==len(groups)*len(prices) and len({(i['category_id'],i['points']) for i in items})==len(items),'Board needs one question per category and price.'
 source=g.get('source')
 if source:
  path=Path(source['lesson_path']);raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==source['sha256'],'Source lesson changed.';lesson=json.loads(raw)
  assert g['topic']==lesson['topic'] and g.get('grade')==lesson['grade'],'Game differs from selected lesson.'
  slides={s['id'] for s in lesson['slides']};methods={m['id'] for m in lesson['learning_methods']}
  for item in items:
   ref=item.get('teaching_reference',{});assert ref.get('method_ids') and set(ref['method_ids'])<=methods,'Missing learning method.'
   assert ref.get('slide_ids') and set(ref['slide_ids'])<=slides,'Unknown or missing teaching slide.'
 return {'kind':g['kind'],'items':len(items),'source_reference_checked':bool(source)}

def public_data(value):
 if isinstance(value,dict):return {k:public_data(v) for k,v in value.items() if k not in {'source','teaching_reference','verification','author_notes','teacher_notes'}}
 if isinstance(value,list):return [public_data(v) for v in value]
 return value

def build_game(g,out):
 result=validate_game(g);out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
 data=json.dumps(public_data(g),ensure_ascii=False).replace('<','\\u003c')
 text=(ASSETS/'shell.html').read_text()
 values={'__PAGE_TITLE__':html.escape(g['title']),'__GAME_DATA__':data,'__GAME_CSS__':(ASSETS/'style.css').read_text(),'__GAME_STATE__':(ASSETS/'state.js').read_text(),'__GAME_RUNTIME__':(ASSETS/'runtime.js').read_text()}
 for marker,value in values.items():text=text.replace(marker,value)
 out.write_text(text);return {**result,'output':str(out.resolve()),'bytes':out.stat().st_size,'external_resources':False}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--game',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 print(json.dumps(build_game(json.loads(a.game.read_text()),a.out),ensure_ascii=False))
