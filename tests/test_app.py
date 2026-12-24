import os
import unittest
from unittest.mock import patch

from app import create_app

SUPABASE_ENV = {"SUPABASE_URL": "https://example.supabase.co", "SUPABASE_PUBLISHABLE_KEY": "test-key"}


class StorefrontTest(unittest.TestCase):
    @patch.dict(os.environ, SUPABASE_ENV)
    @patch("app.routes.main.create_client")
    def test_home_displays_featured_products_from_supabase(self, create_client):
        query = create_client.return_value.table.return_value
        query.select.return_value = query
        query.eq.return_value = query
        query.limit.return_value = query
        query.execute.return_value.data = [
            {"name": "베이직 크롭 티셔츠", "price": 19900, "thumbnail_url": "https://example.com/shirt.jpg"},
        ]

        response = create_app().test_client().get("/")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        create_client.return_value.table.assert_called_once_with("products")
        query.eq.assert_any_call("is_active", True)
        query.eq.assert_any_call("is_featured", True)
        query.limit.assert_called_once_with(4)
        self.assertEqual(html.count('class="product-card"'), 1)
        self.assertIn("베이직 크롭 티셔츠", html)
        self.assertIn("19,900원", html)
        self.assertIn('src="https://example.com/shirt.jpg"', html)

    @patch.dict(os.environ, SUPABASE_ENV)
    @patch("app.routes.main.create_client", side_effect=Exception("연결 실패"))
    def test_home_renders_empty_list_when_supabase_fails(self, _create_client):
        app = create_app()
        with self.assertLogs(app.logger, level="ERROR"):
            response = app.test_client().get("/")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('class="product-card"', response.get_data(as_text=True))
        self.assertIn("현재 표시할 추천 상품이 없습니다.", response.get_data(as_text=True))

    def test_stylesheet_is_served(self):
        app = create_app()
        response = app.test_client().get("/static/css/style.css")

        self.assertEqual(response.status_code, 200)
        response.close()


if __name__ == "__main__":
    unittest.main()
