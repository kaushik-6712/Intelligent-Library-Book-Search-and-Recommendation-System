
import pickle
from pathlib import Path

import numpy as np

from django.core.management.base import BaseCommand
from home.models import Book
from home.cover_image_search import extract_cover_from_url


class Command(BaseCommand):
    help = "Generate CNN embeddings for book-cover images"

    def add_arguments(self, parser):
        parser.add_argument(
            "--limit",
            type=int,
            default=None,
            help="Maximum number of books to process",
        )

    def handle(self, *args, **options):
        output_path = (
            Path(__file__).resolve().parents[2]
            / "cover_embeddings.pkl"
        )

        books = Book.objects.exclude(
            cover_url__isnull=True
        ).exclude(
            cover_url=""
        ).order_by("id")

        if options["limit"] is not None:
            books = books[:options["limit"]]

        book_ids = []
        embeddings = []
        skipped = 0

        total = books.count()

        self.stdout.write(
            f"Processing {total} book covers..."
        )

        for index, book in enumerate(books, start=1):
            vector = extract_cover_from_url(
                book.cover_url
            )

            if vector is None:
                skipped += 1
                self.stdout.write(
                    f"[{index}/{total}] Skipped: {book.title}"
                )
                continue

            book_ids.append(book.id)
            embeddings.append(vector)

            self.stdout.write(
                f"[{index}/{total}] Processed: {book.title}"
            )

        if not embeddings:
            self.stdout.write(
                self.style.ERROR(
                    "No cover embeddings were generated."
                )
            )
            return

        data = {
            "book_ids": book_ids,
            "embeddings": np.stack(embeddings),
            "model": "resnet50",
        }

        with open(output_path, "wb") as file:
            pickle.dump(data, file)

        self.stdout.write(
            self.style.SUCCESS(
                f"Saved {len(book_ids)} cover embeddings."
            )
        )

        self.stdout.write(
            f"Skipped covers: {skipped}"
        )

        self.stdout.write(
            f"Output file: {output_path}"
        )
