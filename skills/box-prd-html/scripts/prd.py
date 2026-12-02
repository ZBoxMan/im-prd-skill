#!/usr/bin/env python3
"""Build and check a portable HTML product spec using only Python's standard library."""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile

ASSETS = Path(__file__).resolve().parent.parent / "assets"
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
KEY = r"[a-z][a-z0-9-]*"
STATE = re.compile(r"#state-(" + KEY + ")/(" + KEY + r")$")
SLOTS = {
    "css": re.compile(r"<style data-prd-shell>(.*?)</style>", re.S),
    "js": re.compile(r"<script data-prd-runtime>(.*?)</script>", re.S),
    "index": re.compile(r'<script type="application/json" id="prd-index" data-prd-index>(.*?)</script>\n?', re.S),
}
SOURCE_ENTRY = re.compile(r"<script data-source-entry>.*?</script>\n?", re.S)
RESOURCE_ATTRS = {
    "img": ("src",), "script": ("src",), "video": ("src", "poster"), "audio": ("src",),
    "source": ("src",), "track": ("src",), "iframe": ("src",), "embed": ("src",),
    "object": ("data",), "image": ("href", "xlink:href"), "use": ("href", "xlink:href"),
    "input": ("src",), "link": ("href",),
}


class Element:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.parts = []

    def get(self, key):
        return self.attrs.get(key) or ""

    def has_class(self, name):
        return name in self.get("class").split()

    def within(self, other):
        node = self.parent
        while node is not None:
            if node is other:
                return True
            node = node.parent
        return False

    def text(self):
        return " ".join(" ".join(p.text() if isinstance(p, Element) else p for p in self.parts).split())


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.nodes, self.stack = [], []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = Element(tag, attrs, self.stack[-1] if self.stack else None)
        self.nodes.append(node)
        if self.stack:
            self.stack[-1].parts.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.stack:
            self.stack[-1].parts.append(data)


def offline_issues(nodes):
    issues = []

    def check(value, kind):
        if value and not value.strip().lower().startswith(("data:", "#", "blob:")):
            issues.append(f"{kind} depends on a separate resource: {value[:100]}")

    for node in nodes:
        if node.tag == "link" and not set(node.get("rel").lower().split()).intersection(
            {"stylesheet", "preload", "modulepreload", "icon", "manifest", "prefetch", "preconnect", "dns-prefetch"}
        ):
            continue
        for key in RESOURCE_ATTRS.get(node.tag, ()):
            check(node.get(key), f"{node.tag}[{key}]")
        if node.get("srcset"):
            candidates = re.sub(r"data:\S+", "data:embedded", node.get("srcset"))
            for candidate in candidates.split(","):
                if candidate.strip():
                    check(candidate.split()[0], "srcset")
        style = node.text() if node.tag == "style" else node.get("style")
        if re.search(r"@import\b", style, re.I):
            issues.append("Inline styles must not import a stylesheet")
        for match in re.finditer(r"""url\(\s*["']?([^"')]+)["']?\s*\)""", style, re.I):
            check(match[1], "CSS url")
    return issues


