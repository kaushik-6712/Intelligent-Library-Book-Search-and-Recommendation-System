
from django.contrib import admin
from django.urls import path
from home import views
from django.views.generic import RedirectView
urlpatterns = [
    path("admin/", admin.site.urls),

  path(
    "",
    RedirectView.as_view(
        pattern_name="search_books",
        permanent=False
    ),
    name="home",
),

    path("about/", views.about, name="about"),

    path("search/", views.search_books, name="search_books"),

    path(
        "books/<int:book_id>/recommendations/",
        views.book_recommendations,
        name="book_recommendations",
    ),

    path(
        "analytics/",
        views.analytics_dashboard,
        name="analytics_dashboard",
    ),

    path(
        "nearby-libraries/",
        views.nearby_libraries,
        name="nearby_libraries",
    ),

    path(
        "cover-search/",
        views.cover_image_search,
        name="cover_image_search",
    ),
]
