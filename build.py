#!/usr/bin/env python3
"""Build index.html from data/ and content/. No dependencies: python3 build.py

Edit these, then rebuild:
  content/bio.md       the bio paragraph (markdown links allowed)
  content/cv.md        only read for the co-author lists of each publication
  data/research.yml    publications (title, url, year, type, venue, status)
  data/media.yml       media interviews (title, url, year, outlet)

It also writes cv/, research/, publications/ and media/ pages. Nothing links to them; they
exist so the addresses of the previous site keep working and stay in search results. The
interactive figure pages, redirects, 404.html and sitemap.xml are written too.
"""
import difflib, html, os, re, sys, unicodedata
from collections import OrderedDict

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "index.html")
# Where the PDF links point. The preview build passes an absolute address.
FILES = os.environ.get("FILES_BASE", "files/")

PROFILE = {
    "name": "Nicholas H. Roy",
    "tagline": "Climate Finance and Carbon Pricing Expert Working on Subnational Policy",
    "location": "Washington D.C.",
    "email": "nicholash.roy@gmail.com",
    # name, address, icon, and the site's own brand colour (blank: same colour as the text)
    "links": [
        ("U.S. Climate Alliance", "https://usclimatealliance.org/", "fa-solid fa-briefcase", ""),
        ("Google Scholar", "https://scholar.google.com/citations?hl=en&user=NSh5dWEAAAAJ", "fa-brands fa-google-scholar", "#4285f4"),
        ("LinkedIn", "https://www.linkedin.com/in/nicholashroy", "fa-brands fa-linkedin", "#0a66c2"),
        ("Bluesky", "https://bsky.app/profile/nicholasroy.info", "fa-brands fa-bluesky", "#1185fe"),
        ("GitHub", "https://github.com/NicholasHRoy", "fa-brands fa-github", ""),
        ("ResearchGate", "https://www.researchgate.net/profile/Nicholas-Roy-3", "fa-brands fa-researchgate", "#00ccbb"),
        ("ORCID", "https://orcid.org/0000-0001-9307-4196", "fa-brands fa-orcid", "#a6ce39"),
    ],
}

# Notes that sit in the feed at a point in time: (year the note falls in, label, text).
# Each appears after that year's items and stays visible whatever the filter.
NOTES = [
    ("2026", "May 2026", "I joined the U.S. Climate Alliance where my policy work is less public facing."),
]

TYPES = OrderedDict([
    ("journal", ("Journal article", "Journal articles")),
    ("working-paper", ("Report or working paper", "Reports and working papers")),
    ("issue-brief", ("Issue brief", "Issue briefs")),
    ("blog", ("Blog", "Blogs")),
    ("public-comment", ("Public comment", "Public comments")),
    ("media", ("Media", "Media")),
])

e = html.escape


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def load_yaml_list(text):
    """Reads the flat '- key: value' lists these data files use."""
    items = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^(-\s+|\s+)([A-Za-z_]+):\s*(.*)$", line)
        if not m:
            raise SystemExit("Can't read data line: " + line)
        if m.group(1).startswith("-"):
            items.append({})
        v = m.group(3).strip()
        if len(v) > 1 and v[0] == v[-1] == '"':
            v = v[1:-1].replace('\\"', '"')
        items[-1][m.group(2)] = v
    return items


