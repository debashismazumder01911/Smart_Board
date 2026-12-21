"""W3Schools (W3S) HTML5 pattern templates and style/structure validator."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Dict, List, Set, Tuple

W3S_VOID_ELEMENTS: Set[str] = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}

W3S_DEPRECATED_TAGS: Set[str] = {"center", "font", "big", "strike", "tt", "marquee", "u"}
W3S_DEPRECATED_ATTRS: Set[str] = {"bgcolor", "cellpadding", "cellspacing", "align", "border"}

W3S_HTML5_BOILERPLATE = (
    "<!DOCTYPE html>\n"
    '<html lang="en">\n'
    "<head>\n"
    '  <meta charset="UTF-8">\n'
    "  <title>Page Title</title>\n"
    "</head>\n"
    "<body>\n\n"
    "  <h1>My First Heading</h1>\n"
    "  <p>My first paragraph.</p>\n\n"
    "</body>\n"
    "</html>\n"
)


@dataclass
class W3SHtmlValidationResult:
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    @property
    def is_strict_w3s_clean(self) -> bool:
        return len(self.errors) == 0 and len(self.warnings) == 0

    def format_report(self) -> str:
        if self.is_strict_w3s_clean:
            return "✓ W3Schools HTML5 Rules Passed (DOCTYPE, head/title/body, lowercase tags, quoted attrs, closed tags)."
        lines: List[str] = []
        for err in self.errors:
            lines.append(f"[Error] {err}")
        for warn in self.warnings:
            lines.append(f"[W3S Tip] {warn}")
        return "\n".join(lines)


class _W3SHtmlInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.doctype_found = False
        self.doctype_exact = False
        self.doctype_line: int = 999999
        self.seen_tags: Set[str] = set()
        self.has_lang_on_html = False
        self.has_meta_charset = False
        self.tag_stack: List[Tuple[str, int]] = []
        self.errors: List[str] = []
        self.warnings: List[str] = []

    def handle_decl(self, decl: str) -> None:
        line, _ = self.getpos()
        if decl.strip().lower() == "doctype html":
            self.doctype_found = True
            self.doctype_line = min(self.doctype_line, line)
            if decl.strip().startswith("DOCTYPE"):
                self.doctype_exact = True

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str | None]]) -> None:
        line, _ = self.getpos()
        self.seen_tags.add(tag)

        raw = self.get_starttag_text() or ""
        m_tag = re.match(r"<\s*([A-Za-z0-9:-]+)", raw)
        if m_tag:
            raw_name = m_tag.group(1)
            if raw_name != raw_name.lower():
                self.warnings.append(f"Line {line}: Use lowercase tag <{tag}> instead of <{raw_name}>.")

        # Check raw attributes for uppercase names & unquoted/single-quoted values
        for m_attr in re.finditer(r"""\s+([A-Za-z_:][-A-Za-z0-9_:.]*)\s*(?:=\s*("[^"]*"|'[^']*'|[^\s"'=<>`]+))?""", raw):
            raw_attr = m_attr.group(1)
            val_token = m_attr.group(2)
            if raw_attr != raw_attr.lower():
                self.warnings.append(f"Line {line}: Use lowercase attribute '{raw_attr.lower()}' instead of '{raw_attr}'.")
            if val_token is not None and not val_token.startswith('"'):
                self.warnings.append(f"Line {line}: Enclose attribute value for '{raw_attr.lower()}' in double quotes (\"...\").")

        attr_dict: Dict[str, str | None] = {k: v for k, v in attrs}
        if tag == "html" and attr_dict.get("lang"):
            self.has_lang_on_html = True
        if tag == "meta" and attr_dict.get("charset"):
            self.has_meta_charset = True
        if tag == "img" and "alt" not in attr_dict:
            self.warnings.append(f"Line {line}: <img> should include an 'alt' attribute (W3Schools accessibility rule).")

        if tag in W3S_DEPRECATED_TAGS:
            self.warnings.append(f"Line {line}: <{tag}> is deprecated in HTML5; use CSS styling instead.")
        for dep_attr in W3S_DEPRECATED_ATTRS.intersection(attr_dict.keys()):
            self.warnings.append(f"Line {line}: Attribute '{dep_attr}' on <{tag}> is outdated in HTML5; prefer CSS.")

        if tag not in W3S_VOID_ELEMENTS and not raw.rstrip().endswith("/>"):
            self.tag_stack.append((tag, line))

    def handle_endtag(self, tag: str) -> None:
        line, _ = self.getpos()
        if tag in W3S_VOID_ELEMENTS:
            self.warnings.append(f"Line {line}: Void element <{tag}> does not need closing </{tag}>.")
            return
        if not self.tag_stack:
            self.errors.append(f"Line {line}: Unexpected closing tag </{tag}>.")
            return
        top_tag, _ = self.tag_stack[-1]
        if top_tag == tag:
            self.tag_stack.pop()
            return
        # Search stack for matching ancestor
        for idx in range(len(self.tag_stack) - 1, -1, -1):
            if self.tag_stack[idx][0] == tag:
                unclosed = [t for t, _ in self.tag_stack[idx + 1 :]]
                self.errors.append(
                    f"Line {line}: Closing </{tag}> before closing {', '.join(f'<{u}>' for u in reversed(unclosed))}."
                )
                del self.tag_stack[idx:]
                return
        self.errors.append(f"Line {line}: Unexpected closing tag </{tag}> with no matching <{tag}>.")


def validate_w3s_html(html_text: str) -> W3SHtmlValidationResult:
    """Validate HTML against W3Schools HTML5 document structure & style rules."""
    cleaned = html_text.strip()
    if not cleaned:
        return W3SHtmlValidationResult(errors=["HTML document is empty."])

    inspector = _W3SHtmlInspector()
    inspector.feed(cleaned)
    inspector.close()

    errors = list(inspector.errors)
    warnings = list(inspector.warnings)

    if not inspector.doctype_found:
        errors.insert(0, "Missing <!DOCTYPE html> declaration at the top of the document.")
    elif not inspector.doctype_exact:
        warnings.append("Use uppercase DOCTYPE as recommended by W3Schools: <!DOCTYPE html>.")

    for req_tag in ("html", "head", "title", "body"):
        if req_tag not in inspector.seen_tags:
            errors.append(f"Missing required <{req_tag}> element.")

    if "html" in inspector.seen_tags and not inspector.has_lang_on_html:
        warnings.append('Add lang attribute to <html>, e.g. <html lang="en">.')
    if "head" in inspector.seen_tags and not inspector.has_meta_charset:
        warnings.append('Include <meta charset="UTF-8"> inside <head> for Bangla & English Unicode.')

    for unclosed_tag, open_line in inspector.tag_stack:
        errors.append(f"Line {open_line}: Unclosed <{unclosed_tag}> tag (missing </{unclosed_tag}>).")

    return W3SHtmlValidationResult(errors=errors, warnings=warnings)
