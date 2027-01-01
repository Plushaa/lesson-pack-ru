# Lesson Pack

[Русская версия / Russian](README.ru.md) · [Example lesson (English guide)](examples/map-scale/README.en.md) · [Public releases](https://github.com/Plushaa/lesson-pack-ru/releases)

<a name="что-делает"></a>

A Codex skill for preparing lessons in **Russian**. A teacher supplies a topic, grade and duration. One lesson model feeds the editable PowerPoint, teacher notes, printable exercises, tests and answer key. Slides introduce the methods that students later practice. A validator catches structural mismatches; it does not judge teaching quality or replace checking the answers.

## Try a complete lesson

**Grade 6 mathematics: map scale (44-minute plan).** A 14-slide sequence explains how to read a scale, convert between plan and real distances, handle units and select a suitable scale. Students then solve a worksheet and short test. The answer key and two teacher guides are separate.

[Download the ready-to-use ZIP](https://github.com/Plushaa/lesson-pack-ru/releases/download/v0.1.1/map-scale-lesson.zip) · [English guide to the materials and build commands](examples/map-scale/README.en.md) · [Russian example](examples/map-scale/README.md)

![A worked example from the demonstration](examples/map-scale/preview.png)

The presentation is editable and both the PDFs and source files can be viewed without a Codex account. This is an original teaching demonstration, not a classroom efficacy study.

## Language support

The repository has English and Russian documentation. The verified skill and generated student/teacher materials are currently **Russian-language**. The model accepts free-text content, but built-in document headings, teacher notes, some number-format conventions, commands for the agent, and optional curriculum profiles are Russian-oriented. A complete English lesson generator is not included or claimed. Non-Russian speakers can inspect, reproduce, adapt and contribute to the engine using the English guide; English teaching-output localization is a possible future contribution.

<a name="запуск-в-codex"></a>

## Install

In a new working directory (not over an existing installation):

```sh
mkdir -p .agents/skills
git clone --branch v0.1.1 https://github.com/Plushaa/lesson-pack-ru.git .agents/skills/lesson-pack-ru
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
* **Core**: Python 3.12 and [requirements.txt](requirements.txt) for printable materials. See the [example](examples/map-scale/README.en.md) for a reproducible build.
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

The enhanced public release is [v0.1.1](https://github.com/Plushaa/lesson-pack-ru/releases/tag/v0.1.1). The [first release v0.1.0](https://github.com/Plushaa/lesson-pack-ru/releases/tag/v0.1.0) remains archived. Both use skill 0.13.1 and teaching schema 7; this release updates the sample and documentation, not the teaching engine.

## How to change a lesson

Edit its `lesson.json` and any associated SVGs. Run the [validator](scripts/validate_lesson.py) and rebuild. Read the resulting pages and solve the tasks before packaging. The [release gate](scripts/release_pack.py) checks that the reviewed files have not since changed. Structural tests cannot confirm a class's actual timing or whether the lesson worked in practice.

[Schema (RU)](references/lesson-schema.md) · [Development history](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE) / [third-party notices](NOTICE.md)
