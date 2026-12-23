"""Rules every draft must pass. Plain code, so the same draft always gets the same result."""
import re

from . import draft as d

FIGURE = re.compile(r"[$€£]\s?\d[\d,.]*|\b\d[\d,.]*\s?(?:%|percent\b)|\b\d+x\b|\b\d{1,3}(?:,\d{3})+\b|\b\d{3,}\b", re.I)
LINK = re.compile(r"""\]\(\s*<?([^)\s>]+)|\bhref\s*=\s*["']?([^"'\s>]+)|(https?://[^\s)\]>"'<]+)""", re.I)
SOURCE_TALK = re.compile(r"\b(reddit|subreddit|upvotes?|forum thread|commenters?)\b", re.I)


def _plain(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def run(draft, topic, config):
    """Return [(name, passed, detail)]."""
    blog, meta = draft["blog"], draft["meta"]
    text, term = d.without_markers(blog), _plain(topic["keyword"])
    prose = re.sub(r"\]\([^)]*\)", "]", text)
    low, high = config.get("word_range", [600, 1200])
    results = []

    def check(name, ok, detail=""):
        results.append((name, bool(ok), str(detail)))

    words = len(re.findall(r"\w[\w'’-]*", prose))
    check("length", low <= words <= high, f"{words} words, want {low} to {high}")
    h1 = re.findall(r"^# (.+)$", text, re.M)
    h2 = re.findall(r"^## (.+)$", text, re.M)
    opening = _plain(" ".join(re.sub(r"^#.*$", "", prose, flags=re.M).split()[:100]))
    check("one main heading", len(h1) == 1, f"{len(h1)} found")
    check("search term in main heading", h1 and term in _plain(h1[0]))
    check("search term in first 100 words", term in opening)
    check("search term in a subheading", any(term in _plain(h) for h in h2))
    title, desc = meta.get("meta title", ""), meta.get("meta description", "")
    check("page title length", 0 < len(title) <= 60, f"{len(title)} characters, limit 60")
    check("description length", 0 < len(desc) <= 155, f"{len(desc)} characters, limit 155")

    links = [next(filter(None, m)).rstrip(".,;:!?") for m in LINK.findall(text)]
    allowed = {p["url"] for p in config["pages"]} | {s["url"] for s in topic.get("sources", [])}
    unknown = [u for u in links if u not in allowed]
    own = [u for u in links if u in {p["url"] for p in config["pages"]}]
    check("no invented links", not unknown, ", ".join(dict.fromkeys(unknown)))
    check("no raw HTML", not re.search(r"<[a-z/!]", text, re.I))
    check("links to your own pages", len(set(own)) >= config.get("min_own_links", 2), f"{len(set(own))} found")
    check("questions answered", len(d.faq(blog)) >= 2, f"{len(d.faq(blog))} found")

    # Slides, captions, and search text have no room for markers, so their figures must match a marked claim.
    marked = " ".join(d.claims(blog))
    short = " ".join([title, desc, draft["carousel"], draft["caption"]])
    unmarked = FIGURE.findall(LINK.sub("", d.CLAIM.sub("", blog)))
    unmarked += [f for f in FIGURE.findall(short) if f not in marked]
    check("every figure is marked as a claim", not unmarked, ", ".join(unmarked[:5]))
    check("no mention of where the research came from", not SOURCE_TALK.search(text))
    everything = " ".join([text, title, desc, draft["carousel"], draft["caption"]])
    check("no em dashes", "\u2014" not in everything)
    banned = [b for b in config.get("banned", []) if b.lower() in everything.lower()]
    check("no banned phrases", not banned, ", ".join(banned))
    try:
        count, detail = len(d.slides(draft["carousel"])), ""
    except ValueError as error:
        count, detail = 0, str(error)
    check("carousel has 4 to 10 slides", 4 <= count <= 10, detail or f"{count} found")
    return results


def failures(results):
    return [f"{name} ({detail})" if detail else name for name, ok, detail in results if not ok]
