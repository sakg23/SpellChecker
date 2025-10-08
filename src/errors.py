"""Custom exceptions for the spellchecker."""
class SearchMiss(Exception):
    """Raised when a word (or required node) is missing in the Trie."""
