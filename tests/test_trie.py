"""Unit tests for Trie (kmom10) rewritten to unittest (no pytest dependency)."""
# pylint: disable=wrong-import-position, import-error

import os
import sys
import unittest
import tempfile
from pathlib import Path

# Make 'src' importable when dbwebb/pylint runs from the repo root.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.trie import Trie  # noqa: E402
from src.errors import SearchMiss  # noqa: E402


class TestTrie(unittest.TestCase):
    """Enhetstester för Trie (kmom10).""" 
    def test_add_and_search_found(self):
        """Add a few words, then search them; size should match."""
        t = Trie()
        for w in ["hej", "hel", "hett"]:
            t.add_word(w)
        t.search("hej")
        t.search("hel")
        t.search("hett")
        self.assertEqual(t.size(), 3)

    def test_search_missing_raises(self):
        """Searching a non-complete word or a wrong word raises SearchMiss."""
        t = Trie()
        t.add_word("hej")
        with self.assertRaises(SearchMiss):
            t.search("he")
        with self.assertRaises(SearchMiss):
            t.search("hejdå")

    def test_remove_word_and_pruning_keeps_shared(self):
        """Removing a word should prune unused nodes but keep shared prefixes."""
        t = Trie()
        for w in ["hej", "heja", "hel"]:
            t.add_word(w)
        self.assertEqual(t.size(), 3)

        t.remove_word("heja")
        self.assertEqual(t.size(), 2)
        with self.assertRaises(SearchMiss):
            t.search("heja")

        t.search("hej")
        t.search("hel")

    def test_prefix_search_basic_and_nonexistent(self):
        """Prefix search returns matches; empty list for unknown/empty prefix."""
        t = Trie()
        for w in ["hej", "heja", "hel", "hett", "hallå"]:
            t.add_word(w)

        hits = sorted(t.prefix_search("he"))
        self.assertEqual(hits, ["hej", "heja", "hel", "hett"])
        self.assertEqual(t.prefix_search("xyz"), [])
        self.assertEqual(t.prefix_search(""), [])

    def test_case_insensitive_behavior(self):
        """Adding same word with different cases should not duplicate."""
        t = Trie()
        t.add_word("HeJ")
        t.add_word("hej")
        t.add_word("HEJ")
        self.assertEqual(t.size(), 1)
        # Should be searchable regardless of case
        t.search("hej")
        t.search("HEJ")
        t.search("HeJ")

    def test_all_words_are_sorted(self):
        """all_words should return words in alphabetical order."""
        t = Trie()
        for w in ["beta", "alfa", "Alfa", "delta", "gamma"]:
            t.add_word(w)
        words = t.all_words()
        self.assertEqual(words, sorted(words))
        self.assertIn("alfa", words)
        self.assertIn("beta", words)

    def test_create_from_file_ignores_dupes_and_blank_lines(self):
        """create_from_file should ignore blank lines and duplicates."""
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "words.txt"
            p.write_text("apa\n\näpple\n apa \nanka\näpple\n", encoding="utf-8")
            t = Trie.create_from_file(str(p))
            self.assertEqual(t.size(), 3)
            for w in ["apa", "äpple", "anka"]:
                t.search(w)

    def test_remove_missing_raises(self):
        """Removing a word that does not exist should raise SearchMiss."""
        t = Trie()
        t.add_word("hej")
        with self.assertRaises(SearchMiss):
            t.remove_word("hejda")


if __name__ == "__main__":
    unittest.main()
