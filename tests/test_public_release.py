"""Regression tests for the public entry points. Run from the repository root."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from curriculum_context import validate_lesson_reference, subject_name
from build_game import build_game, validate_game
from check_logic import check
from read_literature import page_selection
from release_pack import REQUIRED_CHECKS, digest, verify_review
from teacher_format import document_formats, sync_teacher_notes
from validate_lesson import validate

DEMO = ROOT / "examples" / "map-scale"


def model():
    return json.loads((DEMO / "lesson.json").read_text(encoding="utf-8"))


class PublicReleaseTests(unittest.TestCase):
    def test_demo_validator_through_command_line(self):
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/validate_lesson.py"),
             "--lesson", str(DEMO / "lesson.json"), "--base", str(DEMO)],
            check=True, stdout=subprocess.PIPE,
        )

    def test_unknown_method_rejected(self):
        lesson = model()
        lesson["tasks"][0]["method_ids"] = ["no-such-method"]
        with self.assertRaises(AssertionError):
            validate(lesson, DEMO)

    def test_document_profiles(self):
        self.assertEqual(document_formats({"version": 7}), ["pdf"])
        self.assertEqual(document_formats({"version": 6}), ["docx", "pdf"])
        with self.assertRaises(AssertionError):
            document_formats({"version": 7, "document_formats": ["docx"]})

    def test_slide_notes_draw_from_model(self):
        lesson = model()
        with tempfile.TemporaryDirectory() as td:
            paths = [Path(p) for p in sync_teacher_notes(lesson, Path(td))]
            self.assertEqual(len(paths), len(lesson["slides"]))
            for slide, note in zip(lesson["slides"], paths):
                text = note.read_text()
                self.assertIn(slide["title"], text)
                for record in slide["student_notes"]:
                    self.assertIn(record, text)

    def test_complete_map_scale_example(self):
        lesson = model()
        # This is a deliberately full-length demonstrator, not a generic
        # minimum imposed on all lessons from users of the toolkit.
        count = len(lesson["slides"])
        self.assertGreaterEqual(count, 12)
        self.assertLessEqual(count, 16)
        self.assertGreaterEqual(lesson["duration_minutes"], 40)
        self.assertLessEqual(lesson["duration_minutes"], 45)
        self.assertEqual(len(list((DEMO / "slides" / "svg_output").glob("*.svg"))), count)
        self.assertEqual(sum(p["minutes"] for p in lesson["phases"]), lesson["duration_minutes"])
        self.assertGreaterEqual(len(lesson["tasks"]), 4)
        self.assertGreaterEqual(len(lesson["homework"]["tasks"]), 1)
        for letter, questions in lesson["tests"].items():
            self.assertEqual(sum(q["points"] for q in questions), lesson["test_max_points"])
            self.assertTrue((DEMO / "Материалы" / f"Тест_вариант_{letter}.pdf").read_bytes().startswith(b"%PDF-"))

    def test_editable_deck_and_notes_exist_for_all_slides(self):
        slides = model()["slides"]
        ns = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
              "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
        with ZipFile(DEMO / "Презентация.pptx") as archive:
            ids = ET.fromstring(archive.read("ppt/presentation.xml")).findall(".//p:sldId", ns)
            self.assertEqual(len(ids), len(slides))
            for n in range(1, len(ids) + 1):
                page = ET.fromstring(archive.read(f"ppt/slides/slide{n}.xml"))
                notes = ET.fromstring(archive.read(f"ppt/notesSlides/notesSlide{n}.xml"))
                self.assertTrue(page.findall(".//p:sp//a:t", ns), "editable text missing")
                self.assertTrue(any("Что рассказать" in (x.text or "") for x in notes.findall(".//a:t", ns)))

    def test_document_builder_outputs_real_pdfs(self):
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(
                [sys.executable, str(ROOT / "scripts/build_documents.py"), "--lesson",
                 str(DEMO / "lesson.json"), "--outdir", td], check=True, stdout=subprocess.PIPE)
            for name in ("Рабочая_тетрадь", "Ответы_и_критерии", "Конспект_преподавателя",
                         "Развёрнутое_объяснение", "Домашнее_задание", "Резервные_задания"):
                result = Path(td) / (name + ".pdf")
                self.assertTrue(result.read_bytes().startswith(b"%PDF-"), str(result))
            self.assertFalse(list(Path(td).glob("*.docx")))

    def test_wrong_game_key_rejected_and_private_notes_not_published(self):
        bank = {"kind": "quiz", "title": "План", "topic": "Масштаб",
                "description": "Сопоставьте единицы", "questions": [
                    {"id": "p1", "question": "Сколько сантиметров в метре?",
                     "answers": ["10", "100"], "correct": 1, "explanation": "1 м = 100 см.",
                     "teacher_notes": "PRIVATE EXAMPLE COMMENT"}]}
        with tempfile.TemporaryDirectory() as td:
            html = Path(td) / "game.html"
            build_game(bank, html)
            self.assertIn("Сколько сантиметров", html.read_text())
            self.assertNotIn("PRIVATE EXAMPLE COMMENT", html.read_text())
        invalid = copy.deepcopy(bank)
        invalid["questions"][0]["correct"] = 4
        with self.assertRaises(AssertionError):
            validate_game(invalid)

    def test_curriculum_scope(self):
        validate_lesson_reference(model())  # map scale is not in the informatics catalog
        with self.assertRaises(AssertionError):
            validate_lesson_reference({"subject":"Информатика", "grade":9, "skill_version":"0.13.1"})
        with self.assertRaises(ValueError):
            subject_name("Математика")

    def test_logic_answer_recomputed(self):
        item = {"id":"q", "artifact":"test", "kind":"value", "expression":"A",
                "inputs":{"A":1}, "expected":1}
        self.assertTrue(check(item)["pass"])
        self.assertFalse(check(dict(item, expected=0))["pass"])

    def test_source_page_indices(self):
        self.assertEqual(page_selection("2–4, 3", 5), [2, 3, 4])
        for bad in ["0", "7", "4-2"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                page_selection(bad, 5)

    def test_review_gate_changed_material_requires_new_review(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src, pdf = root / "lesson.json", root / "exercise.pdf"
            src.write_text('{"version":7}')
            pdf.write_bytes(b"fixture")
            files = {"exercise.pdf": pdf}
            checks = {k: {"status": "pass", "evidence": "test fixture only"}
                      for k in (*REQUIRED_CHECKS, "teacher_narrative")}
            review = {"model_sha256": digest(src), "file_sha256": {"exercise.pdf": digest(pdf)}, "checks": checks}
            verify_review(src, review, files)
            changed = copy.deepcopy(review)
            changed["checks"]["assessment"]["status"] = "fail"
            with self.assertRaises(ValueError):
                verify_review(src, changed, files)
            pdf.write_bytes(b"edited")
            with self.assertRaises(ValueError):
                verify_review(src, review, files)

if __name__ == "__main__":
    unittest.main()
