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
        self.topic = hunter.Topic("Example", "Publisher", "https://example.org/a",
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
            response.text = hunter.Edition(category="game", en=article).model_dump_json()
            hunter.run(client, "test", 1)
            hunter.run(client, "test", 1)
        self.assertEqual(client.models.generate_content.call_count, 2)
        draft, = hunter.DRAFTS.glob("*.md")
        self.assertIn(self.topic.url, draft.read_text())
        self.assertIn('REVIEW_REQUIRED', draft.with_suffix('.json').read_text())
        self.assertFalse(hunter.POSTS.exists() or hunter.STATE.exists())
