# 파이썬 쇼핑몰

Flask + SQLite로 만든 간단한 온라인 쇼핑몰입니다.

## 기능
- 상품 목록 / 검색 / 상세
- 장바구니 (담기, 수량 변경, 삭제, 재고 검증)
- 회원가입 / 로그인 (비밀번호 해시 저장)
- 주문 (배송지 입력, 재고 차감) 및 주문 내역 조회
- 관리자: 상품 등록·수정·삭제, 전체 주문 조회

## 실행
```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app.py
```
브라우저에서 http://127.0.0.1:5000 접속.

첫 실행 시 `shop.db`가 생성되고 샘플 상품과 관리자 계정(`admin` / `admin1234`)이 추가됩니다.
운영 환경에서는 `SECRET_KEY`, `ADMIN_PASSWORD` 환경변수를 반드시 설정하세요.

## 테스트
```powershell
.venv\Scripts\python -m unittest test_app
```
