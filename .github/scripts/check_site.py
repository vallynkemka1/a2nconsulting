"""Stops a deploy if the page has missing files, broken section links or no contact details."""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
html = (root / "index.html").read_text(encoding="utf-8")
ids, links, problems = set(), [], []


class Page(HTMLParser):
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id") in ids:
            problems.append(f"Duplicate id: {attrs['id']}")
        if attrs.get("id"):
            ids.add(attrs["id"])
        links.extend(attrs[k] for k in ("href", "src") if attrs.get(k))
        if tag == "img" and "alt" not in attrs:
            problems.append(f"Image has no alt text: {attrs.get('src')}")


Page().feed(html)
# Compare exact names: GitHub Pages is case-sensitive, Windows is not.
files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
for link in links:
    url = urlsplit(link)
    if link.startswith("#"):
        if link[1:] not in ids:
            problems.append(f"Link to a missing section: {link}")
    elif not url.scheme and not url.netloc and unquote(url.path) not in files:
        problems.append(f"Missing file: {link}")
for name in ("PHONE", "EMAIL"):
    if not re.search(rf"const {name} = '[^']+'", html):
        problems.append(f"{name} is empty in index.html")

print("\n".join(problems) or f"OK: {len(links)} links and files checked")
sys.exit(bool(problems))
