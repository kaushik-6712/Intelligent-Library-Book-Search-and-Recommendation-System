
import requests

from django.core.management.base import BaseCommand
from home.models import Book


GENRE_QUERIES = {
    "Fantasy": "subject:fantasy",
    "Mystery": "subject:mystery",
    "Science Fiction": "subject:science_fiction",
    "Romance": "subject:romance",
    "Horror": "subject:horror",
    "Adventure": "subject:adventure",
    "Historical Fiction": "subject:historical_fiction",
    "Biography": "subject:biography",
    "Technology": "subject:computers",
    "Science": "subject:science",
}


class Command(BaseCommand):
    help = "Import a multi-genre book dataset from Open Library"

    def handle(self, *args, **options):
        url = "https://openlibrary.org/search.json"

        created_count = 0
        updated_count = 0
        skipped_count = 0

        for genre_name, query in GENRE_QUERIES.items():
            self.stdout.write(
                f"\nImporting genre: {genre_name}"
            )

            try:
                response = requests.get(
                    url,
                    params={
                        "q": query,
                        "limit": 30,
                        "fields": (
                            "key,title,author_name,isbn,"
                            "publisher,first_publish_year,"
                            "cover_i,subject"
                        ),
                    },
                    timeout=30,
                    headers={
                        "User-Agent": (
                            "SmartLibraryAI/1.0 "
                            "(academic library project)"
                        )
                    },
                )
                response.raise_for_status()
                books_data = response.json().get("docs", [])

            except (requests.RequestException, ValueError) as error:
                self.stderr.write(
                    self.style.ERROR(
                        f"Could not import {genre_name}: {error}"
                    )
                )
                continue

            for book_data in books_data:
                title = (book_data.get("title") or "").strip()

                if not title:
                    skipped_count += 1
                    continue

                authors = book_data.get("author_name") or []
                author = ", ".join(authors[:3]) or None

                isbns = book_data.get("isbn") or []
                isbn = isbns[0] if isbns else None

                publishers = book_data.get("publisher") or []
                publisher = publishers[0] if publishers else None

                publication_year = book_data.get(
                    "first_publish_year"
                )

                cover_id = book_data.get("cover_i")
                cover_url = (
                    f"https://covers.openlibrary.org/b/id/"
                    f"{cover_id}-L.jpg"
                    if cover_id else None
                )

                # Preserve existing shelf location,
                # availability and description.
                # Use consistent genre names.
                defaults = {
                    "genre": genre_name,
                }

                if isbn:
                    defaults["isbn"] = isbn

                if publisher:
                    defaults["publisher"] = publisher

                if publication_year:
                    defaults["publication_year"] = publication_year

                if cover_url:
                    defaults["cover_url"] = cover_url

                # Prevent duplicate title/author records.
                # Keep previously imported books.
                book, created = Book.objects.get_or_create(
                    title=title,
                    author=author,
                    defaults=defaults,
                )

                if created:
                    created_count += 1
                else:
                    # Fill missing metadata without replacing
                    # existing values or library status.
                    changed_fields = []

                    for field, value in defaults.items():
                        if not getattr(book, field):
                            setattr(book, field, value)
                            changed_fields.append(field)

                    if changed_fields:
                        book.save(update_fields=changed_fields)

                    updated_count += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"Finished importing {genre_name}"
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                "\nIMPORT COMPLETE\n"
                f"New books: {created_count}\n"
                f"Existing books: {updated_count}\n"
                f"Skipped records: {skipped_count}"
            )
        )
