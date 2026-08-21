from __future__ import annotations

from io import BytesIO
import hashlib
import math
import re
from collections import Counter

import fitz
import numpy as np
import pytesseract
from PIL import Image, ImageFilter, ImageOps
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .security import redact_sensitive

STOPWORDS = {
    "a","an","the","and","or","but","if","then","than","so","because","as","of","to","in","on","for","from","by","with","at","is","are","was","were","be","been","being","it","this","that","these","those","i","we","you","he","she","they","them","their","our","your","his","her","its","not","no","do","does","did","can","could","will","would","should","may","might","must","have","has","had","having","about","into","over","under","after","before","during","through","also","very","more","most","some","any","all","each","other","such","there","here","which","who","what","when","where","why","how"
}

LENGTH_MAP = {"Short": 0.15, "Medium": 0.28, "Long": 0.43}
ALLOWED = {"pdf", "png", "jpg", "jpeg", "webp", "tif", "tiff"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _ocr_image(image: Image.Image) -> str:
    image = ImageOps.exif_transpose(image).convert("L")
    if image.width < 1800:
        scale = 1800 / image.width
        image = image.resize((int(image.width * scale), int(image.height * scale)))
    image = ImageOps.autocontrast(image).filter(ImageFilter.SHARPEN)
    return pytesseract.image_to_string(image, config="--psm 3").strip()


def extract(data: bytes, filename: str):
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in ALLOWED:
        raise ValueError("Unsupported document format.")

    if ext == "pdf":
        doc = fitz.open(stream=data, filetype="pdf")
        parts = []
        ocr_pages = 0
        for index, page in enumerate(doc):
            text = page.get_text("text", sort=True).strip()
            if len(text) < 30:
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                text = _ocr_image(Image.open(BytesIO(pix.tobytes("png"))))
                ocr_pages += 1
            if text:
                parts.append(f"[Page {index + 1}]\n{text}")
        page_count = max(1, len(doc))
        doc.close()
        method = "PDF text extraction" if not ocr_pages else f"PDF text extraction + OCR ({ocr_pages} scanned page{'s' if ocr_pages != 1 else ''})"
        return "\n\n".join(parts), page_count, method

    text = _ocr_image(Image.open(BytesIO(data)))
    return text, 1, "Image OCR"


PAGE_MARKER_RE = re.compile(r"\[Page \d+\]\n?")


def _strip_page_markers(text: str) -> str:
    """Remove internal [Page N] extraction markers before analysis so they
    don't leak into word counts, keywords, or sentences."""
    return PAGE_MARKER_RE.sub("", text)


def split_sentences(text: str):
    normalized = re.sub(r"\s+", " ", _strip_page_markers(text).replace("\n", " ")).strip()
    if not normalized:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\[])", normalized)
    return [p.strip() for p in parts if len(p.split()) >= 5]


def _keywords(text: str, n: int = 10):
    words = re.findall(r"\b[a-zA-Z][a-zA-Z'-]{3,}\b", _strip_page_markers(text).lower())
    counts = Counter(w for w in words if w not in STOPWORDS)
    return [w for w, _ in counts.most_common(n)]


def _centrality(sentences):
    if len(sentences) <= 1:
        return np.ones(len(sentences))
    cleaned = [re.sub(r"\[[^\]]+\]", "", s) for s in sentences]
    try:
        matrix = TfidfVectorizer(stop_words="english", max_features=7000).fit_transform(cleaned)
        sim = cosine_similarity(matrix)
        np.fill_diagonal(sim, 0)
        score = sim.sum(axis=1)
        return score / score.max() if score.max() else np.ones(len(sentences))
    except ValueError:
        return np.ones(len(sentences))


