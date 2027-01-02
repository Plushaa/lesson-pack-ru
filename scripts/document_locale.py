"""English wording for the renderer's fixed labels. Authored lesson text is never translated.

Russian labels double as message IDs so older models keep their exact wording.
"""
from pathlib import Path
from lesson_locale import locale, stem
from teacher_format import document_formats, has_expanded_teacher


_EN = {
    "Базовый уровень": "Core practice",
    "Чуть сложнее": "One step further",
    "Высокий уровень": "Challenge",
    "По горизонтали": "Across",
    "По вертикали": "Down",
    "Конспект преподавателя": "Teacher outline",
    "Развёрнутое объяснение": "Expanded teacher script",
    "Ответы и критерии": "Answers and marking criteria",
    "Учебный комплект": "Lesson Pack",
    "Развёрнутое объяснение по слайдам": "Teaching notes, slide by slide",
    "Готовый рассказ для теоретической части. Краткий конспект помогает ориентироваться на занятии; разбор тетради и материалы к завершению занятия находятся в нём. Самостоятельная работа начинается после всей презентации.": "Use this script to prepare the slide explanations. During the lesson, keep the teacher outline handy: it also covers the workbook discussion and the end of the lesson. Students start the workbook after the last slide.",
    "Содержание этой части: ": "Focus of this lesson: ",
    "Вопрос: ": "Ask: ",
    "Возможный ответ: ": "A possible answer: ",
    "Что записать ученикам": "What students should write down",
    "Дополнительная запись на этом слайде не требуется.": "Students do not need to copy anything from this slide.",
    "Рабочая тетрадь": "Workbook",
    "Фамилия и имя __________________________________  Дата ______________": "Name __________________________________  Date ______________",
    "Дополнительное закрепление · ": "Optional practice · ",
    "по темпу класса": "if time allows",
    "Общий раздел: ": "Unit: ",
    "Цель: ": "Aim: ",
    "Источники и дополнения: ": "Sources and additional material: ",
    "Опора на предыдущее занятие: ": "From the previous lesson: ",
    "Что рассказать": "Teaching notes",
    "Ожидаемый ответ: ": "Expected answer: ",
    "Рабочая тетрадь: ": "Workbook: ",
    "слайд ": "slide ",
    "слайды ": "slides ",
    "Помощь: ": "If students need help: ",
    "Если основная работа закончена раньше": "If students finish early",
    "Предложите отдельный лист «Резервные задания»: можно выбрать одно задание по затруднениям или интересу ученика. Это дополнительная практика уже объяснённых способов. Сохраните время на тест; резерв не обязателен для всех. Ответы и критерии — в общем ключе.": "Use the reserve tasks for extra practice. Choose a problem that revisits a difficult step or interests the student. Keep the full time for the test; students need not finish every reserve task. The answer key includes the marking criteria.",
    "Словарь преподавателя": "Teacher glossary",
    "Пример: ": "Example: ",
    "Различие: ": "Distinguish from: ",
    "Домашнее задание": "Homework",
    "Выдайте отдельный лист «Домашнее задание».": "Give each student the homework sheet.",
    "Решения и критерии находятся в учительском файле «Ответы и критерии».": "See Answers and marking criteria for worked answers and what to look for.",
    "Доклады к следующему занятию": "Short talks for the next lesson",
    "Тема следующего занятия: ": "Next lesson topic: ",
    "На следующем занятии: ": "Next time: ",
    "Можно показать: ": "Suggested example: ",
    "Цель занятия: ": "Lesson aim: ",
    "Что подготовить": "What to prepare",
    "Проектор с PowerPoint или локальным PDF; доступ к сети для основной части не нужен.": "Set up a projector and open the slide deck in PowerPoint or a PDF viewer. The main lesson works offline.",
    "На каждого: рабочая тетрадь, один из вариантов теста, ручка. Учителю: ключ и критерии.": "For each student: a workbook, one version of the test and a pen. For the teacher: the answer key and marking criteria.",
    "Необходимые предпосылки: ": "Prerequisites: ",
    "Основа и границы": "Sources and scope",
    "Результаты": "Learning outcomes",
    "Маршрут пары": "Lesson at a glance",
    " доп.": " (optional)",
    "Тест": "Test",
    "Устно": "Oral work",
    "Ориентир, мин": "Time (min)",
    "Слайды": "Slides",
    "Этап": "Stage",
    "Задания": "Tasks",
    "Организация работы": "Pacing",
    "Учитывайте фактический темп класса. Резерв не входит автоматически в основное время.": "Adjust the timing to your class. Reserve tasks are not part of the core lesson.",
    "Тетрадь: ": "Workbook: ",
    "Основание оценки: ": "Timing basis: ",
    "На экране: ": "On screen: ",
    "Если нужно больше времени": "If students need more time",
    "Если справились быстрее": "If students finish early",
    "Что можно сократить": "If time is short",
    "Объяснение и реплики": "Teaching notes",
    "Как провести": "Classroom steps",
    "Если возникло затруднение": "If students get stuck",
    "Опоры для объяснения и различения близких понятий.": "Use these examples to distinguish easily confused ideas.",
    "Тест ": "Test ",
    "Фамилия и имя __________________________________": "Name __________________________________",
    "Вариант ": "Version ",
    "Верно / Неверно. Объяснение:": "True / False. Explain your answer:",
    "АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩ": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    " · только для преподавателя": " · teacher copy",
    "Как проверять: ": "Marking guidance: ",
    "Тест · вариант ": "Test · Version ",
    "Верно": "True",
    "Неверно": "False",
    "Общий принцип оценивания": "Scoring",
    "Баллы указаны у каждого вопроса; открытые ответы оцениваются по критериям.": "The points available appear next to each question. Use the criteria above for written answers.",
    "Сопоставимость и обратная связь": "Comparing results and giving feedback",
    "Сопоставьте проверяемые умения и ошибки по отдельным заданиям, а не только общую сумму баллов.": "Compare the skills and errors on individual questions, not just the total scores.",
    "Ответы к резерву": "Reserve task answers",
    "Резервные задания": "Reserve tasks",
    "Для дополнительной практики после основной работы. Выполните задание, выбранное преподавателем.": "For extra practice after the main tasks. Complete the task your teacher selects.",
}


