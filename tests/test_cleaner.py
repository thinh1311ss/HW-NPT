import unittest
from unittest.mock import Mock, patch

from src.cleaner import clean, split_article, words
from src.scraper import scrape


def article(body, article_id=7):
    return {"id": article_id, "title": "Guide", "body": body,
            "html_url": f"https://support.optisigns.com/hc/en-us/articles/{article_id}-Guide"}


class CleanerTests(unittest.TestCase):
    def test_heading_link_code_no_chrome(self):
        source = article("""
            <nav>menu</nav><aside>sidebar</aside><div class="ad">buy</div>
            <h2>Step 1</h2><a href="../guide#start">Go</a>
            <pre><code>if 1 &lt; 2:
    print(1)


done()</code></pre>
            <footer>junk</footer><script>alert(1)</script>
            <p>Was this article helpful?</p>""")
        md = clean(source)
        self.assertTrue(md.startswith("# Guide\nArticle URL: " + source["html_url"]))
        self.assertIn("## Step 1", md)
        self.assertIn("[Go](../guide#start)", md)
        self.assertIn("```\nif 1 < 2:\n    print(1)\n\n\ndone()\n```", md)
        for noise in ("menu", "sidebar", "buy", "junk", "alert", "helpful?"):
            self.assertNotIn(noise, md)

    def test_empty_body_is_rejected(self):
        with self.assertRaises(ValueError):
            clean(article("<nav>menu</nav>"))

    def test_chunk_overlap_keeps_whole_paragraph(self):
        md = clean(article("<p>a b c d</p><p>e f</p><p>g h i j</p>"))
        parts = split_article(md, limit=11, overlap=2)
        self.assertEqual(len(parts), 2)
        self.assertTrue(parts[0].endswith("e f"))
        self.assertTrue(parts[1].endswith("e f\n\ng h i j"))
        for part in parts:
            self.assertIn("Article URL:", part)
            self.assertLessEqual(words(part), 11)

    def test_long_paragraph_and_code_are_bounded(self):
        for tag in ("p", "pre"):
            text = " ".join(f"t{i}" for i in range(1000))
            parts = split_article(clean(article(f"<{tag}>{text}</{tag}>")), overlap=0)
            self.assertGreater(len(parts), 1)
            for part in parts:
                self.assertLessEqual(words(part), 450)
                self.assertEqual(part.count("```"), 2 if tag == "pre" else 0)
            tokens = [word for part in parts for word in part.split() if word.startswith("t")]
            self.assertEqual(tokens, text.split())

    def test_short_document_and_too_small_limit(self):
        md = clean(article("<p>One small paragraph</p>"))
        self.assertEqual(split_article(md), [md.strip()])
        with self.assertRaises(ValueError):
            split_article(md, limit=7, overlap=5)

    @patch("src.scraper.candidates", return_value=[article("only one")])
    def test_stop_when_source_is_incomplete(self, candidates):
        with self.assertRaises(ValueError):
            list(scrape())

    @patch("src.scraper.requests.Session")
    def test_uses_only_the_ordered_list_and_fills_gaps_from_next_page(self, session):
        first, second, third = Mock(), Mock(), Mock()
        first.json.return_value = {
            "articles": [article("first", 900), article("duplicate", 900),
                         dict(article("unfinished", 901), draft=True), article(" ", 902),
                         *[article("ok", i) for i in range(96)]],
            "next_page": "page 2",
        }
        second.json.return_value = {
            "articles": [article("ok", i) for i in range(96, 196)],
            "next_page": "page 3",
        }
        third.json.return_value = {
            "articles": [article("ok", i) for i in range(196, 205)],
            "next_page": "page 4",
        }
        get = session.return_value.__enter__.return_value.get
        get.side_effect = [first, second, third]

        rows = list(scrape())
        self.assertEqual([row["id"] for row in rows], [900, *range(199)])
        self.assertEqual(rows[0]["body"], "first")
        self.assertEqual(get.call_count, 3)
        for page, call in enumerate(get.call_args_list, 1):
            self.assertTrue(call.args[0].endswith("/en-us/articles.json"))
            self.assertEqual(call.kwargs["params"], {
                "page": page, "per_page": 100, "sort_by": "updated_at", "sort_order": "desc",
            })
