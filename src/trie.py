"""Trie data structure for the spellchecker (case-insensitive)."""
from __future__ import annotations

from src.node import Node
from src.errors import SearchMiss

class Trie:
    """
    Case-insensitive Trie utan att lagra färdiga ordlistor internt.
    Orden byggs alltid upp via noderna.
    """
    def __init__(self):
        self.root = Node("")           # tom rot
        self._word_count = 0           # antal ord (noder med is_end=True)

    # ---- Fabrik ----
    @classmethod
    def create_from_file(cls, path: str | None = None) -> "Trie":
        """
        Skapar en Trie och fyller den med ord från filen.
        Om path inte anges används 'dictionary.txt' (som dbwebb-examiner förväntar).
        Tomma rader ignoreras. Case-insensitive.
        """
        if path is None:
            path = "dictionary.txt"

        t = cls()
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    w = line.strip()
                    if w:
                        t.add_word(w)
        except FileNotFoundError:
            # Ingen fil? Returnera bara tom Trie
            pass

        return t

    # ---- Publika API:t ----
    def add_word(self, word: str) -> None:
        """Lägg till ordet. Skapar noder efter behov."""
        w = (word or "").strip().lower()
        if not w:
            return
        node = self.root
        for ch in w:
            if ch not in node.children:
                node.children[ch] = Node(ch)
            node = node.children[ch]
        if not node.is_end:
            node.is_end = True
            self._word_count += 1

    def search(self, word: str) -> None:
        """
        Kolla om ordet finns. Lyfter SearchMiss om det inte finns.
        Returnerar None vid träff (vi använder bara signal/Exception i appen).
        """
        w = (word or "").strip().lower()
        if not w:
            raise SearchMiss(word)
        node = self.root
        for ch in w:
            node = node.children.get(ch)
            if node is None:
                raise SearchMiss(word)
        if not node.is_end:
            raise SearchMiss(word)

    def remove_word(self, word: str) -> None:
        """
        Ta bort ordet. Om noderna inte används av andra ord så rensas de bort.
        Lyfter SearchMiss om ordet inte finns.
        """
        w = (word or "").strip().lower()
        if not w:
            raise SearchMiss(word)

        def _remove(n: Node, i: int) -> bool:
            # returnerar True om den här noden ska tas bort uppåt (inga barn & inte end)
            if i == len(w):
                if not n.is_end:
                    raise SearchMiss(word)
                n.is_end = False
                self._word_count -= 1
                return len(n.children) == 0
            ch = w[i]
            child = n.children.get(ch)
            if child is None:
                raise SearchMiss(word)
            should_delete_child = _remove(child, i + 1)
            if should_delete_child:
                del n.children[ch]
            return (not n.is_end) and (len(n.children) == 0)

        _remove(self.root, 0)

    def size(self) -> int:
        """Antal ord i Trien."""
        return self._word_count

    def all_words(self) -> list[str]:
        """
        Returnera alla ord i bokstavsordning (via traversal).
        Inga interna listor över ord lagras – vi bygger ord via vägen i trädet.
        """
        out: list[str] = []

        def dfs(n: Node, path: list[str]) -> None:
            if n.is_end:
                out.append("".join(path))
            # Iterera över barn i bokstavsordning för stabil output
            for ch in sorted(n.children.keys()):
                path.append(ch)
                dfs(n.children[ch], path)
                path.pop()

        dfs(self.root, [])
        return out

    def prefix_search(self, prefix: str) -> list[str]:
        """
        Returnera alla ord som börjar med 'prefix'.
        Måste jobba via noderna – inte via .startswith på strängar.
        """
        p = (prefix or "").strip().lower()
        if p == "":
            return []

        # 1) Gå ner till noden som matchar prefixet
        node = self.root
        for ch in p:
            node = node.children.get(ch)
            if node is None:
                return []

        # 2) Traversera därifrån och bygg ord
        hits: list[str] = []

        def dfs(n: Node, path: list[str]) -> None:
            if n.is_end:
                hits.append(p + "".join(path))
            for ch in sorted(n.children.keys()):
                path.append(ch)
                dfs(n.children[ch], path)
                path.pop()

        dfs(node, [])
        return hits

    # --- Små Python-helpers (frivilligt) ---
    def __len__(self) -> int:
        """Gör len(trie) möjligt."""
        return self.size()

    def __contains__(self, word: str) -> bool:
        """Gör 'if word in trie:' möjligt."""
        try:
            self.search(word)
            return True
        except SearchMiss:
            return False

    def __iter__(self):
        """Iterera över alla ord i bokstavsordning: for w in trie."""
        # Traverserar noderna (ingen intern ordlista skapas)
        def dfs(n, path):
            if n.is_end:
                yield "".join(path)
            for ch in sorted(n.children.keys()):
                path.append(ch)
                yield from dfs(n.children[ch], path)
                path.pop()
        yield from dfs(self.root, [])
