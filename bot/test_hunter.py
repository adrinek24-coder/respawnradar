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

    @patch("hunter.httpx.get")
    def test_publisher_page(self, get):
        body = " ".join(f"Section {i} covers controller options" for i in range(30))
        topic = replace(self.topic, title="Sable controller options", summary=body)
        def matches(markup, status=200):
            get.return_value = hunter.httpx.Response(status, text=markup,
                headers={"Content-Type": "text/html; charset=utf-8"},
                request=hunter.httpx.Request("GET", topic.url))
            return hunter.checked_page(topic)

        page = f"<h1>Sable controller options</h1><p>{body}</p>"
        self.assertEqual(matches(page), (topic.title, body))
        self.assertIsNone(matches(page, 302))
        self.assertIsNone(matches(page.replace("Sable", "Proton VPN")))
        self.assertIsNone(matches(page.replace(body, "Different controller guide " * 100)))
        self.assertIsNone(matches('<link rel="canonical" href="/other/">' + page))
        self.assertIsNone(matches(f"<h1>{topic.title}</h1><aside><p>{body}</p></aside>"))
        get.side_effect = hunter.httpx.TimeoutException("timeout")
        self.assertIsNone(hunter.checked_page(topic))

    def test_wrong_product_and_allegations(self):
        article = hunter.Article(title="SteelSeries headset Black Friday deals",
            description="Price check", tags=["Hardware"], affiliateQuery="SteelSeries",
            faq=[{"q":"Question", "a":"Answer"}], body="SteelSeries headset. " * 20)
        vpn = replace(self.topic, title="Black Friday deals on Proton VPN",
                      summary="Black Friday gaming deals. " * 30)
        self.assertFalse(hunter.same_subject(vpn, article))
        headset = replace(vpn, title=article.title)
        self.assertTrue(hunter.same_subject(headset, article))
        self.assertFalse(hunter.same_subject(headset, article.model_copy(update={"body":"Proton VPN " * 25})))
        self.assertFalse(hunter.same_subject(headset, article.model_copy(update={"description":"Developer arrested"})))

    @patch("hunter.checked_page", return_value=None)
    def test_page_rejected_before_generation(self, check):
        client = Mock()
        with patch.object(hunter, "fetch_topics", return_value=[self.topic]):
            hunter.run(client, "test", 1)
        check.assert_called_once()
        client.models.generate_content.assert_not_called()

    @patch("hunter.checked_page", return_value=("Example", "Example evidence. " * 22))
    def test_review_only(self, check):
        client = Mock()
        response = client.models.generate_content.return_value
        response.text = '{"category":"game","en":null}'
        with patch.object(hunter, "fetch_topics", return_value=[self.topic]):
            hunter.run(client, "test", 1)
            self.assertFalse(list(hunter.DRAFTS.glob("*.md")))
            article = hunter.Article(title="Example", description="Details", tags=["Test"],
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
        article = hunter.Article(title="Example", description="Details", tags=["Test"],
            affiliateQuery="Example", faq=[{"q":"Question", "a":"Answer"}], body="Example. " * 30)
        client = Mock()
        for quotes in [[], [["False quote"]] * 6]:
            client.models.generate_content.return_value.text = hunter.Verdict(
                supported=True, evidence=quotes).model_dump_json()
            self.assertIsNone(hunter.verify(client, "test", self.topic, article, self.topic.summary))

        client.models.generate_content.return_value.text = hunter.Verdict(
            supported=True, evidence=[["Example evidence"]] * 6).model_dump_json()
        self.assertIsNone(hunter.verify(client, "test", self.topic, article, "Different live article"))
        article.title = "Example $100"
        self.assertIsNone(hunter.verify(client, "test", self.topic, article, self.topic.summary))
        self.assertEqual(client.models.generate_content.call_count, 3)

    @patch("hunter.httpx.get")
    def test_launch_conflict(self, get):
        self.topic = replace(self.topic, title="GTA 6", summary="GTA 6 unreleased " * 22)
        get.return_value.text = '<meta property="og:description" content="Grand Theft Auto VI is now available worldwide">'
        article = hunter.Article(title="GTA 6 unreleased", description="Details", tags=["Test"],
            affiliateQuery="Example", faq=[{"q":"Question", "a":"Answer"}], body="GTA 6. " * 30)
        client = Mock()
        self.assertIsNone(hunter.verify(client, "test", self.topic, article, self.topic.summary))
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
