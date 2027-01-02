# Language profiles / Языковые профили

Set `"locale": "en"` for English teaching materials, or `"locale": "ru"` for Russian. An absent value means Russian so existing models and hand-off paths still work. Other values are rejected. The option is independent of the topic, grade, duration and school system. The model language also determines the language of fixed document labels, editable PowerPoint notes, optional local games and package paths.

**The engine does not translate an existing lesson automatically.** Author the title, subject, explanations, questions, answers, sample code comments, table labels, captions, note prompts, grading rubrics and all other free text in the requested language before rendering. For English, use natural classroom terminology, decimal dots when customary, standard SI units (e.g. cm, m), Latin A/B test labels, and clear American or British spelling consistently. Keep stable IDs (e.g. S1, T1, O1), schema keys and enum values unchanged. Author SVGs in that language, adapting text size/layout and leaving the meaningful content native and editable. Avoid assumed equivalence of national curricula; the Russian informatics catalog is opt-in in the English profile and cannot establish foreign curriculum alignment.

## Canonical output paths

| Purpose | RU (legacy default) | EN |
| --- | --- | --- |
| Presentation | Презентация.pptx / .pdf | Presentation.pptx / .pdf |
| Teacher guide | Как_пользоваться_комплектом.txt | How_to_use_the_pack.txt |
| Materials folder | Материалы/ | Materials/ |
| Workbook | Рабочая_тетрадь.pdf | Workbook.pdf |
| Compact teacher guide | Конспект_преподавателя.pdf | Teacher_outline.pdf |
| Full teacher narration | Развёрнутое_объяснение.pdf | Expanded_teacher_script.pdf |
| Answer key | Ответы_и_критерии.pdf | Answers_and_criteria.pdf |
| Homework | Домашнее_задание.pdf | Homework.pdf |
| Reserve | Резервные_задания.pdf | Reserve_tasks.pdf |
| Tests (per variant) | Тест_вариант_А.pdf | Test_variant_A.pdf |
| Fonts and notices | Шрифты/ | Fonts/ |

Use separate lesson directories for the languages. File names are not translated manually; the same `scripts/lesson_locale.py` mapping is used by document rendering and the final ZIP gate. The optional DOCX format uses the same stems. `build_slides.py` can infer the canonical presentation basename when `--out` is omitted and an explicit or adjacent model is available. If the old working installation has its own files, test the new profile in an independent directory.

## Authoring and checking

1. Ask for the output language only if unclear; respect an explicitly requested language. Build the topic and prerequisites from the user request, not the sample.
2. Choose the language profile in `lesson.json` and any linked game bank. Write a coherent lesson model, then SVG slides in the same profile.
3. Validate the structure; build the documents and the presentation. Review actual rendered pages and the editable slide notes, solve all tasks, and ensure the assessment doesn't disclose answers.
4. For EN, include the required review check `language_consistency` in the internal review and describe actual evidence, including labels, units, test variants and consistent filenames. Run the existing release gate to package the reviewed bytes. This check is not an automatic language detector.

## Русская версия

Поле `locale` устанавливает профиль `ru` или `en`; отсутствие поля сохраняет прежний русский режим. Автоматического перевода авторского материала нет. Пиши всю тему, объяснения, задачи, ответы и SVG на выбранном языке; сборщик обеспечит интерфейс, заголовки и имена. Не переименовывай файлы вручную. Профиль языка не определяет страну или учебную программу. Если учитель явно запросил российскую программу для английского урока, подключи её с проверенным происхождением; не подменяй ею другую национальную программу.
