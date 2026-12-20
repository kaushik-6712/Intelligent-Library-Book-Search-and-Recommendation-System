
from django.db import models


# -----------------------------------------
# BOOK MODEL
# -----------------------------------------

class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255, blank=True, null=True)
    isbn = models.CharField(max_length=20, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    publisher = models.CharField(max_length=255, blank=True, null=True)
    publication_year = models.IntegerField(blank=True, null=True)
    genre = models.CharField(max_length=100, blank=True, null=True)
    shelf_location = models.CharField(max_length=100, blank=True, null=True)
    available = models.BooleanField(default=True)
    cover_url = models.CharField(max_length=500, blank=True, null=True)

    class Meta:
        db_table = "books"

    def __str__(self):
        return self.title


# -----------------------------------------
# SEARCH HISTORY MODEL
# -----------------------------------------

class SearchLog(models.Model):
    query = models.CharField(max_length=500)

    search_type = models.CharField(
        max_length=30,
        default="unknown"
    )

    results_count = models.PositiveIntegerField(
        default=0
    )

    searched_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-searched_at"]

    def __str__(self):
        return f"{self.query} ({self.search_type})"


# -----------------------------------------
# LIBRARY LOCATION MODEL
# -----------------------------------------

class Library(models.Model):
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=300)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    zip_code = models.CharField(max_length=20)

    latitude = models.FloatField()
    longitude = models.FloatField()

    class Meta:
        verbose_name_plural = "Libraries"

    def __str__(self):
        return self.name


# -----------------------------------------
# BOOK INVENTORY BY LIBRARY
# -----------------------------------------

class BookCopy(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="library_copies"
    )

    library = models.ForeignKey(
        Library,
        on_delete=models.CASCADE,
        related_name="book_copies"
    )

    shelf_location = models.CharField(
        max_length=50,
        blank=True
    )

    available = models.BooleanField(
        default=True
    )

    def __str__(self):
        return f"{self.book.title} - {self.library.name}"
