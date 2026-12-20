
from django.shortcuts import render, get_object_or_404
from django.db.models import Q, Count

from rapidfuzz import process, fuzz
from PIL import Image, UnidentifiedImageError

from home.models import Book, SearchLog, Library, BookCopy
from home.semantic_search import semantic_search
from home.recommendations import recommend_books
from home.cover_image_search import find_similar_covers


# =========================================
# 1. HOME PAGE
# =========================================

def home(request):
    return render(request, "home/home.html")


# =========================================
# 2. ABOUT PAGE
# =========================================

def about(request):
    return render(request, "home/about.html")


# =========================================
# 3. INTELLIGENT BOOK SEARCH
# =========================================

def search_books(request):

    query = request.GET.get("q", "").strip()
    selected_genre = request.GET.get("genre", "").strip()

    # Load available genres from MySQL
    genres = list(
        Book.objects.exclude(genre__isnull=True)
        .exclude(genre="")
        .order_by("genre")
        .values_list("genre", flat=True)
        .distinct()
    )

    books = Book.objects.none()
    suggestions = []
    semantic_results = []
    search_type = None

    # Validate selected genre
    if selected_genre not in genres:
        selected_genre = ""

    # Apply genre filtering
    filtered_books = Book.objects.all()

    if selected_genre:
        filtered_books = filtered_books.filter(
            genre__iexact=selected_genre
        )

    # -------------------------------------
    # STEP 1: KEYWORD SEARCH
    # -------------------------------------

    if query:

        books = filtered_books.filter(
            Q(title__icontains=query)
            | Q(author__icontains=query)
            | Q(genre__icontains=query)
        ).order_by(
            "-available",
            "title"
        )[:50]

        if books.exists():
            search_type = "keyword"

        else:

            # ---------------------------------
            # STEP 2: FUZZY SEARCH
            # ---------------------------------

            titles = list(
                filtered_books.order_by("title")
                .values_list("title", flat=True)
                .distinct()
            )

            matches = process.extract(
                query,
                titles,
                scorer=fuzz.WRatio,
                limit=5,
                score_cutoff=60,
            )

            suggestions = [
                {
                    "title": title,
                    "score": round(score, 1),
                }
                for title, score, index in matches
            ]

            best_fuzzy_score = (
                matches[0][1] if matches else 0
            )

            # ---------------------------------
            # STEP 3: SEMANTIC SEARCH
            # ---------------------------------

            is_descriptive = (
                len(query.split()) >= 6
            )

            if is_descriptive or best_fuzzy_score < 70:

                results = semantic_search(
                    query,
                    limit=50
                )

                # Filter semantic results by genre
                if selected_genre:
                    results = [
                        result
                        for result in results
                        if (
                            (result["book"].genre or "")
                            .casefold()
                            == selected_genre.casefold()
                        )
                    ]

                # Prioritize available books
                results.sort(
                    key=lambda result: (
                        not result["book"].available,
                        -result["score"],
                    )
                )

                semantic_results = results[:5]

                if semantic_results:
                    search_type = "semantic"

                elif suggestions:
                    search_type = "fuzzy"

            elif suggestions:
                search_type = "fuzzy"

    # -------------------------------------
    # GENRE-ONLY SEARCH
    # -------------------------------------

    elif selected_genre:

        books = filtered_books.order_by(
            "-available",
            "title"
        )[:50]

        search_type = "genre"

    # -------------------------------------
    # SEARCH HISTORY LOGGING
    # -------------------------------------

    if (
        request.method == "GET"
        and ("q" in request.GET or "genre" in request.GET)
        and (query or selected_genre)
    ):

        results_count = (
            books.count()
            + len(semantic_results)
        )

        if query and selected_genre:
            search_query = (
                f"{query} | Genre: {selected_genre}"
            )

        elif query:
            search_query = query

        else:
            search_query = (
                f"Genre: {selected_genre}"
            )

        SearchLog.objects.create(
            query=search_query[:500],
            search_type=search_type or "no_results",
            results_count=results_count,
        )

    # -------------------------------------
    # DISPLAY SEARCH RESULTS
    # -------------------------------------

    return render(
        request,
        "home/search.html",
        {
            "query": query,
            "selected_genre": selected_genre,
            "genres": genres,
            "books": books,
            "suggestions": suggestions,
            "semantic_results": semantic_results,
            "search_type": search_type,
        },
    )


# =========================================
# 4. AI BOOK RECOMMENDATIONS
# =========================================

def book_recommendations(request, book_id):

    selected_book = get_object_or_404(
        Book,
        id=book_id
    )

    recommendations = recommend_books(
        book_id=selected_book.id,
        limit=5,
    )

    return render(
        request,
        "home/recommendations.html",
        {
            "selected_book": selected_book,
            "recommendations": recommendations,
        },
    )


