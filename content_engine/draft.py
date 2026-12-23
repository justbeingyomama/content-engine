"""Read a draft into its parts, and build what can be built without a model."""
import json
import re

SECTIONS = ("METADATA", "BLOG", "CAROUSEL", "CAPTION")
CLAIM = re.compile(r"\[CLAIM:\s*((?:[^\[\]]|\[[^\]]*\])+)\]")  # allows [brackets] inside


def parse(text):
    """Split a draft into sections. A missing section is an error, not a blank."""
    parts = re.split(r"^===([A-Z]+)===\s*$", text, flags=re.M)
    found = {parts[i]: parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}
    missing = [s for s in SECTIONS if not found.get(s)]
    if missing:
        raise ValueError("draft is missing: " + ", ".join(missing))
    meta = {}
    for line in found["METADATA"].splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip().lower()] = value.strip()
    return {"meta": meta, "blog": found["BLOG"], "carousel": found["CAROUSEL"], "caption": found["CAPTION"]}


def claims(blog):
    return CLAIM.findall(blog)


def without_markers(text):
    return CLAIM.sub(r"\1", text)


def faq(blog):
    """Question and answer pairs from the FAQ section."""
    match = re.search(r"^## .*\bFAQ\b.*$([\s\S]*?)(?=^## |\Z)", blog, re.M | re.I)
    if not match:
        return []
    pairs = re.findall(r"^### (.+)\n+([\s\S]*?)(?=^### |\Z)", match.group(1), re.M)
    return [(q.strip(), " ".join(a.split())) for q, a in pairs]


def slides(carousel):
    """'Headline | body' lines to slides."""
    out = []
    for line in filter(str.strip, carousel.splitlines()):
        head, sep, body = without_markers(re.sub(r"^\s*Slide \d+[^:]*:\s*", "", line)).partition("|")
        if not sep or not head.strip():
            raise ValueError(f"slide needs 'headline | body': {line.strip()!r}")
        out.append({"headline": head.strip(), "body": body.strip()})
    return out


def deck(draft, config):
    """A file that Carousel Studio can open."""
    items = [{**s, "tag": "", "url": ""} for s in slides(draft["carousel"])]
    items[-1]["url"] = config["site"]
    return {"brand": {"name": config["business"]}, "slides": items}


def schema(draft, config):
    """Search markup, built from the draft so it always matches the page."""
    text = without_markers(draft["blog"])
    title = re.search(r"^# (.+)$", text, re.M)
    graph = [{"@type": "BlogPosting", "headline": title.group(1) if title else "",
              "description": draft["meta"].get("meta description", ""),
              "author": {"@type": "Organization", "name": config["business"]}}]
    pairs = faq(text)
    if pairs:
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs]})
    # "<" is escaped so the text cannot close the script tag this gets pasted into.
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, indent=2).replace("<", "\\u003c")
