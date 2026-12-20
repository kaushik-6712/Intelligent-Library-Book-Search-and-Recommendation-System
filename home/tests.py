from django.test import TestCase, Client
from home.models import Book


class SmartLibraryTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.book = Book.objects.create(
            title="A Closed and Common Orbit",
            author="Becky Chambers",
            genre="Science",
            publication_year=2016,
            shelf_location="A10-007",
            available=True,
            description="A science fiction space adventure."
        )

    def setUp(self):
        self.client = Client()

    def test_home_page(self):
        response = self.client.get("/", follow=True)
        self.assertEqual(response.status_code, 200)

    def test_search_page(self):
        response = self.client.get("/search/")
        self.assertEqual(response.status_code, 200)

    def test_exact_book_search(self):
        response = self.client.get(
            "/search/",
            {"q": "A Closed and Common Orbit"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.book.title)

    def test_author_search(self):
        response = self.client.get(
            "/search/",
            {"q": "Becky Chambers"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.book.title)

    def test_genre_filter(self):
        response = self.client.get(
            "/search/",
            {"q": "Closed", "genre": "Science"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.book.title)

    def test_empty_search(self):
        response = self.client.get(
            "/search/",
            {"q": ""}
        )
        self.assertEqual(response.status_code, 200)

    def test_analytics_page(self):
        response = self.client.get("/analytics/")
        self.assertEqual(response.status_code, 200)

    def test_nearby_libraries_page(self):
        response = self.client.get("/nearby-libraries/")
        self.assertEqual(response.status_code, 200)

    def test_cover_search_page(self):
        response = self.client.get("/cover-search/")
        self.assertEqual(response.status_code, 200)