# =========================================
# 5. ANALYTICS DASHBOARD
# =========================================

def analytics_dashboard(request):

    total_books = Book.objects.count()
    total_searches = SearchLog.objects.count()

    available_books = Book.objects.filter(
        available=True
    ).count()

    unavailable_books = Book.objects.filter(
        available=False
    ).count()

    # Most popular searches
    popular_searches = (
        SearchLog.objects
        .exclude(query="TEST SEARCH")
        .values("query")
        .annotate(total=Count("id"))
        .order_by("-total", "query")[:10]
    )

    # Book genre distribution
    genre_distribution = (
        Book.objects
        .exclude(genre__isnull=True)
        .exclude(genre="")
        .values("genre")
        .annotate(total=Count("id"))
        .order_by("-total", "genre")
    )

    # Search type distribution
    search_type_distribution = (
        SearchLog.objects
        .exclude(query="TEST SEARCH")
        .values("search_type")
        .annotate(total=Count("id"))
        .order_by("-total", "search_type")
    )

    # Recent searches
    recent_searches = (
        SearchLog.objects
        .exclude(query="TEST SEARCH")
        .order_by("-searched_at")[:10]
    )

    # -------------------------------------
    # CHART.JS DATA
    # -------------------------------------

    top_genres = list(genre_distribution[:10])

    genre_chart_data = {
        "labels": [
            item["genre"]
            for item in top_genres
        ],
        "values": [
            item["total"]
            for item in top_genres
        ],
    }

    search_types = list(
        search_type_distribution
    )

    search_chart_data = {
        "labels": [
            item["search_type"]
            for item in search_types
        ],
        "values": [
            item["total"]
            for item in search_types
        ],
    }

    context = {
        "total_books": total_books,
        "total_searches": total_searches,
        "available_books": available_books,
        "unavailable_books": unavailable_books,
        "popular_searches": popular_searches,
        "genre_distribution": genre_distribution,
        "search_type_distribution": search_type_distribution,
        "recent_searches": recent_searches,
        "genre_chart_data": genre_chart_data,
        "search_chart_data": search_chart_data,
    }

    return render(
        request,
        "home/analytics.html",
        context
    )


# =========================================
# 6. FIND LIBRARIES BY BOOK NAME
# =========================================

def nearby_libraries(request):

    # Get book title from search form
    book_query = request.GET.get("book", "").strip()

    libraries = []

    # -------------------------------------
    # BOOK TITLE AUTOCOMPLETE
    # -------------------------------------

    book_titles = list(
        Book.objects.order_by("title")
        .values_list("title", flat=True)
        .distinct()
    )

    # -------------------------------------
    # SEARCH LIBRARIES BY BOOK TITLE
    # -------------------------------------

    if book_query:

        # Find matching book copies
        matching_copies = (
            BookCopy.objects
            .filter(
                book__title__icontains=book_query
            )
            .select_related("book", "library")
            .order_by(
                "library__name",
                "book__title"
            )
        )

        # Group matching copies by library
        library_results = {}

        for copy in matching_copies:

            library_id = copy.library_id

            if library_id not in library_results:

                library_results[library_id] = {
                    "library": copy.library,
                    "copies": [],
                }

            library_results[library_id]["copies"].append(
                copy
            )

        libraries = list(library_results.values())

    # -------------------------------------
    # DISPLAY LIBRARY SEARCH RESULTS
    # -------------------------------------

    return render(
        request,
        "home/nearby_libraries.html",
        {
            "libraries": libraries,
            "book_query": book_query,
            "book_titles": book_titles,
        }
    )


# =========================================
# 7. AI BOOK COVER IMAGE SEARCH
# =========================================

def cover_image_search(request):

    results = []
    error = None
    searched = False

    if request.method == "POST":

        searched = True

        uploaded_file = request.FILES.get("cover_image")

        if not uploaded_file:
            error = "Please select a book-cover image."

        elif uploaded_file.size > 5 * 1024 * 1024:
            error = "Image size must be less than 5 MB."

        else:
            try:
                # Verify uploaded image
                image = Image.open(uploaded_file)
                image.verify()

                # Reset file pointer after verification
                uploaded_file.seek(0)

                # Open image again
                image = Image.open(uploaded_file)

                # CNN image similarity search
                results = find_similar_covers(
                    image,
                    limit=5
                )

                if not results:
                    error = "No matching book covers found."

            except (
                UnidentifiedImageError,
                OSError,
                ValueError,
            ):
                error = "Please upload a valid image."

    return render(
        request,
        "home/cover_search.html",
        {
            "results": results,
            "error": error,
            "searched": searched,
        },
    )
