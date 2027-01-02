# Changelog

## Documentation: teacher feedback and development record

Added a clear maintainer-attributed account of local teacher use and a simple public feedback template. See [teacher use, feedback instructions and recorded development changes](USER_FEEDBACK.md). The documentation separates reported adoption from the historical trial sequence; no teacher endorsements or independently verified adoption figures are claimed. This is a documentation update, not a new software release.

## v0.2.0 · Bilingual Russian and English lesson profiles

* A strict RU/EN language profile selects built-in PDF/DOCX labels, teacher notes, file paths, test option labels, optional game interface and packaging.
* Added the complete English map-scale lesson beside the unchanged Russian demonstration. The working engine derives from 0.13.1; schema 7 and default Russian compatibility are retained.
* English teaching content must be authored in that language, and curriculum alignment remains an explicit source decision. The English release review includes language consistency.
* Added regression checks for both profiles and the four local game interfaces.

## v0.1.1 · Full-length demonstration and bilingual project documentation

* Expanded the original map-scale example into a 14-slide lesson with a 44-minute plan, worked examples, practice, assessment and teacher narration.
* English is now the primary repository guide; full Russian documentation and the original English entry point are preserved. Added an English guide to the Russian-language lesson and its sources. Teaching-output localization remains a future contribution.
* Updated CI dependencies to the supported Node 24 actions and added a regression check for the complete example. No change to skill 0.13.1 or teaching schema 7.

## v0.1.0 · First packaged public release

This tag numbers the **public distribution**, not the teaching schema. The skill remains **0.13.1** and new lesson models use **schema 7**.

* New original, reproducible grade-6 lesson on map scale. The example includes the model, slide sources and files to inspect without running Codex.
* Restored the working grade-reference validator and added a local rebuild for the optional curriculum catalog; no source PDFs are redistributed.
* English and Russian setup instructions, a pinned converter version, guidance for contributions and automated checks.
* MIT license for the original work. Bundled fonts retain their separate OFL licenses.

### Before the first public tag

These are development milestones reconstructed from dated local notes and snapshots, **not additional Git commits**. Several documented trials were explicitly marked as not classroom trials. The numbered local trials reach Trial 13, separately from internal skill-version labels; these are not verified adoption metrics. The maintainer separately reports use by more than ten teachers known to him. See the [development record](USER_FEEDBACK.md#development-record) for details.

| Date (2026) | What changed locally |
| --- | --- |
| 5 November | Successive trial packs led to a common lesson model, separate slide-building stage and opt-in source material. |
| 6 November | Review gates, reading support, reserve exercises and game templates were iterated. Separate backups were kept during this work. |
| 7–17 November | Teacher instructions, student-facing game content and the two teacher PDFs were revised. Skill version 0.13.1 appears in the 17 November record. |
| 21 November–10 December | Additional lesson builds exercised the revised workflow. |

The two original public commits remain in this repository. Private lesson archives, local logs, source books and earlier working directories have not been imported.
