"""Basic website checks. Run with:  py validate.py
Exit code 0 means success; 1 means failure (GitHub Actions reads this)."""
import sys
from html.parser import HTMLParser
from pathlib import Path

REQUIRED_FILES = ["index.html", "style.css"]
# These tags never have a closing tag.
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "source", "track", "wbr"}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open_tags = []      # (tag, line number)
        self.seen = set()
        self.errors = []
        self.title = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        line = self.getpos()[0]
        self.seen.add(tag)
        if tag == "img" and "alt" not in attrs:
            self.errors.append(f"line {line}: <img> is missing the alt text")
        if tag not in VOID_TAGS:
            self.open_tags.append((tag, line))

    def handle_startendtag(self, tag, attrs):
        # Handles self-closing forms such as <br />
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.open_tags.pop()

    def handle_endtag(self, tag):
        line = self.getpos()[0]
        if tag in VOID_TAGS:
            return
        if not self.open_tags:
            self.errors.append(f"line {line}: </{tag}> has no opening tag")
            return
        last_tag, last_line = self.open_tags[-1]
        if last_tag == tag:
            self.open_tags.pop()
            return
        self.errors.append(
            f"line {line}: found </{tag}> but <{last_tag}> from line "
            f"{last_line} is still open")
        # Recover, so one mistake does not produce many messages.
        names = [name for name, _ in self.open_tags]
        if tag in names:
            while self.open_tags.pop()[0] != tag:
                pass

    def handle_data(self, data):
        if self.open_tags and self.open_tags[-1][0] == "title":
            self.title += data


def main():
    errors = [f"Required file is missing: {name}"
              for name in REQUIRED_FILES if not Path(name).is_file()]

    if not errors:
        html = Path("index.html").read_text(encoding="utf-8")
        checker = Checker()
        checker.feed(html)
        checker.close()
        errors += checker.errors
        errors += [f"line {line}: <{tag}> is never closed"
                   for tag, line in checker.open_tags]
        if not html.lstrip().lower().startswith("<!doctype html>"):
            errors.append("The first line must be <!DOCTYPE html>")
        errors += [f"Missing <{tag}> tag"
                   for tag in ("html", "head", "title", "body", "h1")
                   if tag not in checker.seen]
        if "title" in checker.seen and not checker.title.strip():
            errors.append("The <title> is empty")
        if 'href="style.css"' not in html:
            errors.append("index.html does not link to style.css")

    if errors:
        print("VALIDATION FAILED")
        for error in errors:
            print(" -", error)
        sys.exit(1)

    print("VALIDATION PASSED: files exist and HTML looks correct.")


if __name__ == "__main__":
    main()