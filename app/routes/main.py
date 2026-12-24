import os

from dotenv import load_dotenv
from flask import Blueprint, current_app, render_template
from supabase import create_client

# .env 파일의 설정을 환경 변수로 불러옵니다.
load_dotenv()

main = Blueprint("main", __name__)

FEATURED_PRODUCT_LIMIT = 4


def get_featured_products():
    """노출 중인 추천 상품을 최대 4개 조회합니다. 실패하면 빈 리스트를 반환합니다."""
    try:
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_PUBLISHABLE_KEY")
        if not url or not key:
            raise RuntimeError("SUPABASE_URL 또는 SUPABASE_PUBLISHABLE_KEY 환경변수가 설정되지 않았습니다.")

        client = create_client(url, key)
        response = (
            client.table("products")
            .select("name, price, thumbnail_url")
            .eq("is_active", True)
            .eq("is_featured", True)
            .limit(FEATURED_PRODUCT_LIMIT)
            .execute()
        )

        return [
            {
                "name": row["name"],
                "price": f"{row['price']:,}원",
                "thumbnail_url": row.get("thumbnail_url"),
            }
            for row in response.data
        ]
    except Exception:
        # 앱이 중단되지 않도록 에러를 터미널에 기록하고 빈 목록으로 대체합니다.
        current_app.logger.exception("Supabase 상품 조회에 실패했습니다.")
        return []


@main.route("/")
def index():
    return render_template("index.html", products=get_featured_products())
