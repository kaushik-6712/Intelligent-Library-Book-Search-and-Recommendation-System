
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from home.models import Book, BookCopy, Library


class Command(BaseCommand):
    help = "Assign books to the SmartLibrary Test Branch as sample data"

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply",
            action="store_true",
            help="Save the sample book assignments",
        )

    def handle(self, *args, **options):

        library = Library.objects.filter(
            name="SmartLibrary Test Branch"
        ).first()

        if library is None:
            raise CommandError(
                "SmartLibrary Test Branch does not exist."
            )

        books = Book.objects.all().order_by("id")

        existing_book_ids = set(
            BookCopy.objects.filter(
                library=library
            ).values_list("book_id", flat=True)
        )

        missing_books = [
            book for book in books
            if book.id not in existing_book_ids
        ]

        self.stdout.write(
            f"Total books: {books.count()}"
        )

        self.stdout.write(
            f"Existing book assignments: "
            f"{len(existing_book_ids)}"
        )

        self.stdout.write(
            f"New assignments needed: "
            f"{len(missing_books)}"
        )

        if not options["apply"]:
            self.stdout.write(
                self.style.WARNING(
                    "Preview only. No database changes made."
                )
            )
            self.stdout.write(
                "Run with --apply to create sample copies."
            )
            return

        created_count = 0

        with transaction.atomic():

            for book in missing_books:

                shelf = (
                    book.shelf_location
                    or f"DEMO-{book.id:04d}"
                )

                copy, created = BookCopy.objects.get_or_create(
                    book=book,
                    library=library,
                    defaults={
                        "shelf_location": shelf,
                        "available": book.available,
                    },
                )

                if created:
                    created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Created {created_count} sample book copies."
            )
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Bulk assignment completed successfully."
            )
        )