def norm(s):
    s = unicodedata.normalize("NFKD", html.unescape(s)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def inline(s):
    s = e(s, quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)
    return s


def flip(name):
    """'van Brummen A.' -> 'A. van Brummen'"""
    parts = name.split()
    return name if len(parts) < 2 else parts[-1] + " " + " ".join(parts[:-1])


def coauthors(cv):
    out = {}
    pat = re.compile(r'<li>\d{4}:\s*(.*?)\s*"(.+?)"(?=,\s*<em>|\s*\(forthcoming\)|\s*<)')
    for line in cv.splitlines():
        m = pat.search(line)
        if not m:
            continue
        names = [n.strip() for n in re.sub(r"</?strong>", "", m.group(1)).split(",") if n.strip()]
        who = [flip(n) for n in names]
        out[norm(m.group(2))] = who
        for url in re.findall(r'href="([^"]+)"', line):
            out[url.rstrip("/")] = who
    return out


def author_line(names):
    """Every author in published order, with Nick's name in bold."""
    if not names:
        return ""
    # Non-breaking spaces keep each name on one line.
    return ", ".join("<strong>N.&nbsp;Roy</strong>" if n == "N. Roy" else e(n).replace(" ", "&nbsp;") for n in names)


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def day_label(d):
    """'2025-08-27' -> 'Aug 27'; a date known only to the month, '2025-02' -> 'Feb'."""
    parts = d.split("-")
    label = MONTHS[int(parts[1]) - 1]
    return label + "&nbsp;%d" % int(parts[2]) if len(parts) > 2 else label


def sort_key(p):
    """Newest first. No date (forthcoming) goes to the top of its year; month-only sits mid-month."""
    d = p.get("date") or "%s-12-31" % p["year"]
    return d if len(d) > 7 else d + "-15"


def pub_html(p):
    title = e(p["title"])
    if p.get("url"):
        title = '<a href="%s">%s</a>' % (e(p["url"]), title)
    meta = []
    if p.get("date"):
        meta.append(day_label(p["date"]))
    meta.append("<em>%s</em>" % e(p["venue"]))
    meta.append(TYPES[p["type"]][0])
    if p.get("status"):
        meta.append(e(p["status"]).capitalize())
    if p["with"]:
        meta.append(p["with"])
    return ('<li class="entry" data-type="%s" data-t="%.4f"><span class="entry-title">%s</span>'
            '<span class="entry-meta"><i class="dot" aria-hidden="true"></i>%s</span></li>'
            % (p["type"], p["t"], title, " · ".join(meta)))


def cv_sections(cv):
    lines = cv.splitlines()
    secs, cur = [], None
    for i, line in enumerate(lines):
        if i + 1 < len(lines) and re.match(r"^=+\s*$", lines[i + 1]) and line.strip():
            cur = [line.strip(), []]
            secs.append(cur)
        elif re.match(r"^=+\s*$", line):
            continue
        elif cur:
            cur[1].append(line)
    return secs


def cv_body(lines):
    """The small subset of markdown that content/cv.md uses, plus its raw HTML lists."""
    out, depth = [], 0

    def close(to):
        nonlocal depth
        while depth > to:
            out.append("</li></ul>")
            depth -= 1

    for line in lines:
        m = re.match(r"^(\s*)\*\s+(.*)$", line)
        if m:
            d = len(m.group(1)) // 2 + 1
            if d > depth:
                out.append("<ul>")
                depth += 1
            else:
                close(d)
                out.append("</li>")
            out.append("<li>" + inline(m.group(2)))
            continue
        t = line.strip()
        if not t:
            continue
        close(0)
        out.append(t if t.startswith("<") else "<p>%s</p>" % inline(t))
    close(0)
    return "\n".join(out)


def old_entry(p):
    title = e(p["title"])
    if p.get("url"):
        title = '<a href="%s">%s</a>' % (e(p["url"]), title)
    meta = ["<em>%s</em>" % e(p["venue"]), e(p["year"])]
    if p.get("status"):
        meta.append(e(p["status"]).capitalize())
    if p["with"]:
        meta.append(p["with"])
    return ('<li class="entry"><span class="entry-title">%s</span><span class="entry-meta">%s</span></li>'
            % (title, " · ".join(meta)))


OLD_NOTE = ('  <p class="old-note">This page is kept so older links still work. The current version of '
            'this material is on the <a href="../">home page</a>.</p>')
SITE = "https://www.nicholasroy.info/"

# Interactive figures: address, title, the file shown, and its natural width and height.
FIGURES = [
    ("extensions-map", "Power Plant Extensions Map", "/files/fig13_extensions_map_2025.html", 1100, 650),
    ("fig1-annual-additions-retirements", "Annual Additions & Retirements", "/files/webpages/fig1_annual_additions_retirements.html", 1200, 600),
    ("fig2-capacity-projection-2030", "Capacity Projection 2030", "/files/webpages/fig2_capacity_projection_2030.html", 700, 600),
    ("fig3-cancellations-2025", "Cancellations 2025", "/files/webpages/fig3_cancellations_2025.html", 1100, 650),
]

# Old addresses that simply pointed somewhere else.
REDIRECTS = [("resume/index.html", "cv/"), ("about/index.html", ""), ("about.html", "")]


def figure_body(src, w, h):
    """The figure in a frame that shrinks to fit narrow screens."""
    return """  <div id="map-container" style="width:100%%; overflow:hidden;">
    <iframe id="map-iframe" src="%s" scrolling="no" style="border:none; width:%dpx; height:%dpx; transform-origin:0 0;"></iframe>
  </div>
  <script>
  function scaleMap() {
    var container = document.getElementById('map-container');
    var iframe = document.getElementById('map-iframe');
    var scale = Math.min(1, container.offsetWidth / %d);
    iframe.style.transform = 'scale(' + scale + ')';
    container.style.height = (%d * scale) + 'px';
  }
  window.addEventListener('load', scaleMap);
  window.addEventListener('resize', scaleMap);
  </script>""" % (e(src), w, h, w, h)


def write_file(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def write_other_pages(pubs, cv, fill):
    """Everything besides the home page: pages kept at the previous site's addresses (nothing
    links to them), the interactive figures, redirects, the not-found page and the sitemap."""
    def listing(kinds):
        out = []
        for t in kinds:
            items = [p for p in pubs if p["type"] == t]
            if len(kinds) > 1:
                out.append("<h2>%s</h2>" % e(TYPES[t][1]))
            out.append('<ul class="entries">\n%s\n</ul>' % "\n".join(old_entry(p) for p in items))
        return "\n".join(out)

    written = [t for t in TYPES if t != "media"]
    cv_html = "\n".join('<section><h2>%s</h2>\n%s\n</section>' % (e(t), cv_body(b)) for t, b in cv_sections(cv))
    # address, title, description, body, note, class of the main block
    pages = [
        ("cv", "Resume/CV", "Education, experience, publications and service.", cv_html, OLD_NOTE, "old"),
        ("research", "Research", "All research publications, working papers, issue briefs, and commentary.", listing(written), OLD_NOTE, "old"),
        ("publications", "Publications", "Journal articles, reports, issue briefs, blogs and public comments.", listing(written), OLD_NOTE, "old"),
        ("media", "Media Interviews", "Interviews, podcasts, and media appearances.", listing(["media"]), OLD_NOTE, "old"),
    ]
    for path, title, src, w, h in FIGURES:
        pages.append((path, title, title, figure_body(src, w, h), "", "old wide"))
    tpl = read("page.html")

    def render(title, desc, body, note, cls, base, head):
        page = tpl.replace('<main class="old">', '<main class="%s">' % cls)
        for k, v in dict(fill, TITLE=e(title), DESCRIPTION=e(desc), BODY=body, NOTE=note, BASE=base, HEAD=head).items():
            page = page.replace("{{%s}}" % k, v)
        left = re.findall(r"\{\{[A-Z_]+\}\}", page)
        if left:
            raise SystemExit("Unfilled placeholders in %s: %s" % (title, left))
        return page

    for path, title, desc, body, note, cls in pages:
        write_file(path + "/index.html", render(title, desc, body, note, cls, "../",
                                                '<link rel="canonical" href="%s%s/">' % (SITE, path)))
    write_file("404.html", render("Page not found", "Page not found.",
                                  '  <p>That address does not exist on this site. Everything is on the <a href="/">home page</a>.</p>',
                                  "", "old", "/", '<meta name="robots" content="noindex">'))
    for rel, to in REDIRECTS:
        write_file(rel, '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>%s</title>\n'
                        '<link rel="canonical" href="%s%s"><meta http-equiv="refresh" content="0; url=/%s">\n'
                        '</head><body><p>This page has moved to <a href="/%s">%s%s</a>.</p></body></html>\n'
                   % (fill["NAME"], SITE, to, to, to, SITE, to))
    urls = [""] + [p[0] + "/" for p in pages]
    write_file("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "".join("  <url><loc>%s%s</loc></url>\n" % (SITE, u) for u in urls) + "</urlset>\n")
    write_file("robots.txt", "User-agent: *\nAllow: /\nSitemap: %ssitemap.xml\n" % SITE)
    write_file(".nojekyll", "")  # tells GitHub Pages to serve the files as they are
    return len(pages)


def main():
    cv = read("content", "cv.md")
    pubs = load_yaml_list(read("data", "research.yml"))
    media = load_yaml_list(read("data", "media.yml"))
    names = coauthors(cv)
    for p in pubs:
        k = p.get("url", "").rstrip("/")
        if k not in names:
            k = norm(p["title"])
        if k not in names:
            near = difflib.get_close_matches(k, list(names), 1, 0.8)
            k = near[0] if near else None
            if not k:
                print("note: no author list found for:", p["title"])
        p["with"] = author_line(names.get(k))
        if p["type"] not in TYPES:
            raise SystemExit("Unknown type: " + p["type"])

    for m in media:
        pubs.append({"title": m["title"], "url": m["url"], "year": m["year"], "type": "media",
                     "venue": m["outlet"], "with": "", "date": m.get("date")})

    # One feed in order of publication date, newest first, grouped by the year listed.
    years = OrderedDict()
    for p in sorted(pubs, key=lambda p: (int(p["year"]), sort_key(p)), reverse=True):
        years.setdefault(p["year"], []).append(p)
    # The timeline shows the feed in order, evenly spaced: one slot for each year label and one
    # for each item beneath it. script.js lays it out again whenever the filter changes.
    # A note also leaves a vertical ellipsis on the timeline, in a slot of its own.
    slots = len(pubs) + len(years) + len(NOTES)
    groups, labels, dots = [], [], []
    k = 0
    for n, (y, items) in enumerate(years.items()):
        age = n / max(1, len(years) - 1)  # 0 for the newest year, 1 for the oldest
        labels.append('<button type="button" data-year="%s" style="--age:%.2f;--t:%.4f" title="%d items">%s</button>'
                      % (e(y), age, k / slots, len(items), e(y)))
        k += 1
        for p in items:
            p["t"] = (k + 0.5) / slots
            k += 1
            dots.append('<i class="pt%s" data-type="%s" style="--t:%.4f" aria-hidden="true"></i>'
                        % ("" if p.get("date") else " undated", p["type"], p["t"]))
        groups.append('<section class="year" id="y%s" data-year="%s" style="--age:%.2f"><h3>%s</h3><ul class="entries">\n%s\n</ul></section>'
                      % (e(y), e(y), age, e(y), "\n".join(pub_html(p) for p in items)))
        for ny, label, text in NOTES:
            if ny == y:
                groups.append('<p class="feed-note"><span class="feed-note-when">%s,</span> %s</p>' % (e(label), e(text)))
                dots.append('<i class="gap" data-year="%s" style="--t:%.4f" aria-hidden="true">&#8942;</i>'
                            % (e(ny), (k + 0.5) / slots))
                k += 1
    stops = labels + dots + ['<i class="now" aria-hidden="true"></i>']

    tabs = ['<button type="button" class="tab" data-filter="all" aria-pressed="true">All</button>']
    for t, (_, plural) in TYPES.items():
        tabs.append('<button type="button" class="tab" data-filter="%s" aria-pressed="false"><i class="dot" aria-hidden="true"></i>%s</button>' % (t, plural))

    links = "\n".join('<li><a href="%s"><i class="%s"%s aria-hidden="true"></i>%s</a></li>'
                      % (e(u), e(i), ' style="color:%s"' % e(c) if c else "", e(n))
                      for n, u, i, c in PROFILE["links"])
    page = read("template.html")
    fill = {
        "NAME": e(PROFILE["name"]), "TAGLINE": e(PROFILE["tagline"]),  "LOCATION": e(PROFILE["location"]),
        "EMAIL": e(PROFILE["email"]), "LINKS": links, "BIO": inline(read("content", "bio.md").strip()),
        "TABS": "\n".join(tabs), "TIMELINE": "\n".join(stops), "FEED": "\n".join(groups),
        "CV_PDF": e(FILES + "NicholasRoyCV(2026).pdf"),
        "RESUME_PDF": e(FILES + "Roy_Resume%20(December%202026).pdf"),
        # The preview can't save files, so there the links just open the PDFs.
        "DOWNLOAD": "" if FILES.startswith("http") else " download",
    }
    for k, v in fill.items():
        page = page.replace("{{%s}}" % k, v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", page)
    if left:
        raise SystemExit("Unfilled placeholders: %s" % left)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", OUT, "-", len(pubs), "feed items, of which", len(media), "interviews")
    if os.path.abspath(OUT) == os.path.join(ROOT, "index.html"):
        keep = ("NAME", "LOCATION", "CV_PDF", "RESUME_PDF")
        n = write_other_pages(pubs, cv, {k: fill[k] for k in keep})
        print("wrote", n, "other pages, redirects, 404.html and sitemap.xml")


main()