def label(lesson, russian):
    return russian if locale(lesson) == "ru" else _EN[russian]


def count_en(n, noun):
    return f"{n} {noun}" + ("" if n == 1 else "s")


def test_directions_en(questions):
    kinds = {q["kind"] for q in questions}
    directions = []
    if "mc" in kinds:
        directions.append("For each multiple-choice question, choose one answer.")
    if "tf" in kinds:
        directions.append("Mark each statement true or false and explain why.")
    if kinds - {"mc", "tf"}:
        directions.append("For written questions, give a short, complete answer.")
    return " ".join(directions)


def write_english_guide(lesson, materials, pack):
    """Make the teacher's quick-start guide from the actual files and lesson order."""
    materials, pack = Path(materials), Path(pack)
    rel = materials.relative_to(pack)
    def file(key, variant=None):
        return (rel / (stem(lesson, key, variant) + ".pdf")).as_posix()

    expanded = has_expanded_teacher(lesson)
    theory_first = lesson.get("lesson_flow") == "theory_then_workbook"
    slides = stem(lesson, "presentation")
    tests = ", ".join(file("test", v) for v in lesson["tests"])
    pages = count_en(len(lesson["student_pages"]), "workbook page")
    length = count_en(lesson["duration_minutes"], "minute")
    test_length = count_en(lesson["test_minutes"], "minute")
    grading = file("answers")
    contents = [
        f"• {slides}.pptx and {slides}.pdf: {count_en(len(lesson['slides']), 'slide')}. Edit the PowerPoint file; use the PDF to project a fixed layout.",
        f"• {file('teacher')}: the lesson outline, questions to ask and guidance for discussing the tasks.",
        f"• {file('workbook')}: {pages} to print for each student.",
        f"• {tests}: give each student one version and allow {test_length}.",
        f"• {grading}: answers and marking guidance. Keep this copy with the teacher.",
    ]
    if expanded:
        contents.append(f"• {file('expanded')}: a slide-by-slide teaching script for lesson preparation.")
    if lesson.get("reserve"):
        contents.append(f"• {file('reserve')}: optional extra practice for students who finish early.")
    has_homework = bool(lesson.get("homework", {}).get("tasks"))
    if has_homework:
        contents.append(f"• {file('homework')}: a separate take-home sheet.")
    editable = "docx" in document_formats(lesson)
    contents.append("Editable Word copies accompany the printable PDFs." if editable else "The printable materials are supplied as PDFs.")
    parts = [
        "HOW TO USE THIS LESSON PACK",
        f"{lesson['subject']} · Grade {lesson['grade']}\n{lesson['topic']} · {length}",
        "START HERE\n" + ("Read the expanded script before class. Use the shorter outline while teaching. " if expanded else "") + "Open the outline beside the presentation. Review the workbook, the test and the answer key before handing anything out.",
        "WHAT'S IN THE PACK\n" + "\n".join(contents),
        "LESSON SEQUENCE\n" + ("Teach the complete slide presentation first. The outline tells you what to explain and what students should record. Then move on to the workbook and discussion, followed by the test." if theory_first else "Follow the outline to alternate between the slide deck, workbook tasks and discussion. Let students try each problem before showing an answer.") + (" Hand out the homework at the end." if has_homework else ""),
    ]
    slide_no = {s["id"]: str(i) for i, s in enumerate(lesson["slides"], 1)}
    task_no = {t["id"]: str(i) for i, t in enumerate(lesson["tasks"], 1)}
    example = next((p for p in lesson.get("phases", []) if p.get("slide_ids") and p.get("task_ids")), None)
    if example:
        sn = ", ".join(slide_no[s] for s in example["slide_ids"])
        tn = ", ".join(task_no[t] for t in example["task_ids"])
        parts.append(f"For example, the outline links the stage “{example['title']}” to slide(s) {sn} and workbook task(s) {tn}. Use the workbook page references in the outline. Discuss students’ attempts before revealing the solution.")
    parts += [
        "CLASSROOM CHECKLIST\nOpen the presentation on the classroom computer. Print one workbook and one test per student. Keep the outline and answer key for yourself." + (" Print reserve tasks only if you intend to use them." if lesson.get("reserve") else ""),
        f"TIMING\nSet aside the full {test_length} for answering the test questions, in addition to handing out and collecting papers. Adjust other activities to the pace of the class.",
    ]
    if any(t.get("difficulty") for t in lesson["tasks"]):
        parts.append("DIFFICULTY LEVELS\nCore practice, One step further and Challenge describe how much reasoning and independent work a task takes. Optional tasks are marked separately.")
    if has_homework:
        parts.append(f"HOMEWORK\nUse {file('homework')} after the in-class practice. The teacher copy ({grading}) includes the answers. Homework is not included in the lesson time.")
    if lesson.get("next_topic") and lesson.get("next_reports"):
        parts.append(f"FOR THE NEXT LESSON\nNext topic: {lesson['next_topic']}. The end of the outline suggests short talks for students to prepare outside this lesson.")
    if lesson.get("series"):
        ser = lesson["series"]
        parts.append(f"LESSON SERIES\nLesson {ser['index']} of {ser['count']} in “{ser['topic']}”. Each lesson takes {count_en(ser['minutes_per_lesson'], 'minute')}. Focus here: {ser['part_focus']}")
    if lesson.get("games"):
        items = [f"• {g['file']}: {g['title']}. {g['instructions']} When to use it: {g['when']}" for g in lesson["games"]]
        parts.append("OFFLINE GAMES\n" + "\n".join(items) + "\nExtract the pack, then open the HTML file in a browser. No installation, account or internet connection is needed. Use games for practice, not in place of the independent test.")
    topics = materials / "Presentation_topics.pdf"
    if topics.is_file():
        parts.append(f"SHORT TALK TOPICS\n{(rel / topics.name).as_posix()} lists questions and examples for student talks. Allow separate time for any presentations.")
    parts.append("FILE FORMATS\nPrint PDFs. " + ("Edit the Word copies to adapt the handouts. " if editable else "") + "Edit the slides in PowerPoint. If you change a question, update its number, references and answer in the other materials.")
    if lesson["tasks"] and all(t.get("teaching_reference") for t in lesson["tasks"]):
        parts.append("LINKS BETWEEN THE WORKBOOK AND SLIDES\nThe outline gives a teaching reference for each workbook task: the relevant slide or earlier lesson and the method already taught.")
    path = pack / (stem(lesson, "guide") + ".txt")
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    return path
