# Compatibility with the working skill

The v0.2.0 bilingual release adds an optional English locale while retaining the default Russian profile. Both use the same schema; existing models without a locale remain Russian. The unchanged Russian demonstration and the new English demonstration were independently rebuilt and compared to their respective reference artifacts.

This public distribution uses **skill 0.13.1 and teaching schema 7**. The first public distribution tag (`v0.1.0`) is not a downgrade of the teaching engine.

* Document rendering, game generation, Boolean exercises, crossword layout, PowerPoint text fitting, OCR, local PDF reading, review-gated ZIP packaging, teacher notes and lesson validation use the working implementation.
* The slide wrapper accepts a separate, pinned PPT Master checkout; an existing local `vendor/ppt-master` still works. The external converter is not relicensed or bundled. LibreOffice is used for the PDF.
* Curriculum validation for grades 9–11 informatics is included. [Local setup](curriculum.md) rebuilds the same six profiles from permitted, pinned source PDFs. Profile selection, grade outcomes and topic lookup were compared with the working installation for both levels of all three grades. No curriculum or textbook text is shipped. A topic-only informatics model that requires a missing reference is rejected rather than silently approved.
* An external textbook catalog is opt-in. The original book collection, demonstration classrooms, personal file paths, prior lesson archives and development journals are intentionally not in the distribution.
* The [map-scale example](../examples/map-scale/README.md) is new. It is not a renamed lesson from the earlier trials. The three compact SVG layout patterns in `assets/examples` also use new illustrative data.

The tests cover model and teacher-note consistency, editable slide structure, printable materials, source selection, games and the release gate. Human review of subject accuracy and the rendered pages is separate from passing these tests.
