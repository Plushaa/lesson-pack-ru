"""Language profile and canonical, legacy-safe delivery names.

The profile selects the generated interface, not a translation engine. A lesson
author must write the pedagogical content and numerical notation in that language.
"""
import re

NAMES = {
    "presentation": ("Презентация", "Presentation"),
    "guide": ("Как_пользоваться_комплектом", "How_to_use_the_pack"),
    "materials": ("Материалы", "Materials"),
    "fonts": ("Шрифты", "Fonts"),
    "teacher": ("Конспект_преподавателя", "Teacher_outline"),
    "expanded": ("Развёрнутое_объяснение", "Expanded_teacher_script"),
    "workbook": ("Рабочая_тетрадь", "Workbook"),
    "answers": ("Ответы_и_критерии", "Answers_and_criteria"),
    "homework": ("Домашнее_задание", "Homework"),
    "reserve": ("Резервные_задания", "Reserve_tasks"),
    "test": ("Тест_вариант_", "Test_variant_"),
}

def locale(model):
    """Return the exact supported profile. Omitted locale is historical Russian."""
    value = model.get("locale", "ru")
    if type(value) is not str or value not in ("ru", "en"):
        raise ValueError("Unsupported locale: use 'ru' or 'en' (default 'ru').")
    return value

def choose(model, ru, en):
    return en if locale(model) == "en" else ru

def variant_name(model, value):
    """Validate a filename component, preserving historical safe Russian labels."""
    if type(value) is not str or not value.strip() or value != value.strip():
        raise ValueError("Test variant must be a nonempty name.")
    if value in (".", "..") or "/" in value or "\\" in value or any(ord(c) < 32 for c in value):
        raise ValueError("Test variant must not contain path separators or control characters.")
    if locale(model) == "en" and re.fullmatch(r"[A-Z]+[0-9]*", value) is None:
        raise ValueError("English test variants use Latin uppercase labels, e.g. A or B.")
    return value

def stem(model, key, variant=None):
    """Return the profile's basename (not an extension or absolute path)."""
    name = choose(model, *NAMES[key])
    if key == "test":
        return name + variant_name(model, variant)
    if variant is not None:
        raise ValueError("Only test filenames take a variant.")
    return name

def document_language(model):
    return choose(model, "ru-RU", "en-US")
