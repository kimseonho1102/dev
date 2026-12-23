# VIBE-FASHION

Flask 앱 팩토리 패턴으로 만든 패션 쇼핑몰 예시입니다. 상품 4개와 이미지는 더미 데이터이며 장바구니, 결제 및 Supabase 연동은 구현되어 있지 않습니다.

## 실행 (Windows, Python 3.15)

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python -m flask --app app:create_app run
```

브라우저에서 http://127.0.0.1:5000 으로 접속하세요. Bootstrap, 웹 폰트와 더미 이미지를 불러오려면 인터넷 연결이 필요합니다.

`supabase`와 환경 변수는 향후 연동을 위해 준비되어 있습니다. `gunicorn`은 운영 서버용으로 포함되어 있으며 Windows에서는 지원되지 않습니다. Linux 등 지원 환경에서는 `gunicorn "app:create_app()"`으로 실행할 수 있습니다.

## 테스트

```powershell
.\.venv\Scripts\python -m unittest discover -s tests
```
