from flask import Flask
from dotenv import load_dotenv


def create_app():
    # .env 파일의 설정을 환경 변수로 불러옵니다.
    load_dotenv()
    app = Flask(__name__)

    from .routes.main import main

    app.register_blueprint(main)
    return app
