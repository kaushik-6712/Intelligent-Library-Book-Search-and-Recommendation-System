import pickle
from pathlib import Path

import numpy as np
from django.conf import settings
from sentence_transformers import SentenceTransformer

from home.models import Book


MODEL_NAME = "all-MiniLM-L6-v2"


def semantic_search(query, limit=5):

    # Correct embedding file location
    embeddings_path = (
    Path(settings.BASE_DIR) / "home" / "book_embeddings.pkl"

    )

    if not embeddings_path.exists():
        return []

    # Load stored book embeddings
    with open(embeddings_path, "rb") as file:
        data = pickle.load(file)

    book_ids = data["book_ids"]
    book_embeddings = np.asarray(data["embeddings"])

    if len(book_ids) == 0:
        return []

    # Load sentence transformer model
    model = SentenceTransformer(MODEL_NAME)

    # Generate query embedding
    query_embedding = model.encode(
        [query],
        convert_to_numpy=True,
    )[0]

    # Calculate cosine similarity
    dot_products = book_embeddings @ query_embedding

    book_norms = np.linalg.norm(
        book_embeddings, axis=1
    )

    query_norm = np.linalg.norm(query_embedding)

    similarities = dot_products / (
        book_norms * query_norm + 1e-10
    )

    # Select the most relevant books
    top_indices = np.argsort(
        similarities
    )[::-1][:limit]

    books_by_id = Book.objects.in_bulk(
        [book_ids[i] for i in top_indices]
    )

    results = []

    for index in top_indices:

        book_id = book_ids[index]
        book = books_by_id.get(book_id)

        if book:
            results.append({
                "book": book,
                "score": round(
                    float(similarities[index]) * 100,
                    1
                ),
            })

    return results
