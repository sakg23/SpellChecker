"""Trie node: holds char, children and is_end flag."""
from __future__ import annotations

class Node:
    """
    Trie node: holds char, children and is_end flag.
    """
    __slots__ = ("char", "children", "is_end")

    def __init__(self, char: str):
        self.char: str = char
        self.children: dict[str, Node] = {}
        self.is_end: bool = False

    def __repr__(self) -> str:
        return f"Node({self.char!r}, end={self.is_end}, kids={list(self.children)})"
