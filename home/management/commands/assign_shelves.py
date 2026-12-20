
from django.core.management.base import BaseCommand
from home.models import Book


GENRE_SHELVES = {
    "Fantasy": "A1",
    "Mystery": "A2",
    "Science Fiction": "A3",
    "Romance": "A4",
    "Horror": "A5",
    "Adventure": "A6",
    "Historical Fiction": "A7",
    "Biography": "A8",
    "Technology": "A9",
    "Science": "A10",
}


class Command(BaseCommand):
    help = "Assign demonstration shelf locations by genre"

    def handle(self, *args, **options):
        assigned_count = 0
        skipped_count = 0

        for genre, section in GENRE_SHELVES.items():

            # Include all books in this genre so new
            # shelf numbers never duplicate existing ones.
            genre_books = Book.objects.filter(
                genre__iexact=genre
            ).order_by("id")

            used_locations = set(
                Book.objects.exclude(
                    shelf_location__isnull=True
                ).exclude(
                    shelf_location=""
                ).values_list(
                    "shelf_location", flat=True
                )
            )

            next_number = 1

            for book in genre_books:
                # Preserve existing shelf locations.
                if (book.shelf_location or "").strip():
                    skipped_count += 1
                    continue

                location = f"{section}-{next_number:03d}"

                # Avoid assigning a location already in use.
                while location in used_locations:
                    next_number += 1
                    location = f"{section}-{next_number:03d}"

                book.shelf_location = location
                book.save(update_fields=["shelf_location"])

                used_locations.add(location)
                assigned_count += 1
                next_number += 1

                self.stdout.write(
                    f"{book.title} -> {location}"
                )

        self.stdout.write(
            self.style.SUCCESS(
                "\nShelf assignment completed!\n"
                f"New locations assigned: {assigned_count}\n"
                f"Existing locations preserved: {skipped_count}"
            )
        )