def inspect(source):
    nodes = Document(source).nodes
    issues = offline_issues(nodes)
    ids = {}
    for node in nodes:
        key = node.get("id")
        if key:
            if key in ids:
                issues.append(f"Duplicate id: {key}")
            ids[key] = node
    docs = [n for n in nodes if n.has_class("doc-page")]
    panels = [n for n in nodes if n.has_class("doc-panel")]
    if any(not any(doc.within(panel) for panel in panels) for doc in docs):
        issues.append("Place each .doc-page inside the .doc-panel reading area")
    overview = ids.get("overview")
    if overview not in docs:
        issues.append("Supply a static .doc-page#overview")
    phone = next((n for n in nodes if n.has_class("phone")), None)
    stage = next((n for n in nodes if n.has_class("stage") and phone and phone.within(n)), None)
    if phone and not stage:
        issues.append("Place the .phone inside the .stage preview area")
    if stage and not any(n.has_class("preview-panel") and stage.within(n) for n in nodes):
        issues.append("Place the .stage inside the .preview-panel")
    screens = {}
    for n in nodes:
        if "data-screen" not in n.attrs:
            continue
        key = n.get("data-screen")
        if key in screens or not re.fullmatch(KEY, key):
            issues.append(f"Invalid or repeated screen key: {key!r}")
        if not phone or n.parent is not phone or not n.has_class("screen"):
            issues.append(f"{key!r}: use a .screen directly inside the .phone")
        screens[key] = n
    features = {}
    declarations = {}
    for doc in (n for n in docs if n is not overview):
        name = doc.get("id")
        if not re.fullmatch("rules-" + KEY, name):
            issues.append(f"Use a unique rules-<feature> ID for {name!r}")
            continue
        key, start = name[6:], doc.get("data-start")
        parts = [n for n in nodes if n.within(doc)]
        title = next((n.text() for n in parts if n.tag == "h2"), "")
        if not title:
            issues.append(f"{name}: include a visible h2 feature name")
        if phone and (start not in screens or screens[start].get("data-feature") != key):
            issues.append(f"{name}: start screen must belong to this feature")
        feature = {"key": key, "title": title, "href": "#" + name, "states": [], "reuses": []}
        if start:
            feature["start"] = start
        for n in parts:
            if "data-state-screen" in n.attrs:
                href, target = n.get("href"), n.get("data-state-screen")
                state = STATE.fullmatch(href)
                if (n.tag != "a" or not n.text() or not state or state[1] != key or href in declarations
                        or target not in screens or screens[target].get("data-feature") != key):
                    issues.append(f"{name}: inconsistent state declaration {href!r} → {target!r}")
                else:
                    declarations[href] = target
                    feature["states"].append({"key": state[2], "label": n.text(), "screen": target, "href": href})
            if "data-reuse-flow" in n.attrs:
                if n.tag != "a" or not n.text() or not n.get("href") or not n.get("data-reuse-flow"):
                    issues.append(f"{name}: a reused flow needs a readable source link")
                else:
                    feature["reuses"].append({"key": n.get("data-reuse-flow"), "label": n.text(), "source": n.get("href")})
        states = {state["href"]: state for state in feature["states"]}
        for row in (part for part in parts if "data-exception" in part.attrs):
            cells = [c for c in row.parts if isinstance(c, Element) and c.tag in ("td", "th")]
            if row.tag != "tr" or len(cells) != 3 or not cells[0].text() or not cells[1].text():
                issues.append(f"{name}: an exception row needs a condition, result and state link")
                continue
            links = [n for n in parts if n.tag == "a" and n.within(cells[2])]
            if len(links) != 1 or links[0].get("href") not in states or not links[0].text():
                issues.append(f"{name}: exception row needs one link to a state in the same feature")
                continue
            state = states[links[0].get("href")]
            if "condition" in state:
                issues.append(f"{name}: duplicate exception definition for {state['key']}")
            state.update(condition=cells[0].text(), result=cells[1].text())
            feedback = [n.text() for n in parts if "data-feedback" in n.attrs and n.within(cells[1])]
            if feedback:
                if not all(feedback):
                    issues.append(f"{name}: expected feedback text must be visible in the result cell")
                state["feedback"] = feedback
        features[key] = feature
    if not features:
        issues.append("Supply at least one readable feature specification")
    for key, n in screens.items():
        if n.get("data-feature") not in features:
            issues.append(f"{key}: screen has no corresponding feature specification")
    controls = [n for n in nodes if n.has_class("conditions") and "data-anno" in n.attrs
                and stage and n.within(stage) and not n.within(phone)]
    for n in nodes:
        if n.tag == "a":
            href = n.get("href")
            if href.startswith("#state-") and href not in declarations:
                issues.append(f"Unregistered state link: {href}")
            elif href.startswith("#") and href not in declarations and href[1:] not in ids:
                issues.append(f"Missing fragment target: {href}")
        if "data-to" in n.attrs and n.get("data-to") not in screens:
            issues.append(f"Missing product screen: {n.get('data-to')}")
        if n.get("data-for"):
            for key in n.get("data-for").split():
                if key not in screens:
                    issues.append(f"Condition refers to missing screen: {key}")
        if "data-condition" in n.attrs:
            if (n.tag != "select" or not any(n.within(c) for c in controls) or n.within(phone)
                    or not any(n.within(p) and p.get("data-for") for p in nodes)):
                issues.append(f"Condition {n.get('data-condition')!r} needs a screen-scoped label in the adjacent review panel")
    meta = {n.get("name"): n.get("content") for n in nodes if n.tag == "meta"}
    if not meta.get("prd-version") or not meta.get("changelog"):
        issues.append("Supply prd-version and changelog metadata")
    index = {"version": meta.get("prd-version"), "change": meta.get("changelog"), "features": list(features.values()),
             "counts": {"features": len(features), "screens": len(screens), "states": len(declarations)}}
    return index, issues


