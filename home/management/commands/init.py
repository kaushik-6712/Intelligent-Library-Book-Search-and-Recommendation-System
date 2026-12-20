import requests

from django.core.management.base import BaseCommand
from home.models import Book


class Command(BaseCommand):
    help = "Import 5 books from Open Library"

    def handle(self, *args, **options):
        url = "https://openlibrary.org/search.json"

        params = {
            "q": "harry potter",
            "limit": 5
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        books = response.json().get("docs", [])

        count = 0

        for book_data in books:
            title = book_data.get("title")

            if not title:
                continue

            authors = book_data.get("author_name") or []
            author = ", ".join(authors[:3]) if authors else None

            isbns = book_data.get("isbn") or []
            isbn = isbns[0] if isbns else None

            publishers = book_data.get("publisher") or []
            publisher = publishers[0] if publishers else None

            publication_year = book_data.get("first_publish_year")

            subjects = book_data.get("subject") or []
            genre = subjects[0][:100] if subjects else None

            cover_id = book_data.get("cover_i")

            if cover_id:
                cover_url = (
                    f"https://covers.openlibrary.org/b/id/"
                    f"{cover_id}-L.jpg"
                )
            else:
                cover_url = None

            Book.objects.update_or_create(
                title=title,
                author=author,
                defaults={
                    "isbn": isbn,
                    "description": None,
                    "publisher": publisher,
                    "publication_year": publication_year,
                    "genre": genre,
                    "shelf_location": None,
                    "available": True,
                    "cover_url": cover_url,
                },
            )

            count += 1

            self.stdout.write(
                self.style.SUCCESS(f"Imported: {title}")
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"\nFinished! {count} books imported."
            )
        )