"""Checks that what the model says is actually in the resume."""

import re

_WORD = re.compile(r"[a-z0-9+#.]+")
_STOP = {
    "the", "and", "for", "with", "using", "used", "from", "into", "that", "this", "was", "were", "are",
    "has", "have", "had", "our", "their", "its", "his", "her", "a", "an", "of", "to", "in", "on", "at",
    "by", "as", "or", "is", "be", "it", "we", "i", "my",
}


def norm(text: str) -> str:
    text = text.lower().replace("’", "'").replace("–", "-").replace("—", "-")
    text = re.sub(r"[•▪●◦·\*]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def tokens(text: str) -> list[str]:
    return [t.strip(".") for t in _WORD.findall(norm(text)) if t.strip(".")]


class ResumeIndex:
    """Normalised resume text plus a token set, for fast support checks."""

    def __init__(self, text: str):
        self.text = norm(text)
        self.squashed = re.sub(r"[^a-z0-9+#]", "", self.text)
        self.vocab = set(tokens(text))

    def contains(self, phrase: str) -> bool:
        p = norm(phrase)
        if not p:
            return False
        if p in self.text:
            return True
        squashed = re.sub(r"[^a-z0-9+#]", "", p)
        return len(squashed) >= 4 and squashed in self.squashed

    def supports(self, snippet: str, threshold: float = 0.8) -> bool:
        """True if the snippet is quoted from the resume, or nearly all its content words are in it."""
        if not snippet or not snippet.strip():
            return False
        if self.contains(snippet):
            return True
        words = [w for w in tokens(snippet) if w not in _STOP and len(w) > 1]
        if len(words) < 3:
            return False
        hits = sum(1 for w in words if w in self.vocab)
        return hits / len(words) >= threshold


def clean_str(value, max_len: int = 600) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()[:max_len]


def clean_list(value, max_items: int = 10, max_len: int = 300) -> list[str]:
    if not isinstance(value, list):
        return []
    out, seen = [], set()
    for item in value:
        s = clean_str(item, max_len)
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
        if len(out) >= max_items:
            break
    return out
