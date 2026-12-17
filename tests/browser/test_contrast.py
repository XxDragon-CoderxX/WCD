"""Measures text contrast from pictures of every page, because glass lets color through.

Each screenful is photographed twice: as it is, and with the text made invisible. The pixels that
differ are the letters. The second picture shows what is really behind them.
"""
import base64

import pytest

from tests.browser.test_quality import PAGES

HIDE = """*, *::before, *::after { color: transparent !important; -webkit-text-fill-color: transparent !important;
    text-decoration-color: transparent !important; caret-color: transparent !important; }"""

# Tags hang at an angle of 3 degrees. Turned straight, the box around their words holds only the tag.
STRAIGHTEN = ".peg__tag { rotate: 3deg; }"

# Every line of visible text that nothing else covers: where it is, its color and its words.
FIND_TEXT = """() => {
  const uncover = document.createElement('style');
  uncover.textContent = '* { pointer-events: auto !important; } .ruler__range { visibility: hidden !important; }';
  document.head.append(uncover);
  const found = [];
  const add = (element, boxes, words) => {
    const color = getComputedStyle(element).color;
    for (const b of boxes) {
      if (b.width < 3 || b.height < 6 || b.left < 0 || b.top < 0 || b.right > innerWidth || b.bottom > innerHeight) continue;
      // Points along the top, middle and bottom, so text partly under the dock is left for the next screenful.
      const points = [];
      for (const x of [...Array(Math.ceil((b.width - 2) / 12)).keys()].map((n) => b.left + 2 + 12 * n).concat(b.right - 2)) points.push([x, b.top + 2], [x, b.top + b.height / 2], [x, b.bottom - 2]);
      const isClear = points.every(([x, y]) => { const hit = document.elementFromPoint(x, y);
        return hit && (hit.contains(element) || element.contains(hit)); });
      if (isClear) found.push({ x: b.left, y: b.top, w: b.width, h: b.height, color, words: words.trim().slice(0, 40) });
    }
  };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (!node.textContent.trim() || node.parentElement.closest('.visually-hidden, script, noscript, option, svg, .toast')) continue;
    if (!node.parentElement.checkVisibility({ visibilityProperty: true })) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    add(node.parentElement, range.getClientRects(), node.textContent);
  }
  for (const field of document.querySelectorAll('input:not([type=hidden], [type=range], [type=checkbox], [type=radio]), select')) {
    if (field.checkVisibility()) add(field, [field.getBoundingClientRect()], field.value);
  }
  uncover.remove();
  return found;
}"""

MEASURE = """async ([shown, hidden, texts]) => {
  const read = async (data) => {
    const image = new Image();
    image.src = `data:image/png;base64,${data}`;
    await image.decode();
    const canvas = new OffscreenCanvas(image.width, image.height).getContext('2d', { willReadFrequently: true });
    canvas.drawImage(image, 0, 0);
    return canvas;
  };
  const [withText, without] = [await read(shown), await read(hidden)];
  const light = (r, g, b) => { const f = (v) => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  return texts.map((t) => {
    const box = [Math.floor(t.x), Math.floor(t.y), Math.ceil(t.w), Math.ceil(t.h)];
    const [a, b] = [withText.getImageData(...box).data, without.getImageData(...box).data];
    const ink = light(...t.color.match(/[\\d.]+/g).slice(0, 3).map(Number));
    let worst = 99;
    for (let i = 0; i < a.length; i += 4) {
      if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) < 90) continue;
      const behind = light(b[i], b[i + 1], b[i + 2]);
      worst = Math.min(worst, (Math.max(ink, behind) + 0.05) / (Math.min(ink, behind) + 0.05));
    }
    return { words: t.words, contrast: Math.round(worst * 100) / 100 };
  });
}"""


def photograph(page):
    return base64.b64encode(page.screenshot(animations="disabled")).decode()


def weakest_text(page, reader):
    """The text with the least contrast on the whole page, one screenful at a time."""
    page.add_style_tag(content=STRAIGHTEN)
    measured, height = [], page.viewport_size["height"]
    for top in range(0, page.evaluate("document.documentElement.scrollHeight"), height - 160):
        page.evaluate("y => scrollTo(0, y)", top)
        texts = page.evaluate(FIND_TEXT)
        shown = photograph(page)
        style = page.add_style_tag(content=HIDE)
        hidden = photograph(page)
        style.evaluate("e => e.remove()")
        measured += reader.evaluate(MEASURE, [shown, hidden, texts])
    assert len(measured) > 5
    return sorted(measured, key=lambda text: text["contrast"])[:4]


@pytest.mark.parametrize("look", ["none", "dark"])
@pytest.mark.parametrize("size", ["phone", "laptop"])
@pytest.mark.parametrize("user", list(PAGES))
def test_text_on_glass_is_easy_to_read(open_page, site, size, user, look):
    page = open_page(size, user, reduced_motion="reduce", bypass_csp=True)
    page.context.add_cookies([{"name": "look", "value": look, "url": site}])
    reader = page.context.new_page()
    problems = {}
    for path in PAGES[user]:
        page.goto(path)
        page.wait_for_timeout(200)
        # The tour dims everything but one control, on purpose. The card and that control are what is measured.
        page.evaluate("document.querySelector('.tour__light')?.remove()")
        weak = [text for text in weakest_text(page, reader) if text["contrast"] < 4.5]
        if weak:
            problems[path] = weak
    assert problems == {}
