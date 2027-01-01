# Map scale: from centimetres to metres and back

[Русская версия](README.md) · [Project documentation](../../README.md) · [Download the complete lesson](https://github.com/Plushaa/lesson-pack-ru/releases/download/v0.1.1/map-scale-lesson.zip)

**Mathematics · Grade 6 · 44-minute teaching plan.** The 14-slide sequence builds understanding of scale as a ratio of two lengths expressed in identical units. The lesson then moves from worked examples to independent tasks and a short assessment. Prerequisite: metric length conversions.

This is an English guide to a Russian-language teaching example; headings and content in the downloadable documents are Russian. Every exercise and diagram is original. The duration is a planning estimate, not the result of a classroom trial.

![A worked example from the lesson](preview.png)

## What students learn

- Read a notation such as 1:100 as a ratio, not a division involving unequal units.
- Use scale to convert plan lengths into real-world lengths. Handle paths consisting of several straight segments.
- Compute a plan length from the real-world distance and check the result using the inverse operation.
- Recover a scale from a pair of corresponding lengths and compare candidate scales for a practical plan.

The planned route is 18 minutes of explanation with worked examples and discussion, 17 minutes of practice and review, and 9 minutes for the assessment and distribution.

## Files

| Material | Purpose |
| --- | --- |
| [Presentation PDF](Презентация.pdf) | Classroom display, readily viewable |
| [PowerPoint](Презентация.pptx) | Editable shapes, text and teacher notes |
| [Workbook PDF](Материалы/Рабочая_тетрадь.pdf) | Independent practice |
| [Test PDF](Материалы/Тест_вариант_А.pdf) | Short individual assessment |
| [Answers and criteria PDF](Материалы/Ответы_и_критерии.pdf) | Worked solutions and scoring |
| [Teacher outline PDF](Материалы/Конспект_преподавателя.pdf) | Compact teaching route |
| [Expanded teacher script PDF](Материалы/Развёрнутое_объяснение.pdf) | Detailed explanations aligned with slide notes |
| [Homework PDF](Материалы/Домашнее_задание.pdf) | Further practice |
| [Reserve tasks PDF](Материалы/Резервные_задания.pdf) | Additional exercises |
| [Teacher instructions](Как_пользоваться_комплектом.txt) | Which files to use and when |
| [Lesson JSON](lesson.json) and [SVGs](slides/svg_output/) | Editable source model and presentation artwork |

## Reproduce the build

Follow the [project installation instructions](../../README.md#install). Set `PPT_MASTER_DIR` to the verified PPT Master 6.8.0 checkout's `skills/ppt-master` directory and install LibreOffice. In a separate checkout of the project, run:

```sh
D=examples/map-scale
python scripts/validate_lesson.py --lesson "$D/lesson.json" --base "$D"
python scripts/build_documents.py --lesson "$D/lesson.json" --outdir "$D/Материалы"
python scripts/build_slides.py --project "$D/slides" --lesson "$D/lesson.json" --out "$D/Презентация.pptx" --ppt-master "$PPT_MASTER_DIR" --soffice "$(command -v soffice)"
```

If LibreOffice is installed outside PATH, give its full executable path as `--soffice`. Update the JSON and matching SVGs together; the notes are regenerated from the JSON. Review the rendered pages and answer key after content changes. Packaging is gated by hashes and author review. The [automatic checks](../../tests/) verify structural consistency, not classroom efficacy.

The example contains no real student data, textbook scans or copied maps. Its original content is covered by the [project licence](../../LICENSE); bundled fonts retain their separate [notices](../../NOTICE.md).
