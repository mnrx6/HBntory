"""HBntory Backoffice application."""

from flask import Flask, render_template

app = Flask(__name__)


@app.route("/")
@app.route("/login")
def login():
    """Display the login page."""
    return render_template("login.html")
