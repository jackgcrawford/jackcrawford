#!/usr/bin/env python3
"""Check portfolio sources without hitting the network or publishing."""
import json
import re
from pathlib import Path

from preview_research_entry import url_key

ROOT = Path(__file__).resolve().parents[1]
NAV = {'/': 'about.md', '/research/': 'publications.md',
       '/talks/': 'talks.html', '/contact/': 'contact.md'}

def check(condition, message):
    if not condition:
        raise SystemExit(message)

def read(path):
    return (ROOT / path).read_text(encoding='utf-8')

def verify_entries(path, allowed_sections, require_links):
    groups = json.loads(read(path))
    check(set(groups) == allowed_sections, f'Unexpected sections in {path}.')
    urls = set()
    for section, rows in groups.items():
        check(isinstance(rows, list), f'{section} is not a list.')
        for row in rows:
            check(isinstance(row.get('citation_html'), str) and row['citation_html'].strip(),
                  f'Missing citation in {section}.')
            url = row.get('url')
            if not url and not require_links:
                continue
            check(isinstance(url, str) and url, f'Missing URL in {section}.')
            key = url_key(url)
            check(key not in urls, f'Duplicate URL in {path}: {url}')
            urls.add(key)

def main():
    nav = set(re.findall(r'(?m)^\s+url:\s*(/\S*?)\s*$', read('_data/navigation.yml')))
    check(set(NAV) <= nav, 'A portfolio page is missing from the main menu.')
    for route, page in NAV.items():
        source = read(f'_pages/{page}')
        bits = source.split('---', 2)
        check(len(bits) == 3 and not bits[0].strip(), f'Missing front matter: {page}.')
        check(re.search(r'(?m)^permalink:\s*'+re.escape(route)+r'\s*$', bits[1]),
              f'Unexpected route for {page}: wanted {route}.')
        check(bits[2].strip(), f'Empty page: {page}.')
    verify_entries('_data/research_entries.json', {'publications','opinion'}, True)
    verify_entries('_data/talk_entries.json', {'professional_talks','academic_talks','media'}, False)
    address = json.loads(read('_data/site_contact.json')).get('public_email','')
    check(re.fullmatch(r'[\w.+-]+ \[at\] [\w.-]+\.[a-zA-Z]{2,}', address),
          'Contact address should use the public [at] format.')
    check('site.data.site_contact.public_email | escape' in read('_pages/contact.md'),
          'Contact page should display the shared public address.')
    author = re.search(r'(?ms)^author:\s*\n(.*?)(?=^\S|\Z)', read('_config.yml'))
    check(author and re.search(r'(?m)^ +email\s*:\s*(?:#[^\n]*)?$', author[1]),
          'Remove the separate sidebar email to avoid showing an old or unobfuscated address.')
    print('Four portfolio routes, entry data, duplicates, and Contact settings passed.')

if __name__ == '__main__':
    main()
