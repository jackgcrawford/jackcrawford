# Update the Research page

This patch keeps the existing Jekyll layout and orders the two sections as before.
Entries live in _data/research_entries.json. The table numbers them automatically.

1. Apply this patch from the repository root with `git apply sitewide-publishing.patch`.
   Work on a review branch, not the publishing branch.
2. Preview a new entry: `python3 scripts/preview_research_entry.py 'PUBLICATION_URL'`.
   For an ESCAP page, the tool tries to read the published title. If it cannot, use
   `--title 'Exact title'`. For other publishers, supply `--title` and `--publisher`.
   Check the citation against the original. Optional: `--authors`, `--year`,
   and `--section publications` or `--section opinion`.
3. When satisfied, rerun with the reviewed `--title` and `--write`. It changes
   only the local data file. Inspect `git diff` and preview with
   `bundle exec jekyll serve` after installing the site dependencies.
4. Publish only after reviewing the rendered Research page and the proposed change.

Duplicate links are checked across both sections. Tracking tags, fragments,
and trailing slashes do not count as different publications. Meaningful query
parameters are kept. The URL supplied by the user is retained in the published
link. Non-ESCAP URLs are not fetched automatically. No credentials are needed.

Requires Python 3.9 or later. No Python packages, scheduled jobs, credentials,
or changes to GitHub publishing settings are required.

## Talks, About and Contact

- For a talk: use the same preview command with
  --section professional-talks (or --section academic-talks or --section media), --title, and
  --publisher for the organizer. A link is optional. The talk tables number
  both sections independently.
- About is intentionally edited directly in _pages/about.md. Review both
  languages together before changing personal, employment or academic claims.
- Contact reads the public [at] address from _data/site_contact.json. Keep
  author.email unset so the sidebar cannot show a separate raw address. This
  does not remove prior addresses from Git history and is not a guarantee
  against scraping.
- Run python3 scripts/check_site.py before review. This checks source routes,
  entry data and the address configuration, not whether external sites are online.
