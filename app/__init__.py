from flask import Flask, redirect, url_for
from .config import Config
from .extensions import mysql, login_manager


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Init extensions
    mysql.init_app(app)
    login_manager.init_app(app)

    # Register blueprints
    from .blueprints.auth import auth_bp
    from .blueprints.dashboard import dashboard_bp
    from .blueprints.customers import customers_bp
    from .blueprints.orders import orders_bp
    from .blueprints.payments import payments_bp
    from .blueprints.delivery import delivery_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(delivery_bp)

    # Root redirect
    @app.route('/')
    def home():
        return redirect(url_for('dashboard.index'))

    return app