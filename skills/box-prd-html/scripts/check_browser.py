#!/usr/bin/env python3
"""Exercise a packaged HTML PRD in an isolated browser with external requests blocked."""
import argparse
import json
import sys
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sys.exit("Install Playwright for Python and its browser first, or use prd.py check for dependency-free checks.")


def expect(ok, message):
    if not ok:
        raise ValueError(message)


def open_document(browser, path, viewport, javascript=True):
    context = browser.new_context(viewport=viewport, java_script_enabled=javascript, color_scheme="dark")
    context.route("http**://**/*", lambda route: route.abort())
    errors = []
    url = path.as_uri()
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda req: errors.append("Unexpected resource: " + req.url) if
            req.url.startswith(("https:", "http:")) or (req.url.startswith("file:") and req.url.split("#")[0] != url) else None)
    try:
        page.goto(url)
        return context, page, errors
    except BaseException:
        context.close()
        raise


def check_screen(page, width, feature, fragment, screen, feedback):
    phone_screen = page.locator(f'.phone .screen[data-screen="{screen}"]')
    if not phone_screen.is_visible():
        switch = page.locator('.mast [data-pane="prototype"]:visible').first
        if switch.is_visible():
            switch.click()
    phone_screen.wait_for(state="visible", timeout=3000)
    doc = page.locator(f'.doc-panel #rules-{feature}')
    expect(doc.evaluate("el => !el.hidden"), f"{fragment}: wrong feature specification")
    layout = phone_screen.evaluate("""screen => {
      const phone = screen.closest('.phone'), panel = phone.closest('.stage').querySelector('.conditions');
      const visible = el => !!el && el.getClientRects().length > 0;
      const inputs = [...(panel?.querySelectorAll('[data-for]') || [])];
      const applies = el => el.dataset.for.trim().split(/\\s+/).includes(screen.dataset.screen);
      const bounds = panel?.getBoundingClientRect(), frame = phone.getBoundingClientRect();
      return {width: document.documentElement.scrollWidth,
        conditionsVisible: inputs.filter(applies).every(visible),
        overlap: visible(panel) && frame.left < bounds.right && bounds.left < frame.right &&
          frame.top < bounds.bottom && bounds.top < frame.bottom};
    }""")
    label = f"{width}px {fragment}"
    expect(layout["width"] <= width + 1, f"{label}: page overflows horizontally")
    expect(layout["conditionsVisible"], f"{label}: relevant conditions are hidden")
    expect(not layout["overlap"], f"{label}: conditions cover the phone")
    for expected in feedback:
        expect(expected in phone_screen.inner_text(), f"{label}: missing product feedback {expected!r}")


def run(browser, path):
    results = {}
    for width, height in ((1440, 900), (390, 844), (320, 480)):
        context, page, errors = open_document(browser, path, {"width": width, "height": height})
        try:
            layout = page.evaluate("""() => {
              const phone = document.querySelector('.phone'), doc = document.querySelector('.doc-panel');
              const panel = document.querySelector('.conditions');
              const palette = element => getComputedStyle(element).backgroundColor.match(/[\\d.]+/g).slice(0,3).map(Number);
              function intersects(a,b) {
                if(!a || !b || !a.getClientRects().length || !b.getClientRects().length) return false;
                a=a.getBoundingClientRect(); b=b.getBoundingClientRect();
                return a.left<b.right && b.left<a.right && a.top<b.bottom && b.top<a.bottom;
              }
              return {width:document.documentElement.scrollWidth, reader:palette(doc),
                phone:phone ? palette(phone):null, scheme:phone ? getComputedStyle(phone).colorScheme:null,
                overlap:intersects(phone,panel), index:JSON.parse(document.getElementById('prd-index').textContent)};
            }""")
            expect(layout["width"] <= width + 1, f"{width}px: page overflows horizontally")
            expect(max(layout["reader"]) < 110, f"{width}px: document background is not dark")
            if layout["phone"]:
                expect(min(layout["phone"]) >= 235 and "light" in layout["scheme"], f"{width}px: phone should use a light scheme")
                expect(not layout["overlap"], f"{width}px: conditions cover the phone")
                for feature in layout["index"]["features"]:
                    destinations = [(feature["href"], feature["start"], [])] + [
                        (state["href"], state["screen"], state.get("feedback", [])) for state in feature["states"]]
                    for fragment, screen, feedback in destinations:
                        page.goto(path.as_uri() + fragment)
                        check_screen(page, width, feature["key"], fragment, screen, feedback)
            expect(not errors, "; ".join(errors))
            results[str(width) + "px"] = "passed"
        finally:
            context.close()
    context, page, errors = open_document(browser, path, {"width": 390, "height": 844}, javascript=False)
    try:
        docs = page.locator(".doc-page").all()
        expect(bool(docs), "No static documentation")
        for doc in docs:
            expect(doc.is_visible() and doc.inner_text().strip(), "A specification is hidden or empty without JavaScript")
        docs[-1].scroll_into_view_if_needed()
        expect(docs[-1].bounding_box()["y"] < 844, "Last specification cannot be reached without JavaScript")
        expect(not errors, "; ".join(errors))
        results["readablePagesWithoutJavaScript"] = len(docs)
    finally:
        context.close()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--browser", choices=["chromium", "webkit", "firefox"], default="chromium")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = getattr(pw, args.browser).launch()
        try:
            print(json.dumps(run(browser, args.input.resolve(strict=True))))
        finally:
            browser.close()


if __name__ == "__main__":
    main()
