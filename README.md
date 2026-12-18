# nicholasroy.info

A one-page static site: biography on the left and one feed of research and media interviews on the right, with resume and CV downloads in the header.

- Edit `content/bio.md`, `data/research.yml` or `data/media.yml`, then run `python3 build.py` to rewrite `index.html`.
- Each item in the data files has a `date` (YYYY-MM-DD, or YYYY-MM when only the month is known). The feed is ordered by it, newest first.
- Layout is in `template.html`, styling in `style.css`, the research filter in `script.js`.

Pushing to `master` publishes the site at nicholasroy.info.
- `cv/`, `research/`, `publications/` and `media/` are rebuilt by `build.py` from `page.html`. Nothing links to them; they keep the previous site's addresses working. The figure pages, redirects, `404.html` and `sitemap.xml` are rebuilt too.
- Fonts are in `fonts/` (loaded by `fonts.css`) and the link icons in `vendor/fontawesome/`, so the site loads nothing from other servers.
