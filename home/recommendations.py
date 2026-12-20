
import pickle
import re
from pathlib import Path

import numpy as np
from django.conf import settings

from home.models import Book


RELATED_GENRES = {
    "fantasy": {"adventure", "science fiction", "historical fiction"},
    "mystery": {"horror", "adventure"},
    "science fiction": {"fantasy", "adventure", "science"},
    "romance": {"historical fiction", "fantasy"},
    "horror": {"mystery", "fantasy"},
    "adventure": {"fantasy", "mystery", "science fiction"},
    "historical fiction": {"romance", "adventure", "fantasy"},
    "biography": {"history", "historical fiction"},
    "technology": {"science"},
    "science": {"technology", "science fiction"},
}


def normalize_text(value):
    return re.sub(
        r"\s+",
        " ",
        (value or "").strip().casefold()
    )


def normalize_title(title):
    title = normalize_text(title)

    # Remove common edition labels.
    title = re.sub(
        r"\s*[\(\[]"
        r"(?:illustrated|annotated|revised|special|"
        r"collector'?s|unabridged|complete)\s+edition"
        r"[\)\]]",
        "",
        title,
    )

    return title.strip()


def genre_relationship(genre_a, genre_b):
    genre_a = normalize_text(genre_a)
    genre_b = normalize_text(genre_b)

    if not genre_a or not genre_b:
        return "unknown"

    if genre_a == genre_b:
        return "same"

    if (
        genre_b in RELATED_GENRES.get(genre_a, set())
        or genre_a in RELATED_GENRES.get(genre_b, set())
    ):
        return "related"

    return "different"



def recommend_books(book_id, limit=5):
    # Load embeddings from the home app folder
    file_path = Path(__file__).resolve().parent / "book_embeddings.pkl"

    if not file_path.exists():
        print("Embeddings file not found:", file_path)
        return []

    with open(file_path, "rb") as file:
        data = pickle.load(file)

    book_ids = list(data["book_ids"])

    embeddings = np.asarray(
        data["embeddings"],
        dtype=np.float32,
    )

    if book_id not in book_ids:
        return []

    selected_book = Book.objects.get(id=book_id)
    selected_index = book_ids.index(book_id)
    selected_embedding = embeddings[selected_index]


    norms = np.linalg.norm(embeddings, axis=1)
    selected_norm = np.linalg.norm(selected_embedding)

    similarities = (
        embeddings @ selected_embedding
    ) / (norms * selected_norm + 1e-10)

    # Fetch books in one database query.
    database_books = Book.objects.in_bulk(book_ids)

    selected_author = normalize_text(selected_book.author)
    selected_title = normalize_title(selected_book.title)

    candidates = []

    for index, other_id in enumerate(book_ids):
        if other_id == book_id:
            continue

        book = database_books.get(other_id)

        if book is None:
            continue

        candidate_title = normalize_title(book.title)

        # Skip identical titles and common edition variants.
        if candidate_title == selected_title:
            continue

        relationship = genre_relationship(
            selected_book.genre,
            book.genre,
        )

        semantic_score = float(similarities[index])

        # Convert cosine similarity to a 0–1 scale.
        semantic_component = max(
            0.0,
            min(1.0, semantic_score),
        )

        if relationship == "same":
            genre_component = 1.0
            reason = (
                f"Both books belong to the "
                f"{selected_book.genre} genre and "
                f"have related content."
            )

        elif relationship == "related":
            genre_component = 0.6
            reason = (
                f"The {book.genre} genre is related "
                f"to {selected_book.genre}, with "
                f"similar book content."
            )

        else:
            genre_component = 0.0
            reason = (
                "Recommended based on semantic "
                "similarity between book content."
            )

        # Hybrid score: 80% semantic + 20% genre.
        hybrid_score = (
            0.80 * semantic_component
            + 0.20 * genre_component
        )

        # Small preference for a different author.
        same_author = (
            bool(selected_author)
            and normalize_text(book.author) == selected_author
        )

        if same_author:
            hybrid_score *= 0.95

        hybrid_score = max(
            0.0,
            min(1.0, hybrid_score),
        )

        candidates.append({
            "book": book,
            "score": round(hybrid_score * 100, 1),
            "semantic_score": round(
                semantic_score * 100, 1
            ),
            "genre_match": relationship == "same",
            "reason": reason,
            "same_author": same_author,
        })

    # Available books first, then highest relevance.
    candidates.sort(
        key=lambda item: (
            not item["book"].available,
            -item["score"],
        )
    )

    # Reduce duplicate recommendations.
    recommendations = []
    seen_titles = set()

    for candidate in candidates:
        title_key = normalize_title(
            candidate["book"].title
        )

        if title_key in seen_titles:
            continue

        seen_titles.add(title_key)
        recommendations.append(candidate)

        if len(recommendations) >= limit:
            break

    return recommendations
