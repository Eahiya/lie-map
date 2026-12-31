"""Relevance and stance from a headline. Rules over transparent signals; thresholds are the only tuned part.

`repeats` is never assigned here. In development the model was right in only 3 of the 12 cases where it said so, and
a wrong one accuses a publisher. Such headlines come back as `unclear` with `needs_review`, for a person to decide.
"""
import re
from dataclasses import dataclass

from packages.analysis.cues import debunk_cue

ATTRIBUTION = re.compile(
    r"[?؟？]|rumou?r|report(?:s|ed|edly)?\b(?!\s*:)|alleg|claim|viral|social media|tweet|twitter|photo|image|according to|"
    r"сообщ|соцсет|слух|фото|снимк|вирус\w*\s+(?:фото|видео)|повідом|мреж|"
    r"imag[eé]n|imagem|redes|viral|rumor|segundo|según|foto|bild|berichte|gerücht|rumeur|r[ée]seaux|immagin|social|"
    r"φωτογραφ|εικόν|φήμ|zdjęci|obraz|slika|fotk|fotó|híresztel|görsel|fotoğraf|iddia|söylenti|"
    r"صور|تداول|شائع|عکس|خبر|حقيقة|तस्वीर|दावा|ছবি|"
    r"传|傳|网传|图|圖|报道|報道|推特|画像|写真|ツイート|拡散|噂|사진|소문|이미지|트윗", re.IGNORECASE)


@dataclass(frozen=True)
class Signals:
    """Model outputs in [0, 1] for one headline against one claim."""
    similarity: float
    claim_entail: float
    claim_contradict: float
    false_entail: float
    about_entail: float


@dataclass(frozen=True)
class Thresholds:
    relevant: float = 0.5
    debunk: float = 0.3
    contradict: float = 0.9
    min_similarity: float = 0.76


@dataclass(frozen=True)
class Verdict:
    relevance: str  # relevant | unrelated | unclear
    stance: str
    confidence: float
    basis: str
    needs_review: bool = False


def classify(text: str, s: Signals, t: Thresholds) -> Verdict:
    cue = debunk_cue(text)
    mentions = max(s.about_entail, s.claim_entail, s.false_entail)
    if s.similarity < t.min_similarity:
        return Verdict("unrelated", "unrelated", round(1 - mentions, 2), "model: does not mention the claim")
    if cue:
        # Two independent signals agreeing are worth more than the word alone.
        return Verdict("relevant", "questions-or-debunks", 0.95 if s.false_entail >= t.debunk else 0.8,
                       f"word: {cue.lower()}")
    if s.false_entail >= t.debunk and s.false_entail > s.claim_entail:
        return Verdict("relevant", "questions-or-debunks", round(s.false_entail, 2), "model: says the claim is false")
    if mentions < t.relevant and s.claim_contradict >= t.contradict:
        # "No chip in the note" lands here, but so does unrelated business news, so this alone proves nothing.
        return Verdict("unclear", "unclear", round(s.claim_contradict, 2), "model: may contradict the claim")
    if mentions < t.relevant:
        return Verdict("unrelated", "unrelated", round(1 - mentions, 2), "model: does not mention the claim")
    if ATTRIBUTION.search(text):
        return Verdict("relevant", "reports-neutrally", 0.6, "attributed or asked, no verdict",
                       s.claim_entail >= 0.9)
    return Verdict("relevant", "unclear", round(s.claim_entail, 2), "may repeat the claim, not reviewed", True)
