# Map scale: from centimetres to metres and back

[Download the complete English lesson (ZIP)](https://github.com/Plushaa/lesson-pack-ru/releases/download/v0.2.0/map-scale-lesson-en.zip) · [Russian lesson](../map-scale/README.md) · [Project documentation](../../README.md)

**Mathematics · Grade 6 · 44 minutes · no textbook or sign-up required.** This is a complete English-language lesson pack. Pupils learn to read numerical scales, convert lengths in both directions, recover a missing scale, and choose a drawing that fits the available space. All relevant dimensions are labelled; pupils do not need to measure the screen.

![Lesson slides showing a flower bed, a route, the reverse conversion and a choice of scale](preview.png)

### Ready to use

- **Present:** [14-slide presentation (PDF)](Presentation.pdf) or [editable PowerPoint with speaker notes](Presentation.pptx).
- **Hand out:** [three-page workbook](Materials/Workbook.pdf) and [seven-minute assessment](Materials/Test_variant_A.pdf). There is also separate [homework](Materials/Homework.pdf) and an [optional reserve task](Materials/Reserve_tasks.pdf).
- **Keep for teaching:** [answers and marking criteria](Materials/Answers_and_criteria.pdf), [teacher outline](Materials/Teacher_outline.pdf), [expanded teacher script](Materials/Expanded_teacher_script.pdf), and [how to use the pack](How_to_use_the_pack.txt).

The suggested timing is 18 minutes for the explanation, 17 minutes for practice and checking, and 9 minutes for the assessment and handling the papers. These are author estimates, not measured classroom timings. Pupils need paper, a pencil, familiarity with units of length and basic decimal arithmetic.

### Adapt and rebuild the example

[lesson.json](lesson.json) is the common source for the explanations, questions, answers and teacher script (schema 7, locale `en`). The 14 editable SVG sources are in [slides/svg_output](slides/svg_output). If an edit changes visible slide text or a numerical example, update both the relevant SVG and the model. Speaker notes are generated from the model during the build.

After installing the repository's dependencies, run the following from the repository root (make a copy of the example before experimenting):

```sh
D=examples/map-scale-en
python3 scripts/validate_lesson.py --lesson "$D/lesson.json" --base "$D"
python3 scripts/build_documents.py --lesson "$D/lesson.json" --outdir "$D/Materials"
python3 scripts/build_slides.py --project "$D/slides" --lesson "$D/lesson.json" --out "$D/Presentation.pptx" --ppt-master "$PPT_MASTER_DIR" --soffice "$(command -v soffice)"
```

Set `PPT_MASTER_DIR` to the PPT Master 6.8.0 directory that contains `scripts/svg_quality_checker.py` and `scripts/svg_to_pptx.py`. LibreOffice is used for the PDF copy of the presentation. If `soffice` is not on your PATH, give its full path. Recheck the calculations and review the rendered pages after editing: structural validation does not replace these steps.

All examples, diagrams and questions were created for this demonstration. It contains no scanned textbooks, real maps or pupil records.
