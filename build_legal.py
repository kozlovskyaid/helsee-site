#!/usr/bin/env python3
"""Builds privacy.html and terms.html from the app's own LegalTexts.swift, and
consumer-health.html from the app repo's docs/privacy/consumer-health-data-policy.md.

The site, the embedded texts and the App Privacy answers must agree; copying
by hand is how they stop agreeing. Run after every change to LegalTexts:

    python3 build_legal.py ../healthporter/Helsee/Settings/LegalTexts.swift
"""
import html, re, sys
from pathlib import Path

src = Path(sys.argv[1] if len(sys.argv) > 1 else "../healthporter/Helsee/Settings/LegalTexts.swift").read_text()
updated = re.search(r'lastUpdated = "([^"]+)"', src).group(1)

def sections(name):
    block = src[src.index(f"static let {name}"):]
    block = block[:block.index("\n    ]\n")]
    out = []
    for title, body in re.findall(r'title: "([^"]+)",\s*body: """\n(.*?)\n\s*"""', block, re.S):
        body = body.replace("\\(lastUpdated)", updated)
        paras = [re.sub(r"\s*\n\s*", " ", p.strip()) for p in re.split(r"\n\s*\n", body) if p.strip()]
        out.append((title, paras))
    return out

def render(paras):
    parts, bullets = [], []
    for p in paras:
        if p.startswith("• "):
            bullets.append(f"<li>{html.escape(p[2:])}</li>")
            continue
        if bullets:
            parts.append("<ul>" + "".join(bullets) + "</ul>"); bullets = []
        parts.append(f"<p>{html.escape(p)}</p>")
    if bullets: parts.append("<ul>" + "".join(bullets) + "</ul>")
    return "\n".join(parts)

page = Path("_page.html").read_text()
for name, file, title in [("privacy", "privacy.html", "Privacy Policy"), ("termsOfUse", "terms.html", "Terms of Use")]:
    key = "privacyPolicy" if name == "privacy" else name
    body = "\n".join(f"<h3>{html.escape(t)}</h3>\n{render(p)}" for t, p in sections(key))
    content = f'<div class="card"><h2>{title}</h2>\n<p class="meta">Last updated: {updated}. This text is the same as the one inside the app.</p>\n{body}\n</div>'
    Path(file).write_text(page.replace("{{TITLE}}", f"{title} — Helsee").replace("{{CONTENT}}", content))
    print("wrote", file)


# The Consumer Health Data Privacy Policy (Washington's My Health My Data Act
# and similar state laws) lives in the app repo as Markdown, next to the other
# privacy documents. Only the subset of Markdown it uses is understood:
# headings, paragraphs, "- " lists, pipe tables, **bold**, `code`, comments.
def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)

def markdown(md):
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    out, title, meta = [], None, None
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = [l.rstrip() for l in block.strip().splitlines() if l.strip()]
        if not lines:
            continue
        if lines[0].startswith("# "):
            title = lines[0][2:].strip(); continue
        if lines[0].startswith("## "):
            out.append(f"<h3>{inline(lines[0][3:].strip())}</h3>")
            lines = lines[1:]
            if not lines: continue
        if lines[0].startswith("Last updated:") and meta is None:
            meta = lines[0]; continue
        if lines[0].startswith("|"):
            rows = [[c.strip() for c in l.strip("|").split("|")] for l in lines if not re.match(r"^\|[\s\-|:]+\|$", l)]
            head, rest = rows[0], rows[1:]
            out.append('<table style="width:100%;border-collapse:collapse;margin-bottom:14px">'
                       + "<tr>" + "".join(f'<th style="text-align:left;padding:6px 8px;border-bottom:2px solid #d8e2e1">{inline(c)}</th>' for c in head) + "</tr>"
                       + "".join("<tr>" + "".join(f'<td style="vertical-align:top;padding:6px 8px;border-bottom:1px solid #e6eceb">{inline(c)}</td>' for c in r) + "</tr>" for r in rest)
                       + "</table>")
            continue
        if lines[0].startswith("- "):
            items, cur = [], None
            for l in lines:
                if l.startswith("- "):
                    if cur is not None: items.append(cur)
                    cur = l[2:].strip()
                else:
                    cur += " " + l.strip()
            items.append(cur)
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            continue
        out.append(f"<p>{inline(' '.join(l.strip() for l in lines))}</p>")
    return title, meta, "\n".join(out)

chd = Path(sys.argv[2] if len(sys.argv) > 2 else "../healthporter/docs/privacy/consumer-health-data-policy.md")
title, meta, body = markdown(chd.read_text())
content = f'<div class="card"><h2>{html.escape(title.replace("Helsee — ", ""))}</h2>\n<p class="meta">{html.escape(meta or "")}</p>\n{body}\n</div>'
Path("consumer-health.html").write_text(page.replace("{{TITLE}}", f"{title.replace('Helsee — ', '')} — Helsee").replace("{{CONTENT}}", content))
print("wrote consumer-health.html")
