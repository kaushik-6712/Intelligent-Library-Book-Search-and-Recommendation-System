
from django.contrib import admin
from .models import Book, SearchLog, Library, BookCopy


# -----------------------------------------
# BOOK ADMIN
# -----------------------------------------

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "author",
        "genre",
        "shelf_location",
        "available",
    )

    search_fields = (
        "title",
        "author",
        "isbn",
    )

    list_filter = (
        "genre",
        "available",
    )


# -----------------------------------------
# SEARCH HISTORY ADMIN
# -----------------------------------------

@admin.register(SearchLog)
class SearchLogAdmin(admin.ModelAdmin):
    list_display = (
        "query",
        "search_type",
        "results_count",
        "searched_at",
    )

    list_filter = (
        "search_type",
        "searched_at",
    )

    search_fields = ("query",)


# -----------------------------------------
# LIBRARY ADMIN
# -----------------------------------------

@admin.register(Library)
class LibraryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "city",
        "state",
        "zip_code",
    )

    search_fields = (
        "name",
        "city",
        "zip_code",
    )


# -----------------------------------------
# BOOK COPY ADMIN
# -----------------------------------------

@admin.register(BookCopy)
class BookCopyAdmin(admin.ModelAdmin):
    list_display = (
        "book",
        "library",
        "shelf_location",
        "available",
    )

    list_filter = (
        "library",
        "available",
    )

    search_fields = (
        "book__title",
        "library__name",
    )
