from flask import Flask
import os
import config

def create_app():
    """Factory to create the Flask application."""
    app = Flask(__name__)

    # Configure logging to console and file
    import logging
    log_file_path = os.path.join(config.BASE_DIR, 'app.log')
    file_handler = logging.FileHandler(log_file_path)
    file_handler.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
    file_handler.setFormatter(formatter)
    if not app.logger.handlers:
        app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    # Load configuration values from config.py
    app.config.from_object(config)

    # Ensure required directories exist
    for folder in (app.config["UPLOAD_FOLDER"], app.config["SPLIT_FOLDER"], app.config["MERGE_FOLDER"]):
        os.makedirs(folder, exist_ok=True)

    # Register blueprints (routes are defined in app.routes)
    from .routes import bp
    app.register_blueprint(bp)
    # Register new pdf_toolkit blueprint for extended features
    from .pdf_toolkit import pdf_toolkit
    app.register_blueprint(pdf_toolkit)

    return app
