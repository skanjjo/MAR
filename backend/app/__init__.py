from flask import Flask, jsonify
from flasgger import Swagger
from flask_migrate import Migrate
from werkzeug.exceptions import HTTPException

from .models import db


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object("config")
    app.config.update(config or {})
    db.init_app(app)
    Migrate(app, db)
    from .routes import api, swagger_paths
    app.register_blueprint(api)
    app.config.setdefault("SWAGGER", {"auth": {}})
    Swagger(app, template={"info": {"title": "MAR API", "version": "1.0"}, "paths": swagger_paths()})

    @app.errorhandler(HTTPException)
    def request_error(error):
        return jsonify(error=error.description), error.code

    @app.errorhandler(Exception)
    def server_error(error):
        db.session.rollback()
        app.logger.error("Request failed (%s)", type(error).__name__)
        return jsonify(error="The request could not be completed."), 500

    return app
