
import pickle
from pathlib import Path

from django.core.management.base import BaseCommand
from django.conf import settings
from home.models import Book
from sentence_transformers import SentenceTransformer


class Command(BaseCommand):
    help = "Generate semantic embeddings for library books"

    def handle(self, *args, **options):
        books = list(Book.objects.all().order_by("id"))

        if not books:
            self.stdout.write("No books found.")
            return

        self.stdout.write(f"Found {len(books)} books.")

        model = SentenceTransformer("all-MiniLM-L6-v2")

        texts = []
        book_ids = []

        for book in books:
            text = f"Title: {book.title}. "

            if book.author:
                text += f"Author: {book.author}. "

            if book.description:
                text += f"Description: {book.description}. "

            if book.genre:
                text += f"Genre: {book.genre}."

            texts.append(text)
            book_ids.append(book.id)

        self.stdout.write("Generating embeddings...")

        embeddings = model.encode(
            texts,
            show_progress_bar=True,
            convert_to_numpy=True,
        )

        output_path = (
            Path(settings.BASE_DIR) / "book_embeddings.pkl"
        )

        with open(output_path, "wb") as file:
            pickle.dump(
                {
                    "book_ids": book_ids,
                    "embeddings": embeddings,
                },
                file,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully generated {len(book_ids)} "
                f"book embeddings!\nSaved to: {output_path}"
            )
        )
