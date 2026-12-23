import json
import unittest
from pathlib import Path

from content_engine import checks, draft, review, writer

EX = Path(__file__).resolve().parent.parent / "examples"
CONFIG = json.loads((EX / "config.json").read_text())
TOPIC = json.loads((EX / "topic.json").read_text())
GOOD = (EX / "draft.md").read_text()


def failed(text):
    return checks.failures(checks.run(draft.parse(text), TOPIC, CONFIG))


class Checks(unittest.TestCase):
    def test_example_passes(self):
        self.assertEqual(failed(GOOD), [])

    def test_each_problem_is_caught(self):
        cases = {
            "invented links": GOOD.replace("(/reminders)", "(/made-up)"),
            "figure": GOOD.replace("[CLAIM: 20% of the session price]", "20% of the session price"),
            "em dashes": GOOD.replace("They forgot, or", "They forgot \u2014 or"),
            "banned": GOOD.replace("better than", "a game changer over"),
            "research came from": GOOD.replace("Most clients", "Reddit says most clients"),
            "main heading": GOOD.replace("# How to Reduce No-Shows at", "# Fill Every Slot at"),
            "carousel": GOOD.replace("Empty slots cost you twice |", "Empty slots cost you twice"),
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.assertNotEqual(text, GOOD)
                self.assertTrue(any(name in f for f in failed(text)), failed(text))

    def test_missing_section_is_an_error(self):
        with self.assertRaises(ValueError):
            draft.parse(GOOD.split("===CAROUSEL===")[0])


class Output(unittest.TestCase):
    def test_schema_matches_the_page(self):
        graph = json.loads(draft.schema(draft.parse(GOOD), CONFIG))["@graph"]
        self.assertEqual(len(graph[1]["mainEntity"]), 2)
        self.assertNotIn("CLAIM", json.dumps(graph))

    def test_review_page_escapes_html_and_marks_claims(self):
        text = GOOD.replace("They forgot, or", "<script>alert(1)</script> They forgot, or")
        parsed = draft.parse(text)
        page = review.page(parsed, checks.run(parsed, TOPIC, CONFIG))
        self.assertNotIn("<script>", page)
        self.assertIn("<mark>20% of the session price</mark>", page)

    def test_deck_ends_with_the_site(self):
        deck = draft.deck(draft.parse(GOOD), CONFIG)
        self.assertEqual((len(deck["slides"]), deck["slides"][-1]["url"]), (5, "example.com"))


class Writer(unittest.TestCase):
    def test_picks_the_post_type(self):
        for title, want in (("How to pack", "how-to"), ("A vs B", "comparison"), ("5 mistakes", "list"),
                            ("What is a deposit", "answer"), ("Studio pricing", "cost"), ("Studio life", "standard")):
            self.assertEqual(writer.post_type({"title": title, "keyword": ""}), want)

    def test_failed_checks_go_back_once(self):
        bad, prompts = GOOD.replace("(/reminders)", "(/made-up)"), []
        replies = iter([bad, GOOD])

        def ask(prompt):
            prompts.append(prompt)
            return next(replies)
        self.assertEqual(writer.write(TOPIC, CONFIG, ask), GOOD)
        self.assertIn("/made-up", prompts[1])

    def test_keeps_the_better_draft(self):
        bad = GOOD.replace("(/reminders)", "(/made-up)")
        worse = bad.replace("They forgot, or", "They forgot \u2014 or")
        replies = iter([bad, worse])
        self.assertEqual(writer.write(TOPIC, CONFIG, lambda _: next(replies)), bad)


class Audit(unittest.TestCase):
    """Problems found by trying to fool the checks."""

    def test_every_kind_of_link_is_checked(self):
        for link in ("https://bad.example/x", '[a](/made-up "title")', '<a href="https://bad.example">a</a>'):
            with self.subTest(link):
                self.assertTrue(any("invented" in f for f in failed(GOOD.replace("They forgot, or", link + " They forgot, or"))))

    def test_figures_outside_the_post_are_checked(self):
        for old, new in (("You lose the hour and the client.", "You lose 45% of income."), ("simply forgot", "forgot 45% of the time"),
                         ("They forgot, or", "We asked 500 clients. They forgot, or")):
            with self.subTest(new):
                self.assertTrue(any("figure" in f for f in failed(GOOD.replace(old, new))))
        self.assertEqual(failed(GOOD.replace("Say how the deposit helps the client.", "Start with 20% of the price.")), [])

    def test_markup_cannot_close_a_script_tag(self):
        text = GOOD.replace("Send one the day before.", "</script>Send one the day before.")
        self.assertNotIn("</script>", draft.schema(draft.parse(text), CONFIG))

    def test_brackets_inside_a_claim(self):
        self.assertEqual(draft.without_markers("[CLAIM: see [this] now]"), "see [this] now")

    def test_a_bad_second_reply_does_not_lose_the_first_draft(self):
        bad = GOOD.replace("(/reminders)", "(/made-up)")
        replies = iter([bad, "garbage"])
        self.assertEqual(writer.write(TOPIC, CONFIG, lambda _: next(replies)), bad)


if __name__ == "__main__":
    unittest.main()
