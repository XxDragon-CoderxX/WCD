"""The project's own rules, checked by reading the files."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent.parent
CODE = ROOT / "pegwell"
CSS = sorted((CODE / "static/css").glob("*.css"))
VIEWS = sorted((CODE / "views").rglob("*.html"))
PYTHON = [p for p in [*CODE.rglob("*.py"), ROOT / "run.py", ROOT / "config.py"]]
SCRIPTS = sorted((CODE / "static/js").glob("*.js"))


def tokens():
    text = (CODE / "static/css/tokens.css").read_text()
    return dict(re.findall(r"--([\w-]+): (#[0-9A-F]{6});", text.split("data-text")[0]))


def luminance(color):
    parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a, b):
    light, dark = sorted((luminance(tokens()[a]), luminance(tokens()[b])), reverse=True)
    return (light + 0.05) / (dark + 0.05)


@pytest.mark.parametrize("text, background", [
    ("ink", "floor"), ("ink", "paper"), ("ink", "yellow"), ("ink", "mist"), ("slate", "floor"),
    ("slate", "paper"), ("paper", "board"), ("paper", "board-deep"), ("paper", "ink"),
    ("paper", "red"), ("red", "paper"), ("red", "floor"), ("blue", "floor"), ("blue", "paper"),
])
def test_text_contrast(text, background):
    assert contrast(text, background) >= 4.5


@pytest.mark.parametrize("shape, background", [
    ("outline", "board"), ("outline", "board-deep"), ("line", "paper"), ("line", "floor"),
    ("ink", "paper"), ("red", "floor"), ("yellow", "board"), ("yellow", "board-deep"),
    ("steel", "board"), ("board", "paper"), ("board", "floor"), ("board", "mist"), ("ink", "mist"),
])
def test_shape_contrast(shape, background):
    assert contrast(shape, background) >= 3


def test_colors_live_only_in_tokens():
    allowed = set(tokens().values())
    for file in [*CSS, *VIEWS, *SCRIPTS, *(CODE / "static/art").glob("*.svg")]:
        text = re.sub(r'href="[^"]*"', "", file.read_text())
        found = set(re.findall(r"#[0-9a-fA-F]{6}\b", text))
        if file.name != "tokens.css" and file.suffix == ".css":
            assert not found, file
        assert found <= allowed, (file, found - allowed)


def test_languages_stay_separate():
    for file in VIEWS:
        text = file.read_text()
        assert "<style" not in text and not re.search(r"\sstyle=", text), file
        assert not re.search(r"\son\w+=", text), file
        assert all(not body.strip() for body in re.findall(r"<script[^>]*>(.*?)</script>", text, re.S)), file
    for file in PYTHON:
        code = file.read_text()
        assert not re.search(r"[\"'](SELECT|INSERT|UPDATE|DELETE|PRAGMA|BEGIN|CREATE)\s", code), file


def test_one_class_for_each_rule():
    for file in CSS:
        text = re.sub(r"/\*.*?\*/", "", file.read_text(), flags=re.S)
        for selectors in re.findall(r"([^{}]+)\{", text):
            if selectors.strip().startswith("@"):
                continue
            for selector in selectors.split(","):
                outside = re.sub(r":(has|not)\(.*?\)+", "", selector)
                assert len(re.findall(r"\.[a-z]", outside)) <= 2, (file.name, selector.strip())


def test_styles_to_avoid():
    text = "".join(re.sub(r"/\*.*?\*/", "", f.read_text(), flags=re.S) for f in CSS)
    for banned in ("gradient", "backdrop-filter", "blur(", "uppercase", "@import", "infinite", "!important;\n  #"):
        assert banned not in text


def test_core_never_imports_flask():
    for file in [*(CODE / "core").glob("*.py"), CODE / "db.py"]:
        assert "flask" not in re.sub(r'""".*?"""', "", file.read_text(), flags=re.S).lower(), file


def test_files_say_what_they_are_for():
    for file in PYTHON:
        if file.read_text().strip():
            assert file.read_text().startswith('"""'), file
    for file in SCRIPTS:
        assert file.read_text().startswith("// "), file


def test_functions_stay_short():
    import ast
    for file in PYTHON:
        for node in ast.walk(ast.parse(file.read_text())):
            if isinstance(node, ast.FunctionDef):
                assert node.end_lineno - node.lineno <= 42, (file.name, node.name)


def test_one_drawing_for_each_item():
    import csv
    art = re.findall(r'<symbol id="([\w-]+)"', (CODE / "static/art/items.svg").read_text())
    used = [row["art"] for row in csv.DictReader((ROOT / "data/items.csv").open())]
    assert set(used) <= set(art) and len(art) == len(set(art))


def test_nothing_points_at_another_site():
    for file in [*CSS, *SCRIPTS]:
        assert "http" not in file.read_text(), file
    for file in VIEWS:
        assert "http" not in file.read_text().replace('"https://", ""', ""), file
