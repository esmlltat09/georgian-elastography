"""Build the checked-in static site. Run with Python 3 and no dependencies."""

import json
import re
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import quote, unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DIST = ROOT / "dist"
HOMES = {"ka": "index.html", "ru": "ru.html", "en": "en.html"}
HOME_ID = "home"


def filename(lang, section_id):
    if section_id == HOME_ID:
        return HOMES[lang]
    prefix = "" if lang == "ka" else f"{lang}-"
    return f"{prefix}{section_id}.html"


def action_href(href, lang, sections):
    if href.startswith("section:"):
        section_id = href.removeprefix("section:")
        if section_id not in sections and section_id != HOME_ID:
            raise ValueError(f"Unknown section link: {href}")
        return filename(lang, section_id)
    if href.startswith("mailto:"):
        address, separator, query = href.partition("?")
        if not separator:
            return address
        if not query.startswith("subject="):
            raise ValueError(f"Expected a mailto subject: {href}")
        subject = unquote(query.removeprefix("subject="))
        return f"{address}?subject={quote(subject, safe='')}"
    url = urlsplit(href)
    if url.scheme == "https" and url.hostname:
        return href
    raise ValueError(f"Expected an HTTPS, mailto or section link: {href}")


def section_main(lang, section, labels, sections):
    links = []
    for link in section["links"]:
        href = escape(action_href(link["href"], lang, sections))
        links.append(f'        <li><a href="{href}">{escape(link["text"])}</a></li>')
    actions = ""
    if links:
        actions = '      <ul class="section-actions">\n' + "\n".join(links) + "\n      </ul>\n"
    return (
        '  <main id="main" class="subpage">\n'
        '    <div class="wrap subpage-inner">\n'
        f'      <nav class="crumbs" aria-label="{escape(labels["crumbs"])}">'
        f'<a href="{HOMES[lang]}">{escape(labels["home"])}</a></nav>\n'
        f'      <h1>{escape(section["title"])}</h1>\n'
        f'      <p class="section-intro">{escape(section["body"])}</p>\n'
        f"{actions}    </div>\n"
        "  </main>"
    )


def render(lang, section_id, sections, interface, template):
    labels = interface[lang]
    menu_items = {HOME_ID: labels["home"]}
    menu_items.update({key: row[lang]["title"] for key, row in sections.items()})
    menu_links = []
    for key, title in menu_items.items():
        current = ' aria-current="page"' if key == section_id else ""
        menu_links.append(
            f'            <li><a href="{filename(lang, key)}"{current}>{escape(title)}</a></li>'
        )

    language_links, alternates = [], []
    for code in HOMES:
        url = filename(code, section_id)
        current = ' aria-current="page"' if code == lang else ""
        language = escape(interface[code]["language"])
        short = escape(interface[code]["short_language"])
        language_links.append(
            f'        <a href="{url}" lang="{code}" hreflang="{code}" '
            f'aria-label="{language}"{current}>{short}</a>'
        )
        alternates.append(f'  <link rel="alternate" hreflang="{code}" href="{url}">')
    alternates.append(
        f'  <link rel="alternate" hreflang="x-default" href="{filename("ka", section_id)}">'
    )

    if section_id == HOME_ID:
        main = (SRC / "home" / f"{lang}.html").read_text(encoding="utf-8").rstrip()
        credit = (SRC / "home" / f"{lang}-credit.html").read_text(encoding="utf-8")
        title = f'{labels["name"]} | GAUE'
        description = labels["description"]
    else:
        section = sections[section_id][lang]
        main = section_main(lang, section, labels, sections)
        credit = ""
        title = f'{section["title"]} | GAUE'
        description = section["body"]

    values = {key: escape(value) for key, value in labels.items()}
    values.update(
        lang=lang,
        main=main,
        credit=credit,
        home_url=HOMES[lang],
        title=escape(title),
        description=escape(description),
        menu_links="\n".join(menu_links),
        language_links="\n".join(language_links),
        alternates="\n".join(alternates),
    )
    return template.substitute(values)


def build():
    interface = json.loads((SRC / "interface.json").read_text(encoding="utf-8"))
    template = Template((SRC / "page.html").read_text(encoding="utf-8"))
    rows = json.loads((ROOT / "content" / "sections.json").read_text(encoding="utf-8"))
    sections = {}
    for row in rows:
        key = row["id"]
        if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", key):
            raise ValueError(f"Invalid section identifier: {key}")
        if key in sections or key == HOME_ID:
            raise ValueError(f"Duplicate section identifier: {key}")
        sections[key] = row

    pages = {}
    for lang in HOMES:
        for section_id in (HOME_ID, *sections):
            path = DIST / filename(lang, section_id)
            if path in pages:
                raise ValueError(f"Repeated output filename: {path.name}")
            pages[path] = render(lang, section_id, sections, interface, template)

    for path, page in pages.items():
        path.write_bytes(page.encode("utf-8"))
    print(f"Built {len(pages)} pages in {DIST}")


if __name__ == "__main__":
    build()
