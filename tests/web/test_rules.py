"""The project's own rules, checked by reading the files."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent.parent
CODE = ROOT / "pegwell"
CSS = sorted((CODE / "static/css").glob("*.css"))
VIEWS = sorted((CODE / "views").rglob("*.html"))
PYTHON = [p for p in [*CODE.rglob("*.py"), ROOT / "run.py", ROOT / "config.py", ROOT / "wsgi.py"]]
SCRIPTS = sorted((CODE / "static/js").glob("*.js"))


def tokens(theme=""):
    """The colors by name. With theme="dark", the dark ones take the place of those they change."""
    text = (CODE / "static/css/tokens.css").read_text()
    found = dict(re.findall(r"--([\w-]+): (#[0-9A-F]{6});", text.split("data-text")[0]))
    if theme == "dark":
        part = text.split(':root[data-theme="dark"] {')[1].split("}")[0]
        found |= dict(re.findall(r"--([\w-]+): (#[0-9A-F]{6});", part))
    return found


def luminance(color):
    parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a, b, theme=""):
    colors = tokens(theme)
    light, dark = sorted((luminance(colors[a]), luminance(colors[b])), reverse=True)
    return (light + 0.05) / (dark + 0.05)


# Text sits on glass, so tests/browser/test_contrast.py also measures it from pictures of the pages.
# These pairs cover solid surfaces, and the solid panes used for higher contrast.
@pytest.mark.parametrize("text, background", [
    ("ink", "paper"), ("ink", "yellow"), ("ink", "mist"), ("paper", "red"), ("red", "paper"),
    ("paper", "night"), ("alert", "night"), ("yellow", "night"), ("paper", "scene-top"),
    ("paper", "scene-end"), ("alert", "scene-top"), ("alert", "scene-end"), ("board", "paper"),
])
def test_text_contrast(text, background):
    assert contrast(text, background) >= 4.5


@pytest.mark.parametrize("shape, background", [
    ("outline", "night"), ("outline", "scene-top"), ("outline", "scene-end"), ("line", "paper"),
    ("ink", "paper"), ("ink", "yellow"), ("red", "paper"), ("yellow", "night"), ("yellow", "scene-top"),
    ("steel", "night"), ("alert", "night"), ("paper", "scene-top"), ("ink", "mist"),
    ("yellow", "accent-from"), ("yellow", "accent-to"),
])
def test_shape_contrast(shape, background):
    assert contrast(shape, background) >= 3


@pytest.mark.parametrize("color, background, least", [
    ("paper", "night", 7), ("paper", "surface", 7), ("paper", "surface-hover", 7), ("yellow", "night", 7),
    ("alert", "night", 7), ("alert", "surface", 7), ("paper", "scene-top", 7), ("paper", "scene-end", 7),
    ("line", "night", 3), ("line", "surface", 3), ("outline", "night", 3), ("steel", "night", 3),
])
def test_dark_mode_contrast(color, background, least):
    """Dark mode is also the high contrast look, so its text must reach 7 to 1."""
    assert contrast(color, background, "dark") >= least


def test_colors_live_only_in_tokens():
    allowed = set(tokens().values()) | set(tokens("dark").values())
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
    for banned in ("uppercase", "@import", "infinite", "!important;\n  #"):
        assert banned not in text


# While dark mode spreads, these names are set to none.
TURNED_OFF = {":root[data-turning] :is(.dock, .wordmark, h1.title, .pane-a, .pane-b)"}


def test_glass_rules():
    """The blur dies if a parent of a pane has a filter or will-change, and names belong on panes."""
    text = "".join(re.sub(r"/\*.*?\*/", "", f.read_text(), flags=re.S) for f in CSS)
    assert "will-change" not in text
    assert not re.search(r"(?<!backdrop-)(?<!\w)filter:", text)
    named = set(re.findall(r"([^{}]+)\{ view-transition-name", text))
    assert {n.strip() for n in named} == {".dock", ".wordmark", "h1.title", ".pane-a", ".pane-b"} | TURNED_OFF
    scripts = "".join(f.read_text() for f in SCRIPTS)
    assert "infinite" not in scripts and "Infinity" not in scripts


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


def test_corners_come_from_tokens():
    """Cards have one corner size, and nothing inside a card is rounder than the card."""
    for file in CSS:
        assert not re.search(r"border-radius: [\d.]+(px|rem)", file.read_text()), file
    text = (CODE / "static/css/tokens.css").read_text()
    size = {name: int(value) for name, value in re.findall(r"--round-([\w-]+): (\d+)px", text)}
    assert size["pane"] == 14 and size["control"] == 10
    assert size["tag"] <= size["inner"] <= size["control"] <= size["pane"]
