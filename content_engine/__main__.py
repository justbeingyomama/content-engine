import argparse
import json
import sys
from pathlib import Path

from . import checks, draft, review, writer


def main():
    p = argparse.ArgumentParser(prog="content_engine", description="Write and check blog drafts. Nothing is published.")
    sub = p.add_subparsers(dest="command", required=True)
    for name, text in (("prompt", "print the writing prompt"), ("write", "have Claude write the draft"),
                       ("check", "check a draft you already have")):
        s = sub.add_parser(name, help=text)
        s.add_argument("topic")
        if name == "check":
            s.add_argument("draft")
        s.add_argument("--config", required=True)
        if name != "prompt":
            s.add_argument("--out", default="out")
    a = p.parse_args()
    topic, config = (json.loads(Path(f).read_text(encoding="utf-8")) for f in (a.topic, a.config))

    if a.command == "prompt":
        print(writer.build_prompt(topic, config))
        return
    text = writer.write(topic, config) if a.command == "write" else Path(a.draft).read_text(encoding="utf-8")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.command == "write":
        (out / "draft.md").write_text(text, encoding="utf-8")  # keep the paid-for draft even if a later step fails
    parsed = draft.parse(text)
    results = checks.run(parsed, topic, config)
    failed = checks.failures(results)
    (out / "review.html").write_text(review.page(parsed, results), encoding="utf-8")
    (out / "schema.json").write_text(draft.schema(parsed, config), encoding="utf-8")
    print(f"{len(results) - len(failed)} of {len(results)} checks passed, "
          f"{len(draft.claims(parsed['blog']))} claim(s) to verify -> {out / 'review.html'}")
    for item in failed:
        print("  FAIL", item)
    if not any(f.startswith("carousel") for f in failed):
        (out / "slides.json").write_text(json.dumps(draft.deck(parsed, config), indent=2), encoding="utf-8")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
