#!/usr/bin/env python3
"""Preview a Research entry. This tool never commits, pushes, or deploys."""
import argparse
import html
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
RESEARCH_DATA = ROOT / "_data" / "research_entries.json"
TALK_DATA = ROOT / "_data" / "talk_entries.json"
TALK_SECTIONS = {"professional-talks", "academic-talks", "media"}
ESCAP_HOSTS = {"www.unescap.org", "unescap.org"}
TRACKING = {"gclid", "fbclid"}
CAP = 512 * 1024

def checked_url(value):
    parsed = urlsplit(value.strip())
    if (parsed.scheme not in {"https", "http"} or not parsed.hostname or
            parsed.username is not None or parsed.password is not None or
            any(ch.isspace() or ord(ch) < 32 for ch in value.strip())):
        raise ValueError("Enter a full https:// or http:// publication URL.")
    _ = parsed.port  # Reject malformed ports.
    return parsed

def url_key(value):
    parsed = checked_url(value)
    query = [(key, val) for key, val in parse_qsl(parsed.query, keep_blank_values=True)
             if key.lower() not in TRACKING and not key.lower().startswith("utm_")]
    host = parsed.hostname.lower().removeprefix("www.")
    port = parsed.port
    if port is not None and (parsed.scheme, port) not in {("http", 80), ("https", 443)}:
        host += ":" + str(port)
    return host, parsed.path.rstrip("/"), urlencode(sorted(query))

def is_escap(value):
    p = checked_url(value)
    return p.scheme == "https" and p.hostname.lower() in ESCAP_HOSTS and p.port in {None, 443}

class EscapRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        newurl = urljoin(req.full_url, newurl)
        if not is_escap(newurl):
            raise ValueError("Source redirected outside ESCAP. Enter the title manually.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

class PageTitle(HTMLParser):
    def __init__(self):
        super().__init__()
        self.metadata_title = ""
        self.title_parts = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == "meta" and props.get("property") == "og:title":
            self.metadata_title = props.get("content") or ""
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)

    def title(self):
        return " ".join((self.metadata_title or "".join(self.title_parts).split(" | ")[0]).split())

def escap_title(url):
    if not is_escap(url):
        return ""
    opener = build_opener(EscapRedirect())
    with opener.open(Request(url, headers={"User-Agent": "ResearchEntryPreview/1.0"}), timeout=12) as response:
        if response.headers.get_content_type() not in {"text/html", "application/xhtml+xml"}:
            return ""
        parser = PageTitle()
        parser.feed(response.read(CAP).decode(response.headers.get_content_charset() or "utf-8", errors="replace"))
        return parser.title()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="Official source URL (optional for talks)")
    parser.add_argument("--section", choices=["publications", "opinion", "professional-talks", "academic-talks", "media"])
    parser.add_argument("--title", help="Exact publication title (overrides ESCAP metadata)")
    parser.add_argument("--publisher", help="Publisher, journal, or talk organizer")
    parser.add_argument("--authors", default="", help="Author list, as it should appear")
    parser.add_argument("--year", type=int, help="Publication year")
    parser.add_argument("--write", action="store_true", help="Apply to the local data file only")
    args = parser.parse_args()
    if args.write and not (args.title or "").strip():
        parser.error("--write requires the reviewed title via --title.")

    try:
        url = (args.url or "").strip()
        is_talk = args.section in TALK_SECTIONS
        if not url and not is_talk:
            parser.error("A source URL is required for Research entries.")
        parsed = checked_url(url) if url else None
        data_file = TALK_DATA if is_talk else RESEARCH_DATA
        data = json.loads(data_file.read_text(encoding="utf-8"))
        if url and any(row["url"] and url_key(row["url"]) == url_key(url)
                       for rows in data.values() for row in rows):
            parser.error("That source URL is already on this page.")
        is_un = bool(url and is_escap(url))
        title = (args.title or "").strip()
        if not title and is_un:
            try:
                title = escap_title(url)
            except (OSError, URLError, ValueError, LookupError):
                pass
        if not title:
            parser.error("Couldn't read a title. Use --title with the exact title from the source.")
        publisher = (args.publisher or ("United Nations ESCAP" if is_un else "")).strip()
        if not publisher:
            parser.error("Use --publisher to provide the publisher or journal.")
        section = args.section or ("opinion" if is_un and parsed.path.startswith("/blog/") else "publications")
        if args.year is not None and not 1000 <= args.year <= 9999:
            parser.error("--year must be a four-digit year.")
        authors = args.authors.strip()
        year = " (" + str(args.year) + ")" if args.year else ""
        heading = "<strong>" + html.escape(authors or publisher) + "</strong>" + year + "."
        citation = heading + "<br><em>" + html.escape(title) + "</em>"
        if authors:
            citation += "<br>" + html.escape(publisher)
        row = {"citation_html": citation, "url": url or None}
        print("Section:", section)
        print("Preview as new [1]:", (authors or publisher) + year + ". " + title)
        if authors:
            print("Publisher:", publisher)
        if url:
            print("URL:", url)
        print("Citation HTML:", citation)
        if args.write:
            data[section.replace("-", "_")].insert(0, row)
            data_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("Updated the local data file only. Review git diff; nothing was pushed.")
        else:
            print("Preview only. Rerun with explicit --title and --write once reviewed.")
    except ValueError as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
