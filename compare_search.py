
import os
import csv

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.db.models import Q
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from home.models import Book
from home.semantic_search import semantic_search


# Same ten semantic queries used in the graduate project evaluation
QUERIES = [
    "Stories about humans traveling across galaxies",
    "Books about magic and imaginary worlds",
    "Stories about detectives solving murder mysteries",
    "Books about romantic relationships and falling in love",
    "Stories about historical wars and ancient civilizations",
    "Stories about ghosts and supernatural events",
    "Books about adventurous journeys and exploration",
    "Books about lives of famous people",
    "Books about computers and artificial intelligence",
    "Books about personal development and success",
]


def book_text(book):
    """Create searchable text using the book's metadata."""
    fields = [
        book.title,
        book.author,
        book.genre,
        book.description,
    ]
    return " ".join(str(field) for field in fields if field)


def main():
    books = list(Book.objects.all().order_by("id"))
    print(f"Books loaded: {len(books)}")

    if not books:
        print("No books found in the database.")
        return

    documents = [book_text(book) for book in books]

    # TF-IDF baseline: word unigrams and bigrams
    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2),
        sublinear_tf=True,
    )

    tfidf_matrix = vectorizer.fit_transform(documents)

    output_rows = []

    for query_number, query in enumerate(QUERIES, start=1):
        print("\n" + "=" * 65)
        print(f"QUERY {query_number}: {query}")
        print("=" * 65)

        # 1. TF-IDF retrieval
        query_vector = vectorizer.transform([query])
        scores = cosine_similarity(
            query_vector, tfidf_matrix
        ).ravel()

        top_indices = scores.argsort()[::-1][:5]

        print("\nTF-IDF RESULTS:")
        tfidf_rank = 0

        for index in top_indices:
            if scores[index] <= 0:
                continue

            tfidf_rank += 1
            book = books[index]
            score = float(scores[index])

            print(
                f"{tfidf_rank}. {book.title} "
                f"(score: {score:.4f})"
            )

            output_rows.append([
                query_number,
                query,
                "TF-IDF",
                tfidf_rank,
                book.id,
                book.title,
                f"{score:.4f}",
                "",
            ])

        if tfidf_rank == 0:
            print("No positive-similarity results.")

        # 2. Existing semantic search
        print("\nSEMANTIC SEARCH RESULTS:")

        try:
            semantic_results = list(
                semantic_search(query, limit=5)
            )

            for rank, result in enumerate(
                semantic_results[:5], start=1
            ):
                book = result["book"]
                score = float(result["score"])

                print(
                    f"{rank}. {book.title} "
                    f"(score: {score:.4f})"
                )

                output_rows.append([
                    query_number,
                    query,
                    "Semantic",
                    rank,
                    book.id,
                    book.title,
                    f"{score:.4f}",
                    "",
                ])

        except Exception as error:
            print(f"Semantic search error: {error}")

    # Save results for manual relevance evaluation
    output_file = "search_comparison_results.csv"

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "Query Number",
            "Query",
            "Method",
            "Rank",
            "Book ID",
            "Book Title",
            "Similarity Score",
            "Relevant (1 or 0)",
        ])

        writer.writerows(output_rows)

    print("\n" + "=" * 65)
    print("COMPARISON COMPLETED")
    print(f"Results saved to: {output_file}")
    print("=" * 65)


if __name__ == "__main__":
    main()
