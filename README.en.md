# Lesson Pack

[English lesson](examples/map-scale-en/README.md) · [Русский урок](examples/map-scale/README.md) · [Русская версия / Russian instructions](README.ru.md) · [Public releases](https://github.com/Plushaa/lesson-pack-ru/releases)

<a name="что-делает"></a>

A Codex skill for preparing lessons in **Russian or English**. A teacher supplies a topic, grade and duration. One lesson model feeds the editable PowerPoint, teacher notes, printable exercises, tests and answer key. Slides introduce the methods that students later practice. A validator catches structural mismatches; it does not judge teaching quality or replace checking the answers.

## Try a complete lesson

**Grade 6 mathematics: map scale (44-minute plan).** A 14-slide sequence explains how to read a scale, convert between plan and real distances, handle units and select a suitable scale. Students then solve a worksheet and short test. The answer key and two teacher guides are separate.

[English lesson and sources](examples/map-scale-en/README.md) · [Download English ZIP](https://github.com/Plushaa/lesson-pack-ru/releases/download/v0.2.0/map-scale-lesson-en.zip)

[Russian lesson and sources](examples/map-scale/README.md) · [Download Russian ZIP](https://github.com/Plushaa/lesson-pack-ru/releases/download/v0.2.0/map-scale-lesson-ru.zip)

![Four slides from the English demonstration](examples/map-scale-en/preview.png)

The presentation is editable and both the PDFs and source files can be viewed without a Codex account. This is an original teaching demonstration, not a classroom efficacy study.

## Language profiles

Choose the teaching language independently of country, topic and grade:

* **English:** set `"locale": "en"` for English headings, assessment labels, teacher notes, optional games, printable and archive names. The [full English map-scale lesson](examples/map-scale-en/README.md) contains the same 14-slide, 44-minute teaching route and mathematics as the Russian example.
* **Russian:** set `"locale": "ru"` or omit the field. The established Russian filenames, instructions, rendering and curriculum behavior are retained. The [Russian example](examples/map-scale/README.md) is unchanged.

Author the lesson in the selected language. The renderer localizes fixed interface text and filenames; it does not automatically translate your free-text content. English does not imply British, American or any other national curriculum. Explicitly supply the relevant source if alignment is required. See [language profiles and output names](references/language-profiles.md).

**Try the English profile:** in Codex, request `Use $lesson-pack-ru. Prepare a complete lesson in English about map scale for Grade 6, 44 minutes. Use locale en.` For Russian, explicitly choose locale ru. The same skill entry point supports both profiles.

Both profiles are included in [v0.2.0](https://github.com/Plushaa/lesson-pack-ru/releases/tag/v0.2.0). Russian remains the default; previous models do not have to change.


## Teacher use and feedback

The maintainer reports that **more than ten teachers he knows use Lesson Pack locally to prepare lessons**, and that their feedback informed most improvements. This is the maintainer's account, not an independently verified user count or GitHub traffic figure.

The local development record documents numbered lesson trials through Trial 13 and separate internal skill revisions. Improvements include clearer task instructions, teacher guidance tied to the slides, review-gated delivery and separate concise and expanded teaching scripts. Read [the development and feedback record](USER_FEEDBACK.md#development-record) for the documented changes.

**Teachers: [share your experience](https://github.com/Plushaa/lesson-pack-ru/issues/new?template=teacher-feedback.md).** Open the link, sign in or create a GitHub account if needed, answer the short questions honestly, and select **Submit new issue**. Issues are public; do not include personal or school-identifying details. [Feedback instructions and a private alternative](USER_FEEDBACK.md).

<a name="запуск-в-codex"></a>

## Install

Install the bilingual release in a new working directory (not over an existing installation):

```sh
mkdir -p .agents/skills
git clone --branch v0.2.0 https://github.com/Plushaa/lesson-pack-ru.git .agents/skills/lesson-pack-ru
cd .agents/skills/lesson-pack-ru
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Open Codex in the parent project. Start a new session and explicitly invoke the skill. For example: `$lesson-pack-ru: подготовь урок «Масштаб плана», 6 класс, 44 минуты. Нужны презентация, задания и ключ.` If you already have this skill installed, use a separate project for this test; do not overwrite your working copy.

<a name="исходники-навыка"></a>

## What runs where

* **Codex** authors the model, explanations and slide sources; authoring depends on your Codex access. The Python scripts render or validate an existing model locally; they do not call a model or require an API key.
* **Core**: Python 3.12 and [requirements.txt](requirements.txt) for printable materials. See the [English example](examples/map-scale-en/README.md) or [Russian example](examples/map-scale/README.md) for a reproducible build.
* **Slides**: install [PPT Master v6.8.0](https://github.com/hugohe3/ppt-master/tree/v6.8.0) and its slide-export dependencies separately. Set `PPT_MASTER_DIR` to its **skills/ppt-master** directory; install LibreOffice for PDF conversion. Use `--soffice` when the executable is not on PATH. The bundled fonts are listed in [NOTICE](NOTICE.md).
* **Optional**: `pypdf`, `pypdfium2` and Pillow when reading permitted PDF sources; Tesseract for scans. None of these are needed for the original example or basic tests.

The original working workflow also supports an optional offline curriculum catalog for grades 9–11 informatics. See [local setup and source provenance](references/curriculum.md). Four external source PDFs are not redistributed.

[Working-version compatibility](references/compatibility.md) lists which components are unchanged and which are configured separately.

Minimal tested slide rebuild setup on macOS (install LibreOffice separately):

```sh
python -m pip install -r requirements-slides.txt
git clone --depth 1 --branch v6.8.0 https://github.com/hugohe3/ppt-master.git ../ppt-master-v6.8.0
export PPT_MASTER_DIR="$(cd ../ppt-master-v6.8.0/skills/ppt-master && pwd)"
```

<a name="версии-и-лицензии"></a>

## Version and contribution

The current bilingual release is [v0.2.0](https://github.com/Plushaa/lesson-pack-ru/releases/tag/v0.2.0), an extension of the working skill 0.13.1 and teaching schema 7. The default locale and Russian outputs remain backward-compatible. The earlier releases [v0.1.1](https://github.com/Plushaa/lesson-pack-ru/releases/tag/v0.1.1) and [v0.1.0](https://github.com/Plushaa/lesson-pack-ru/releases/tag/v0.1.0) remain available.

## How to change a lesson

Edit its `lesson.json` and any associated SVGs. Run the [validator](scripts/validate_lesson.py) and rebuild. Read the resulting pages and solve the tasks before packaging. The [release gate](scripts/release_pack.py) checks that the reviewed files have not since changed. Structural tests cannot confirm a class's actual timing or whether the lesson worked in practice.

[Schema (RU)](references/lesson-schema.md) · [Development history](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE) / [third-party notices](NOTICE.md)
