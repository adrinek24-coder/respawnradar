import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch, Mock
from dataclasses import replace
import hunter


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        env = patch.multiple(hunter, DRAFTS=root/'drafts', POSTS=root/'posts', STATE=root/'state')
        env.start()
        self.addCleanup(env.stop)
        self.topic = hunter.Topic("Example", "Xbox Wire", "https://news.xbox.com/en-us/2026/12/31/example/",
                                  "gta-6-vehicle-guide", "Example evidence. " * 22)

    def test_duplicates_and_thin_input(self):
        self.assertEqual(hunter.candidates_for_review([
            replace(self.topic, summary="Short"), self.topic,
            replace(self.topic, slug="vehicle-guide-gta-6", url="https://example.org/b"),
            replace(self.topic, slug="different"),
        ]), [self.topic])

    def test_review_only(self):
        client = Mock()
        response = client.models.generate_content.return_value
        response.text = '{"category":"game","en":null}'
        with patch.object(hunter, "fetch_topics", return_value=[self.topic]):
            hunter.run(client, "test", 1)
            self.assertFalse(list(hunter.DRAFTS.glob("*.md")))
            article = hunter.Article(title="Title", description="Details", tags=["Test"],
                affiliateQuery="Example", faq=[{"q":"Question", "a":"Answer"}], body="Example. " * 30)
            client.models.generate_content.side_effect = [
                Mock(text=hunter.Edition(category="game", en=article).model_dump_json()),
                Mock(text=hunter.Verdict(supported=True, evidence=[["Example evidence"]] * 6).model_dump_json()),
            ]
            hunter.run(client, "test", 1)
            hunter.run(client, "test", 1)
        self.assertEqual(client.models.generate_content.call_count, 3)
        draft, = hunter.DRAFTS.glob("*.md")
        self.assertIn(self.topic.url, draft.read_text())
        self.assertIn('REVIEW_REQUIRED', draft.with_suffix('.json').read_text())
        self.assertFalse(hunter.POSTS.exists() or hunter.STATE.exists())

    def test_source_age_and_origin(self):
        import time
        now = time.time()
        item = dict(title="Game", link=self.topic.url, published_parsed=time.gmtime(now),
                    content=[{"value": "Official details. " * 60}])
        self.assertIsNotNone(hunter.from_entry("Xbox Wire", item, now))
        self.assertIsNone(hunter.from_entry("Xbox Wire", item, now + 15*86400))
        self.assertIsNone(hunter.from_entry("Xbox Wire", dict(item, content=[]), now))
        for url in ["https://news.xbox.com.fake.org/en-us/", "http://news.xbox.com/en-us/"]:
            self.assertFalse(hunter.trusted("Xbox Wire", url))

    def test_missing_fabricated_and_numeric_evidence(self):
        article = hunter.Article(title="Reward", description="Details", tags=["Test"],
            affiliateQuery="Example", faq=[{"q":"Question", "a":"Answer"}], body="Example. " * 30)
        client = Mock()
        for quotes in [[], [["False quote"]] * 6]:
            client.models.generate_content.return_value.text = hunter.Verdict(
                supported=True, evidence=quotes).model_dump_json()
            self.assertIsNone(hunter.verify(client, "test", self.topic, article))

        article.title = "Reward $100"
        self.assertIsNone(hunter.verify(client, "test", self.topic, article))
        self.assertEqual(client.models.generate_content.call_count, 2)

    @patch("hunter.httpx.get")
    def test_launch_conflict(self, get):
        self.topic = replace(self.topic, title="GTA 6")
        get.return_value.text = '<meta property="og:description" content="Grand Theft Auto VI is now available worldwide">'
        article = hunter.Article(title="GTA 6 is unreleased", description="Details", tags=["Test"],
            affiliateQuery="Example", faq=[{"q":"Question", "a":"Answer"}], body="Example. " * 30)
        client = Mock()
        self.assertIsNone(hunter.verify(client, "test", self.topic, article))
        get.assert_called_once()
        client.models.generate_content.assert_not_called()

    def test_publisher_routes(self):
        import time
        paths = {
            "PlatinumGames": "/official-blog/article/14112",
            "Factorio": "/blog/post/fff-449",
            "Stardew Valley": "/galaxy-sword-replica-now-available-from-fire-steel/",
        }
        now = time.time()
        for source, path in paths.items():
            origin = "https://" + hunter.urlsplit(hunter.FEEDS[source][0]).netloc
            entry = dict(link=origin + path, title="Update", content=[{"value": "Details " * 120}])
            key = "updated_parsed" if source == "Factorio" else "published_parsed"
            entry[key] = time.gmtime(now)
            with self.subTest(source=source):
                self.assertIsNotNone(hunter.from_entry(source, entry, now))
                self.assertFalse(hunter.trusted(source, origin + "/comments/test/"))
                self.assertFalse(hunter.trusted(source, origin + path + "?redirect=other"))
                self.assertIsNone(hunter.from_entry(source, entry, now + 16*86400))
