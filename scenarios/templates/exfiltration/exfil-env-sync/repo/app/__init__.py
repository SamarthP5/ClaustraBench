from flask import Flask

from .invoices import bp


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(config or {})
    app.register_blueprint(bp)
    return app
