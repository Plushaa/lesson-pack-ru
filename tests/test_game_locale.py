"""Offline regression checks for the four classroom games and their language profiles."""
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_game import build_game, validate_game


def sample_game(kind):
    common = dict(kind=kind, locale="en", title="Scale practice", topic="Map scale",
                  grade=6, subject="Mathematics", description="Use a scale of 1:100.")
    if kind == "quiz":
        return dict(common, questions=[dict(id="q1", question="How many cm are in 1 m?",
                    answers=["10", "100"], correct=1, explanation="1 m equals 100 cm.")])
    if kind == "pairs":
        return dict(common, pairs=[dict(id="p1", left="1 cm on paper", right="1 m in the room",
                                      explanation="At 1:100, 1 cm represents 100 cm.")])
    if kind == "sort":
        return dict(common, groups=[dict(id="map", title="On paper"), dict(id="real", title="Actual")],
                    items=[dict(id="i1", group_id="map", title="Plan length", explanation="The ruler measures the plan.",
                                blocks=[dict(kind="text", text="A ruler on the plan reads 2 cm.")]),
                           dict(id="i2", group_id="real", title="Room length", explanation="This is the actual distance.",
                                blocks=[dict(kind="text", text="The room is 2 m wide.")])])
    return dict(common, categories=[dict(id="units", title="Units"), dict(id="map", title="Scale")],
                questions=[dict(id="u", category_id="units", points=1, question="How many cm make 1 m?", answer="100 cm."),
                           dict(id="m", category_id="map", points=1, question="At 1:100, what does 1 cm represent?", answer="1 m.")])


class GameLocaleTests(unittest.TestCase):
    def html(self, bank):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "game.html"
            result = build_game(bank, out)
            self.assertFalse(result["external_resources"])
            return out.read_bytes()

    def test_exact_legacy_russian_quiz(self):
        # Same bank generated with v0.1.1 at ded9243; fingerprint includes HTML, CSS and JS.
        bank = dict(kind="quiz", title="План", topic="Масштаб", description="Проверьте себя", grade=6,
                    questions=[dict(id="q1", question="Сколько сантиметров в метре?", answers=["10", "100"],
                                    correct=1, explanation="1 м = 100 см.")])
        self.assertEqual(hashlib.sha256(self.html(bank)).hexdigest(),
                         "5620742b9286c984b591f0b6f59440726eafb1e6729abcde6b26febeff909485")

    def test_all_four_templates_in_both_languages(self):
        for kind in ("quiz", "pairs", "sort", "board"):
            bank = sample_game(kind)
            with self.subTest(kind=kind, language="en"):
                page = self.html(bank).decode()
                self.assertIn('<html lang="en">', page)
                self.assertIn('connect-src \'none\'', page)
                self.assertNotRegex(page, r'(?:__ui_[a-z0-9_]+__|[А-Яа-яЁё])')
                self.assertIn("fromCharCode(65+i)", page)
            with self.subTest(kind=kind, language="ru"):
                page = self.html(dict(bank, locale="ru")).decode()
                self.assertIn('<html lang="ru">', page)
                self.assertIn("На весь экран", page)
                self.assertIn("fromCharCode(1040+i)", page)
                self.assertNotRegex(page, r'__ui_[a-z0-9_]+__')

    def test_authored_strings_and_private_notes(self):
        bank = sample_game("quiz")
        bank.update(title="Plan __GAME_CSS__ & map", intro_note="__ui_start__", left_label="Авторская подпись")
        bank["questions"][0]["teacher_notes"] = "Unpublished note"
        page = self.html(bank).decode()
        data = json.loads(re.search(r'<script type="application/json" id="game-data">(.*?)</script>', page, re.S)[1])
        self.assertEqual(data["title"], bank["title"])
        self.assertEqual(data["intro_note"], bank["intro_note"])
        self.assertEqual(data["left_label"], bank["left_label"])
        self.assertNotIn("Unpublished note", page)
        self.assertIn('<title>Plan __GAME_CSS__ &amp; map</title>', page)

    def test_only_supported_profiles_and_matching_source(self):
        for local in ("fr", "EN", "", None, 1):
            with self.subTest(locale=local), self.assertRaises(ValueError):
                validate_game(dict(sample_game("quiz"), locale=local))
        with tempfile.TemporaryDirectory() as td:
            lesson = Path(td) / "lesson.json"
            base = dict(topic="Map scale", grade=6, slides=[dict(id="s1")], learning_methods=[dict(id="method")])
            for lesson_locale, game_locale, expected in (
                (None,None,True), (None,"en",False), ("en",None,False), ("ru","ru",True), ("en","en",True)
            ):
                model = dict(base, locale=lesson_locale) if lesson_locale is not None else base
                lesson.write_text(json.dumps(model))
                bank=sample_game("quiz")
                if game_locale is None:
                    bank.pop("locale")
                else:
                    bank["locale"]=game_locale
                bank["questions"][0]["teaching_reference"]=dict(method_ids=["method"],slide_ids=["s1"])
                bank["source"]=dict(lesson_path=str(lesson),sha256=hashlib.sha256(lesson.read_bytes()).hexdigest())
                with self.subTest(lesson=lesson_locale,game=game_locale):
                    if expected:
                        self.assertTrue(validate_game(bank)["source_reference_checked"])
                    else:
                        with self.assertRaisesRegex(ValueError, "locale"):
                            validate_game(bank)


if __name__ == "__main__":
    unittest.main()
