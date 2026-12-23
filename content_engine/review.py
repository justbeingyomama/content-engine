"""One page for the human reviewer: the post, the failed checks, and every claim to verify."""
import html
import re

from . import draft as d


def _inline(text):
    text = html.escape(text)
    text = re.sub(r"\[CLAIM:\s*([^\]]+)\]", r"<mark>\1</mark>", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)", r'<a href="\2">\1</a>', text)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)


def to_html(markdown):
    out = []
    for block in re.split(r"\n\s*\n", re.sub(r"^(#{1,3} .+)$", r"\n\1\n", markdown, flags=re.M)):
        lines = [l.strip() for l in block.strip().splitlines()]
        if not lines:
            continue
        heading = re.match(r"(#{1,3}) (.+)", lines[0])
        if heading:
            n = len(heading.group(1))
            out.append(f"<h{n}>{_inline(heading.group(2))}</h{n}>")
        elif all(re.match(r"[-*] ", l) for l in lines):
            out.append("<ul>" + "".join(f"<li>{_inline(l[2:])}</li>" for l in lines) + "</ul>")
        elif all(re.match(r"\d+\. ", l) for l in lines):
            out.append("<ol>" + "".join(f"<li>{_inline(l.split(' ', 1)[1])}</li>" for l in lines) + "</ol>")
        else:
            out.append(f"<p>{_inline(' '.join(lines))}</p>")
    return "\n".join(out)


def page(draft, results):
    failed = [(n, t) for n, ok, t in results if not ok]
    items = lambda rows: "".join(f"<li>{r}</li>" for r in rows)
    e = html.escape
    checks = (f"<p>{len(failed)} of {len(results)} checks failed.</p><ul>"
              + items(f"<strong>{e(n)}</strong> {e(t)}" for n, t in failed) + "</ul>"
              if failed else f"<p>All {len(results)} checks passed.</p>")
    found = d.claims(draft["blog"])
    claims = "<ul>" + items(e(c) for c in found) + "</ul>" if found else "<p>None marked.</p>"
    meta = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in draft["meta"].items())
    slides = "<pre>" + e(draft["carousel"]) + "</pre>"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Draft review</title><style>
body{{margin:0;font:17px/1.6 Georgia,serif;color:#1c2420;background:#f4f2ea}}
main{{display:grid;grid-template-columns:minmax(0,1fr) 340px;max-width:1120px;margin:auto}}
article{{background:#fff;padding:40px 52px}} aside{{padding:40px 28px;font:14px/1.5 system-ui,sans-serif}}
h1{{font-size:34px;line-height:1.15}} h2{{margin-top:1.6em}} aside h2{{font-size:15px;margin:1.6em 0 .4em}} aside h2:first-child{{margin-top:0}}
mark{{background:#ffe08a}} aside ul{{padding-left:18px}} dt{{color:#5b665f}} dd{{margin:0 0 8px}} pre{{white-space:pre-wrap;font:inherit}}
a{{color:#17523f}} @media(max-width:820px){{main{{display:block}}article{{padding:28px 22px}}}}
</style></head><body><main><article>
{to_html(draft['blog'])}
</article><aside><h2>Checks</h2>{checks}<h2>Claims to verify</h2>{claims}<h2>Search details</h2><dl>{meta}</dl>
<h2>Carousel</h2>{slides}<h2>Caption</h2><p>{e(draft['caption'])}</p></aside></main></body></html>
"""
