from flask import Flask
from flask_cors import CORS
from app.config import config

cors = CORS()


def create_app(config_name="default"):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    cors.init_app(app, resources={r"/api/*": {"origins": "*"}})

    from app.api import api_bp

    app.register_blueprint(api_bp, url_prefix="/api")

    from app.errors import register_error_handlers

    register_error_handlers(app)

    return app