def require_valid(issues):
    if issues:
        raise ValueError("\n".join(dict.fromkeys(issues)))


def compile_page(source):
    source = SOURCE_ENTRY.sub("", source)
    css = (ASSETS / "review.css").read_text(encoding="utf-8")
    runtime = (ASSETS / "review.js").read_text(encoding="utf-8")
    for slot, code, tag, attr in (("css", css, "style", "data-prd-shell"), ("js", runtime, "script", "data-prd-runtime")):
        if len(SLOTS[slot].findall(source)) != 1:
            raise ValueError(f"Expected one <{tag} {attr}> slot")
        source = SLOTS[slot].sub(lambda _: f"<{tag} {attr}>\n{code.strip()}\n</{tag}>", source)
    source = SLOTS["index"].sub("", source)
    index, issues = inspect(source)
    require_valid(issues)
    spec = json.dumps(index, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    if not re.search(r"</body\s*>", source, re.I):
        raise ValueError("Close the body before building")
    result = re.sub(r"</body\s*>", lambda _: '<script type="application/json" id="prd-index" data-prd-index>' +
                    spec + '</script>\n</body>', source, count=1, flags=re.I)
    return result, index


def routes(index):
    return {link for f in index["features"] for link in [f["href"], *(s["href"] for s in f["states"])]}


def verify(source, previous=None):
    index, issues = inspect(source)
    if SOURCE_ENTRY.search(source):
        issues.append("Build the source before sharing the standalone HTML")
    for slot, pattern in SLOTS.items():
        contents = pattern.findall(source)
        if len(contents) != 1 or not contents[0].strip():
            issues.append(f"Missing or duplicate built {slot} slot")
    data = SLOTS["index"].search(source)
    if data and json.loads(data[1]) != index:
        issues.append("Embedded index differs from the static specification; rebuild the file")
    if previous:
        previous_index, _ = inspect(previous.read_text(encoding="utf-8"))
        for missing in sorted(routes(previous_index) - routes(index)):
            issues.append(f"Published link disappeared: {missing}")
    require_valid(issues)
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    verbs = parser.add_subparsers(dest="command", required=True)
    build = verbs.add_parser("build", help="inline the review assets and regenerate the specification index")
    build.add_argument("input", type=Path)
    build.add_argument("output", type=Path, nargs="?")
    check = verbs.add_parser("check", help="check a built HTML document")
    check.add_argument("input", type=Path)
    check.add_argument("--previous", type=Path, help="check that published feature and state links still exist")
    args = parser.parse_args()
    source = args.input.read_text(encoding="utf-8")
    if args.command == "build":
        output = args.output
        if output is None and args.input.name.endswith(".src.html"):
            output = args.input.with_name(args.input.name[:-9] + ".html")
        if output is None or output.resolve() == args.input.resolve():
            raise ValueError("Use a distinct output path or an input ending in .src.html")
        result, index = compile_page(source)
        verify(result)
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=output.parent, delete=False) as tmp:
            temporary = Path(tmp.name)
            try:
                tmp.write(result)
            except BaseException:
                temporary.unlink(missing_ok=True)
                raise
        try:
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)
        print(f"Built {output} ({len(result.encode('utf-8')):,} bytes)")
    else:
        index = verify(source, args.previous)
    print("OK", json.dumps(index["counts"]))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"PRD: {error}", file=sys.stderr)
        sys.exit(1)