def summarize(text: str, length: str):
    sentences = split_sentences(text)
    if not sentences:
        return text[:1400], [], _keywords(text)

    central = _centrality(sentences)
    lengths = np.array([len(s.split()) for s in sentences], dtype=float)
    length_score = 1 - np.clip((lengths - 42) / 70, 0, 1)
    position = np.array([1 - abs((i / max(1, len(sentences) - 1)) - 0.2) for i in range(len(sentences))])
    position = (position - position.min()) / max(1e-9, position.max() - position.min())
    scores = 0.66 * central + 0.22 * position + 0.12 * length_score

    count = min(max(2, math.ceil(len(sentences) * LENGTH_MAP[length])), 8, len(sentences))
    chosen = []
    for _ in range(count):
        candidates = [i for i in range(len(sentences)) if i not in chosen]
        best_i, best_value = candidates[0], -1e9
        for i in candidates:
            redundancy = 0.0
            if chosen:
                vectorizer = TfidfVectorizer(stop_words="english")
                matrix = vectorizer.fit_transform([sentences[i]] + [sentences[j] for j in chosen])
                sims = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
                redundancy = float(sims.max()) if len(sims) else 0.0
            value = float(scores[i]) - 0.24 * redundancy
            if value > best_value:
                best_value, best_i = value, i
        chosen.append(best_i)

    ordered = sorted(chosen)
    summary = " ".join(sentences[i] for i in ordered)
    key_points = [sentences[i] for i in sorted(chosen, key=lambda i: scores[i], reverse=True)[:5]]
    return summary, key_points, _keywords(text)


def readability(text: str, sentence_count: int, word_count: int):
    if not word_count or not sentence_count:
        return 0.0
    syllables = 0
    for word in re.findall(r"[A-Za-z]+", text):
        syllables += max(1, len(re.findall(r"[aeiouy]+", word.lower())))
    score = 206.835 - 1.015 * (word_count / sentence_count) - 84.6 * (syllables / word_count)
    return float(np.clip(score, 0, 100))


def analyze(data: bytes, filename: str, summary_length: str):
    text, pages, method = extract(data, filename)
    if not text.strip():
        raise ValueError("No readable text was found. Try a clearer scan or a text-based PDF.")

    clean_text = _strip_page_markers(text)
    sentences = split_sentences(text)
    words = re.findall(r"\b[\w'-]+\b", clean_text)
    paragraphs = [p for p in re.split(r"\n\s*\n+", clean_text) if p.strip()]
    summary, points, kws = summarize(text, summary_length)
    security = redact_sensitive(text)
    safe_summary = redact_sensitive(summary)["text"]
    safe_points = [redact_sensitive(p)["text"] for p in points]

    word_count = len(words)
    sentence_count = len(sentences)
    score = readability(clean_text, sentence_count, word_count)
    label = "Easy to scan" if score >= 70 else "Moderate density" if score >= 45 else "Dense reading"
    avg_sentence = word_count / max(1, sentence_count)

    suggestions = [
        "Break long sentences into shorter units." if avg_sentence > 28 else "Sentence length is reasonably balanced.",
        "Split large paragraphs around individual ideas." if paragraphs and word_count / len(paragraphs) > 140 else "Paragraph structure is reasonably digestible.",
    ]
    repeated = Counter(w.lower() for w in words if len(w) > 5 and w.lower() not in STOPWORDS)
    common = [w for w, c in repeated.most_common(10) if c >= 5]
    suggestions.append("Review repeated terms for possible redundancy: " + ", ".join(common[:4]) + "." if common else "No obvious repeated-term issue detected.")
    suggestions.append("Consider clearer headings or simpler wording." if score < 45 else "The document's language is broadly approachable.")

    return {
        "summary": safe_summary,
        "key_points": safe_points,
        "keywords": kws,
        "pages": pages,
        "method": method,
        "safe_text": security["text"],
        "security": {"count": security["count"], "types": security["types"]},
        "stats": {
            "words": word_count,
            "sentences": sentence_count,
            "paragraphs": len(paragraphs),
            "characters": len(clean_text),
            "reading_minutes": word_count / 200,
            "readability": score,
            "readability_label": label,
            "avg_sentence_words": avg_sentence,
        },
        "suggestions": suggestions,
        "file_hash": sha256(data),
    }
