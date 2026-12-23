# Content Engine

Turn a topic into a blog draft, a matching carousel, and a review page.

AI drafts are quick to write and slow to trust. This tool checks each draft against fixed rules, highlights every claim a person must verify, and stops there. It never publishes.

This is a generic version of a tool I built for an in-house marketing team. The example business and text are made up.

## What it does

1. Picks a playbook for the post type: how-to, answer, list, cost, comparison, or standard.
2. Builds a writing prompt from your business, your pages, and your research.
3. Runs 16 checks on the draft, such as invented links and figures nobody marked, in the post, the slides, and the caption.
4. Sends failed checks back to Claude once, then keeps the better draft.
5. Writes a review page, search markup, and a slide file for [Carousel Studio](https://github.com/justbeingyomama/carousel-studio).

## Try it

You need Python 3.10 or later. Checking a draft needs no account and no key.

```bash
python3 -m content_engine check examples/topic.json examples/draft.md --config examples/config.json
```

Then open `out/review.html`.

To have Claude write the draft:

```bash
pip install -r requirements-claude.txt
export ANTHROPIC_API_KEY=your-key
python3 -m content_engine write examples/topic.json --config examples/config.json
```

No key? Run `prompt` instead of `write` and paste the result into any AI chat.

## Use it for your business

Edit `examples/config.json` for your business and pages. Edit the files in `playbooks/` to change how posts are written. No code changes are needed.

[Social Signal Engine](https://github.com/justbeingyomama/social-signal-engine) can help you find topics.

## Choices I made

- **Claims stay visible.** Numbers and quotes are highlighted until a person checks them.
- **Links come from a list.** A draft that links anywhere else fails.
- **One retry.** Endless rewriting costs money and rarely helps.

## Limits

- The checks catch broken rules, not weak ideas. A person still has to read the draft.
- The tool cannot tell whether a claim is true.

## Tests

```bash
python3 -m unittest discover -s tests
```
