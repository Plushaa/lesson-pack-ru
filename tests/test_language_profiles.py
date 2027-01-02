"""Regression coverage for RU legacy behavior and the native English profile."""
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from lesson_locale import locale, stem, variant_name
from curriculum_context import validate_lesson_reference
from release_pack import delivery_files, required_review_checks, verify_review, digest
from teacher_format import sync_teacher_notes
from validate_lesson import validate

RU = ROOT / "examples" / "map-scale"
EN = ROOT / "examples" / "map-scale-en"
KIND_KEYS = ("teacher", "expanded", "workbook", "answers", "homework", "reserve")
CYRILLIC = r"[А-Яа-яЁё]"
NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

def read(path):
    return json.loads((path / "lesson.json").read_text(encoding="utf-8"))

def docx_text(path):
    with ZipFile(path) as archive:
        text_parts = []
        for name in archive.namelist():
            if name == "word/document.xml" or re.fullmatch(r"word/(header|footer)\d+\.xml", name):
                xml = ET.fromstring(archive.read(name))
                text_parts.extend(x.text or "" for x in xml.findall(".//w:t", NS))
        return "\n".join(text_parts)

class LanguageProfileTests(unittest.TestCase):
    def test_strict_language_and_legacy_paths(self):
        self.assertEqual(locale({}), "ru")
        self.assertEqual(stem({}, "materials"), "Материалы")
        self.assertEqual(stem({"locale": "ru"}, "test", "А"), "Тест_вариант_А")
        self.assertEqual(stem({"locale": "en"}, "test", "A"), "Test_variant_A")
        self.assertEqual(stem({"locale": "en"}, "presentation"), "Presentation")
        for value in (None, "RU", "EN", "fr", "", [], 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate({"locale": value}, ROOT)
        for value in ("../A", "A/B", "A\\B", "А", "a"):
            with self.subTest(variant=value), self.assertRaises(ValueError):
                variant_name({"locale": "en"}, value)

    def test_profiles_share_grade_duration_and_curriculum_boundary(self):
        ru, en = read(RU), read(EN)
        validate(ru, RU); validate(en, EN)
        self.assertEqual(locale(ru), "ru")
        self.assertEqual(locale(en), "en")
        for key in ("grade", "duration_minutes", "test_minutes", "test_max_points",
                    "student_pages", "task_pages", "lesson_flow"):
            self.assertEqual(ru[key], en[key])
        for key in ("slides", "tasks", "outcomes", "learning_methods"):
            self.assertEqual([x["id"] for x in ru[key]], [x["id"] for x in en[key]])
        self.assertEqual([(x["id"],x["minutes"]) for x in ru["phases"]],
                         [(x["id"],x["minutes"]) for x in en["phases"]])
        self.assertNotRegex(json.dumps(en, ensure_ascii=False), CYRILLIC)
        model = {"subject": "computer science", "grade": 9, "skill_version": "0.13.1"}
        with self.assertRaises(AssertionError):
            validate_lesson_reference(model)
        validate_lesson_reference(dict(model, locale="en"))

    def test_english_native_notes_and_slide_language(self):
        model = read(EN)
        with tempfile.TemporaryDirectory() as td:
            paths = [Path(p) for p in sync_teacher_notes(model, Path(td))]
            self.assertEqual(len(paths), 14)
            for slide, note in zip(model["slides"], paths):
                text = note.read_text()
                self.assertIn(slide["title"], text)
                self.assertIn("What to explain", text)
                self.assertIn("What students should write", text)
                self.assertNotRegex(text, CYRILLIC)
        with ZipFile(EN / "Presentation.pptx") as archive:
            for n in range(1, 15):
                for part in (f"ppt/slides/slide{n}.xml",f"ppt/notesSlides/notesSlide{n}.xml"):
                    root = ET.fromstring(archive.read(part))
                    texts = [x.text or "" for x in root.findall(".//a:t", NS)]
                    self.assertTrue(texts)
                    self.assertNotRegex(" ".join(texts), CYRILLIC)
                    language = {x.attrib["lang"] for x in root.iter() if "lang" in x.attrib}
                    self.assertTrue(language)
                    self.assertTrue(all(x.startswith("en") for x in language), language)
                slide = ET.fromstring(archive.read(f"ppt/slides/slide{n}.xml"))
                self.assertTrue(slide.findall(".//p:sp//a:t", NS))

    def test_english_docx_and_pdf_native_labels_and_assessment_variants(self):
        model = read(EN)
        model["document_formats"] = ["pdf", "docx"]
        q = model["tests"]["A"]
        # Exercise every answer style without changing the shipped all-open test.
        q[0] = dict(q[0], kind="mc", options=["9 m", "5 m"], correct=0, why="2 times 4.5 m")
        q[1] = dict(q[1], kind="tf", correct=True, why="The drawing is 6 cm long.")
        model["tests"]["B"] = copy.deepcopy(q)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); path=root/"lesson.json"; path.write_text(json.dumps(model))
            subprocess.run([sys.executable,str(ROOT/"scripts/build_documents.py"),"--lesson",str(path)],check=True,stdout=subprocess.PIPE)
            mats = root/"Materials"
            expected_stems = {stem(model,k) for k in KIND_KEYS}|{"Test_variant_A","Test_variant_B"}
            self.assertEqual({p.stem for p in mats.glob("*.pdf")},expected_stems)
            self.assertEqual({p.stem for p in mats.glob("*.docx")},expected_stems)
            for k in expected_stems:
                self.assertTrue((mats/(k+".pdf")).read_bytes().startswith(b"%PDF-"))
                self.assertNotRegex(docx_text(mats/(k+".docx")),CYRILLIC)
            test = docx_text(mats/"Test_variant_A.docx")
            self.assertIn("A) 9 m",test); self.assertIn("B) 5 m",test)
            self.assertRegex(test,r"[Tt]rue\s*/\s*[Ff]alse")
            self.assertIn("2 points",test)
            key = docx_text(mats/"Answers_and_criteria.docx")
            self.assertIn("9 m",key)
            guide=(root/"How_to_use_the_pack.txt").read_text()
            self.assertNotRegex(guide,CYRILLIC)
            for filename in ("Presentation.pptx","Workbook.pdf","Test_variant_A.pdf","Test_variant_B.pdf"):
                self.assertIn(filename,guide)
            self.assertFalse((root/"Материалы").exists())

    def test_release_paths_and_english_language_review_gate(self):
        for base in (RU,EN):
            model=read(base); paths=delivery_files(model,base)
            self.assertIn(stem(model,"presentation")+".pptx",paths)
            self.assertIn(stem(model,"guide")+".txt",paths)
            for k in KIND_KEYS:
                self.assertIn(stem(model,"materials")+"/"+stem(model,k)+".pdf",paths)
            self.assertEqual(len(paths),16)
            checks={k:{"status":"pass","evidence":"Synthetic gate regression fixture"} for k in required_review_checks(model)}
            model_path=base/"lesson.json"
            review={"model_sha256":digest(model_path),
                    "file_sha256":{n:digest(p) for n,p in paths.items()},"checks":checks}
            verify_review(model_path,review,paths)
            if locale(model)=="en":
                checks.pop("language_consistency")
                with self.assertRaisesRegex(ValueError,"language_consistency"):
                    verify_review(model_path,review,paths)
            else:
                self.assertNotIn("language_consistency",checks)

if __name__=="__main__":
    unittest.main()
