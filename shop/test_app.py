import os
import tempfile
import unittest

os.environ["SHOP_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")

from app import app, get_db  # noqa: E402


class ShopFlowTest(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def login(self, username, password):
        return self.client.post("/login", data={"username": username, "password": password}, follow_redirects=True)

    def test_full_purchase_flow(self):
        c = self.client
        self.assertIn("무선 이어폰", c.get("/").get_data(as_text=True))

        c.post("/register", data={"username": "buyer", "password": "pass1234"})
        self.login("buyer", "pass1234")

        c.post("/cart/add/1", data={"quantity": 2})
        self.assertIn("178,000원", c.get("/cart").get_data(as_text=True))

        r = c.post("/checkout", data={"address": "서울시 강남구"}, follow_redirects=True)
        self.assertIn("주문이 완료되었습니다", r.get_data(as_text=True))

        with app.app_context():
            self.assertEqual(get_db().execute("SELECT stock FROM products WHERE id = 1").fetchone()[0], 28)

    def test_cannot_exceed_stock(self):
        r = self.client.post("/cart/add/6", data={"quantity": 1}, follow_redirects=True)
        self.assertIn("재고가 부족합니다", r.get_data(as_text=True))

    def test_admin_requires_admin(self):
        self.client.post("/register", data={"username": "normal", "password": "pass1234"})
        self.login("normal", "pass1234")
        self.assertEqual(self.client.get("/admin").status_code, 403)

        self.client.get("/logout")
        self.login("admin", "admin1234")
        self.client.post("/admin/product", data={"name": "새 상품", "description": "", "price": 1000, "stock": 5})
        self.assertIn("새 상품", self.client.get("/").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
