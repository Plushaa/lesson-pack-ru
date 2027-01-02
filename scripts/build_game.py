"""Build one portable HTML game from an authored bank and the bundled templates."""
from pathlib import Path
import argparse,json,hashlib,html,re
from lesson_locale import locale
ASSETS=Path(__file__).resolve().parent.parent/'assets/games'
KINDS={'quiz','pairs','sort','board'}

# Only trusted static template tokens are expanded, before authored text is inserted.
# For a bank without a locale, every token expands to the original v0.1.1 bytes.
_GAME_UI = {
 'start': ('Начать игру →', 'Start game →'),
 'no_timer': ('Без таймера. Обсуждайте решения всем классом.', 'No time limit. Talk through your answers as a class.'),
 'summary': ('Итог игры', 'Game summary'),
 'footer': ('Игра для закрепления материала урока', 'Classroom practice game'),
 'fullscreen_help': ('Полный экран — в меню браузера', 'Use the browser menu for full screen'),
 'fullscreen_off': ('Выйти из полного экрана', 'Exit full screen'),
 'fullscreen_on': ('На весь экран', 'Full screen'),
 'question_number': ('Вопрос ', 'Question '),
 'of': (' из ', ' of '),
 'correct_count': ('Верных ответов: ', 'Correct answers: '),
 'round_results': ('Итог раунда →', 'See results →'),
 'next_question': ('Следующий вопрос →', 'Next question →'),
 'correct_feedback': ('Верно. Разберём почему.', 'Correct. Here is why.'),
 'incorrect_feedback': ('Есть ошибка. Разберёмся.', 'Not quite. Here is why.'),
 'one_answer': ('Один верный ответ в каждом вопросе', 'Choose one answer per question.'),
 'round_done': ('Раунд завершён', 'Round complete'),
 'all_correct': ('Все ответы верны. Проверьте, получилось ли объяснить каждый из них.', 'All correct. Can you explain each answer?'),
 'review_missed': ('Разберите вопросы, в которых возникла ошибка.', 'Review the questions you missed.'),
 'play_again': ('Сыграть ещё раз', 'Play again'),
 'quiz_tag': ('Вопросы и объяснения', 'Questions and explanations'),
 'quiz_heading': ('Вопросы по теме урока', 'Lesson quiz'),
 'quiz_intro': ('Выберите ответ и проверьте ход рассуждения.', 'Choose an answer, then check your reasoning.'),
 'question': ('Вопрос', 'Question'),
 'read_question': ('Прочитайте условие', 'Read the question'),
 'answer': ('Ответ', 'Answer'),
 'choose': ('Сделайте выбор', 'Make your choice'),
 'review': ('Разбор', 'Review'),
 'check_explanation': ('Проверьте объяснение', 'Read the explanation'),
 'pairs_count': ('Найдено пар: ', 'Pairs found: '),
 'attempts': ('Попыток: ', 'Attempts: '),
 'matched': ('Пара найдена', 'Match found'),
 'not_matched': ('Пока не пара', 'Not a match'),
 'compare_cards': ('Сравните смысл двух карточек, затем закройте их.', 'Compare the two cards, then turn them face down.'),
 'card_number': ('Карточка ', 'Card '),
 'concept': ('Понятие', 'Concept'),
 'connection': ('Связь', 'Connection'),
 'turn_card': ('Открыть карточку ', 'Turn over card '),
 'turn_over': ('Открыть', 'Turn over'),
 'pairs_instruction': ('Откройте две карточки и найдите связанную пару.', 'Turn over two cards to look for a match.'),
 'restart': ('Начать заново', 'Start over'),
 'turn_back': ('Закрыть выбранные карточки', 'Turn these cards face down'),
 'show_results': ('Показать итог →', 'See results →'),
 'all_matched': ('Все пары найдены', 'All pairs matched'),
 'pairs_reflect': ('. Главное — объяснить связь в каждой паре.', '. Can you explain how each pair is connected?'),
 'reshuffle': ('Перемешать и сыграть ещё', 'Shuffle and play again'),
 'pairs_tag': ('Поиск соответствий', 'Matching game'),
 'pairs_heading': ('Найдите связь', 'Find the connection'),
 'card': ('Карточка', 'Card'),
 'turn_one': ('Откройте элемент', 'Turn over a card'),
 'match': ('Соответствие', 'Match'),
 'pair': ('Пара', 'Pair'),
 'explain_choice': ('Объясните выбор', 'Explain your choice'),
 'sorted': ('Распределено: ', 'Cards placed: '),
 'checked_correct': ('Проверено верно: ', 'Checked and correct: '),
 'select_card': ('Выбрать карточку ', 'Select card '),
 'sorted_correctly': ('Распределено верно', 'Correct group'),
 'try_again': ('Проверьте ещё раз', 'Check again'),
 'move_to_group': ('Поместить в группу «', 'Place in group “'),
 'in_group': (' в группе «', ' in group “'),
 'return_card': ('Вернуть выбранную', 'Remove selected card'),
 'check_groups': ('Проверить распределение', 'Check groups'),
 'remaining': ('Правильные карточки закреплены. Осталось исправить: ', 'Correct cards are locked in place. Cards to fix: '),
 'sort_help': ('Выберите карточку, затем нажмите название группы. После проверки верные карточки закрепляются.', 'Select a card, then choose a group. Correct cards stay in place when you check.'),
 'show_groups': ('Показать всё распределение', 'Show all correct groups'),
 'groups_reviewed': ('Распределение разобрано', 'Sorting review'),
 'all_sorted': ('Все карточки на месте', 'All cards sorted'),
 'perfect_sort': ('Все карточки распределены верно при первой проверке.', 'Every card was in the right group on the first try.'),
 'sort_first': ('Верно при первой проверке. Остальные карточки разобраны отдельно.', 'Cards correct on the first try. Review the others below.'),
 'host_shown': ('Распределение показано ведущим.', 'The teacher showed the correct groups.'),
 'sort_shown': ('Использован показ правильного распределения.', 'The correct groups were revealed.'),
 'sort_tag': ('Распределение по группам', 'Card sort'),
 'sort_heading': ('Разложите по смыслу', 'Sort the cards'),
 'sort_reason': ('Проверьте основание выбора', 'Explain why the card belongs here'),
 'team_name': ('Название команды ', 'Name for team '),
 'team': ('Команда ', 'Team '),
 'board_tag': ('Командное табло', 'Team challenge'),
 'board_heading': ('Выбирайте вопрос', 'Choose a question'),
 'warmup': ('Разогрев', 'Warm-up'),
 'analyse': ('Нужен разбор', 'Work it through'),
 'justify': ('Обоснуйте вывод', 'Justify your answer'),
 'choosing': ('Выбирает вопрос', 'Choosing the question'),
 'pass_turn': ('Можно передать ход', 'Select to give this team the turn'),
 'played_count': ('Сыграно вопросов: ', 'Questions played: '),
 'host_scores': ('Ответ оценивает ведущий', 'The teacher scores each answer'),
 'played': (', сыграно', ', already played'),
 'no_points': ('Без баллов', 'No points'),
 'undo': ('Отменить последний раунд', 'Undo last round'),
 'new_game': ('Новая игра', 'New game'),
 'reopen': ('Сыгранную ячейку можно открыть для разбора.', 'Open a completed question to review it.'),
 'tie': ('Ничья', 'Tie game'),
 'wins': (' — победа', ' wins'),
 'board_complete': ('Все вопросы сыграны. Можно открыть любую ячейку и обсудить решение.', 'All questions have been played. Select any one to discuss its answer.'),
 'reset_prompt': ('Начать новую игру и обнулить текущий счёт?', 'Start a new game and reset the scores?'),
 'reset': ('Начать новую игру', 'Start a new game'),
 'continue_game': ('Продолжить текущую', 'Keep playing'),
 'close': ('Закрыть', 'Close'),
 'award_to': ('Зачесть: ', 'Award points to '),
 'reveal_answer': ('Показать ответ', 'Show answer'),
 'round_no_points': ('Раунд завершён без баллов.', 'No points were awarded this round.'),
 'awarded_to': ('Баллы получила команда «', 'Points awarded to “'),
 'close_quote': ('»', '”'),
 'close_quote_period': ('».', '”.'),
 'html_lang': ('ru', 'en'),
 'grade_label': ("game.grade+' класс'", "'Grade '+game.grade"),
 'answer_alphabet': ('String.fromCharCode(1040+i)', 'String.fromCharCode(65+i)'),
 'cell_points': ("price+' очков'", "price+(price===1?' point':' points')"),
 'question_points': ("q.points+' очков'", "q.points+(q.points===1?' point':' points')"),
}
_UI_TOKEN = re.compile(r"__ui_([a-z0-9_]+)__")

def localize_game_template(text, language):
 column = 0 if language == "ru" else 1
 return _UI_TOKEN.sub(lambda m: _GAME_UI[m.group(1)][column], text)

def validate_game(g):
 language=locale(g)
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
  if language!=locale(lesson):raise ValueError('Game locale differs from source lesson.')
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
 language=locale(g)
 text=localize_game_template((ASSETS/'shell.html').read_text(),language)
 values={'__PAGE_TITLE__':html.escape(g['title']),'__GAME_DATA__':data,'__GAME_CSS__':(ASSETS/'style.css').read_text(),'__GAME_STATE__':(ASSETS/'state.js').read_text(),'__GAME_RUNTIME__':localize_game_template((ASSETS/'runtime.js').read_text(),language)}
 # Substitute once: never expand template-like text supplied by an author.
 text=re.sub(r"__PAGE_TITLE__|__GAME_(?:DATA|CSS|STATE|RUNTIME)__",lambda m:values[m.group()],text)
 out.write_text(text);return {**result,'output':str(out.resolve()),'bytes':out.stat().st_size,'external_resources':False}

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--game',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 print(json.dumps(build_game(json.loads(a.game.read_text()),a.out),ensure_ascii=False))
