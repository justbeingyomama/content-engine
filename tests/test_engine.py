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


if __name__ == "__main__":
    unittest.main()
