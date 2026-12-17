"""HBntory Backoffice application."""

from flask import Flask

app = Flask(__name__)


@app.route("/")
def home():
    """Display the home page."""
    return "Welcome to HBntory"
