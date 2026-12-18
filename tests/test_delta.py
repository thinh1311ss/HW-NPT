import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from main import main, prepare
from src.config import QUESTION, STORE_NAME, SYSTEM_PROMPT
from src.delta import chunk_files, group_documents, plan
from src.vector_store import find_store, sync


def document(name, status="completed"):
    return SimpleNamespace(attributes={"chunk_name": name}, id="file-" + name, status=status)


class DeltaTests(unittest.TestCase):
    def setUp(self):
        self.output = self.enterContext(redirect_stdout(StringIO()))

    @patch("main.scrape")
    def test_saved_articles_do_not_refetch_or_change(self, scrape):
        with TemporaryDirectory() as folder, patch("main.DATA", Path(folder)), patch("main.ARTICLE_COUNT", 1):
            with self.assertRaises(ValueError):
                prepare(from_local=True)
            article = Path(folder) / "articles" / "9.md"
            original = "# Guide\nArticle URL: https://support.optisigns.com/9\n\nStep one.\n"
            article.write_text(original)
            self.assertEqual(prepare(from_local=True), {9: chunk_files(9, [original.strip()])})
            self.assertEqual(article.read_text(), original)
            scrape.assert_not_called()

    def test_classification(self):
        files = chunk_files(1, ["a", "b"])
        previous = list(map(document, files))
        self.assertEqual(plan(files, []), ("added", files, []))
        self.assertEqual(plan(files, previous), ("skipped", {}, []))
        changed = chunk_files(1, ["a", "c"])
        self.assertEqual(plan(changed, previous), ("updated", changed, previous))

    def test_resume_missing_failed_and_duplicate(self):
        files = chunk_files(1, ["a", "b", "c"])
        a, b, c = files
        good, duplicate, failed = document(a), document(a), document(b, "failed")
        action, missing, obsolete = plan(files, [good, duplicate, failed])
        self.assertEqual((action, missing), ("updated", {b: "b", c: "c"}))
        self.assertEqual(obsolete, [duplicate, failed])
        self.assertFalse(group_documents([document("notes.md")]))

    @patch("src.vector_store.upload")
    def test_safely_replace_after_upload(self, upload):
        client, store = Mock(), SimpleNamespace(id="vs_test")
        docs = client.vector_stores.files
        old = document(next(iter(chunk_files(1, ["old"]))))
        docs.list.return_value = [old, document("manual.md")]
        articles = {1: chunk_files(1, ["new", "more"])}
        upload.side_effect = [None, RuntimeError("interrupted")]
        with self.assertRaises(RuntimeError):
            sync(client, store, articles)
        docs.delete.assert_not_called()
        self.assertIn("incomplete=1", self.output.getvalue())
        upload.side_effect = None
        sync(client, store, articles)
        docs.delete.assert_called_once_with(old.id, vector_store_id=store.id)

    def test_skip_without_writes(self):
        client, store = Mock(), SimpleNamespace(id="vs_test")
        files = chunk_files(2, ["existing"])
        client.vector_stores.files.list.return_value = list(map(document, files))
        stats = sync(client, store, {2: files})
        self.assertEqual(stats["skipped"], 1)
        client.vector_stores.files.upload_and_poll.assert_not_called()
        client.vector_stores.files.delete.assert_not_called()

    def test_first_upload_and_repeat_with_remote_state(self):
        client, store = Mock(), SimpleNamespace(id="vs_test")
        docs = client.vector_stores.files
        files = chunk_files(8, ["part one", "part two"])
        remote = {}

        def accept(vector_store_id, file, attributes, chunking_strategy, max_wait_seconds):
            self.assertEqual(vector_store_id, store.id)
            name, data, mime = file
            self.assertEqual(mime, "text/markdown")
            self.assertEqual(data.decode(), files[name])
            self.assertEqual(attributes["chunk_name"], name)
            self.assertEqual(chunking_strategy["static"]["chunk_overlap_tokens"], 0)
            doc = document(name)
            remote[doc.id] = doc
            return doc

        docs.upload_and_poll.side_effect = accept
        docs.list.side_effect = lambda **kwargs: list(remote.values())
        first = sync(client, store, {8: files})
        second = sync(client, store, {8: files})
        self.assertEqual((first["added"], first["chunks"]), (1, 2))
        self.assertEqual((second["skipped"], second["chunks"]), (1, 0))
        self.assertEqual(docs.upload_and_poll.call_count, 2)
        docs.delete.assert_not_called()

    def test_store_lookup_cannot_create_during_question(self):
        client = Mock()
        client.vector_stores.list.return_value = []
        with self.assertRaises(ValueError):
            find_store(client, create=False)
        client.vector_stores.create.assert_not_called()

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test", "VECTOR_STORE_ID": ""})
    @patch("main.prepare")
    @patch("main.OpenAI")
    def test_ask_uses_existing_store_without_sync(self, factory, prepare):
        client = factory.return_value.__enter__.return_value
        store = SimpleNamespace(id="vs_test", name=STORE_NAME)
        client.responses.create.return_value = SimpleNamespace(status="completed", output_text="Answer")
        client.vector_stores.list.return_value = [store]
        for args, expected in [([], QUESTION), (["How do I restore a playlist?"], "How do I restore a playlist?")]:
            with patch("sys.argv", ["main.py", "--ask", *args]):
                main()
            request = client.responses.create.call_args.kwargs
            self.assertEqual(request["input"], expected)
            self.assertEqual(request["instructions"], SYSTEM_PROMPT)
            tool = request["tools"][0]
            self.assertEqual(tool["type"], "file_search")
            self.assertEqual(request["model"], "gpt-6-luna")
            self.assertEqual(tool["vector_store_ids"], [store.id])
        prepare.assert_not_called()
        client.vector_stores.create.assert_not_called()
        client.vector_stores.files.upload_and_poll.assert_not_called()

    def test_empty_question_never_starts_a_sync(self):
        with patch("sys.argv", ["main.py", "--ask", "  "]), redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as error:
                main()
        self.assertEqual(error.exception.code, 2)

    def test_pending_file_is_polled_before_deciding_to_upload(self):
        client, store = Mock(), SimpleNamespace(id="vs_test")
        docs = client.vector_stores.files
        files = chunk_files(3, ["guide"])
        name = next(iter(files))
        docs.list.return_value = [document(name, "in_progress"), SimpleNamespace(attributes=None)]
        docs.poll.return_value = document(name)
        stats = sync(client, store, {3: files})
        self.assertEqual(stats["skipped"], 1)
        docs.upload_and_poll.assert_not_called()
        docs.delete.assert_not_called()

    def test_failed_index_does_not_count_as_embedded(self):
        client, store = Mock(), SimpleNamespace(id="vs_test")
        docs = client.vector_stores.files
        docs.list.return_value = []
        docs.upload_and_poll.return_value = document("bad.md", "failed")
        with self.assertRaisesRegex(RuntimeError, "failed"):
            sync(client, store, {4: chunk_files(4, ["bad"])})
        self.assertIn("chunks_embedded=0", self.output.getvalue())

    def test_lookup_ambiguous_store(self):
        client = Mock()
        client.vector_stores.list.return_value = [
            SimpleNamespace(name=STORE_NAME, id="vs_first"),
            SimpleNamespace(name=STORE_NAME, id="vs_second"),
        ]
        with self.assertRaisesRegex(ValueError, "VECTOR_STORE_ID"):
            find_store(client)
        client.vector_stores.create.assert_not_called()
