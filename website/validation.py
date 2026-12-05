"""Validate generated static pages and SVG assets."""
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.urls=[]
    def handle_starttag(self,tag,attrs):
        self.urls.extend(v for k,v in attrs if k in ("href","src","srcset") and v)

def validate(out):
    for svg in out.rglob("*.svg"):
        ET.parse(svg)
    for page in out.rglob("*.html"):
        parser=Links();parser.feed(page.read_text(encoding="utf-8"))
        for value in parser.urls:
            u=urlsplit(value)
            if u.scheme or value.startswith(("#","//")) or not u.path: continue
            dest=(page.parent/unquote(u.path)).resolve()
            if not dest.is_relative_to(out) or not dest.exists():
                raise ValueError(f"Broken local link: {page.relative_to(out)}: {value}")
    print(f"Validated {len(list(out.rglob('*.html')))} HTML pages and {len(list(out.rglob('*.svg')))} SVG files.")

