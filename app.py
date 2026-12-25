from flask import Flask, render_template, redirect, url_for
import requests
import sqlite3
from datetime import datetime

app = Flask(__name__)

DATABASE = "quotes.db"
API_URL = "https://dummyjson.com/quotes/random"


# Create database and table
def init_db():
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quote TEXT UNIQUE,
            author TEXT,
            fetched_at TEXT
        )
    """)

    conn.commit()
    conn.close()


# Fetch random quote from API
def fetch_quote():
    response = requests.get(API_URL, timeout=10)
    response.raise_for_status()

    data = response.json()

    return {
        "quote": data["quote"],
        "author": data["author"]
    }


# Save quote in database
def save_quote(quote, author):
    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        INSERT OR IGNORE INTO history
        (quote, author, fetched_at)
        VALUES (?, ?, ?)
    """, (
        quote,
        author,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


# Get last 10 quotes
def get_history():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    history = conn.execute("""
        SELECT * FROM history
        ORDER BY id DESC
        LIMIT 10
    """).fetchall()

    conn.close()

    return history


# Home page
@app.route("/")
def home():
    return render_template(
        "index.html",
        history=get_history(),
        quote=None,
        error=None
    )


# Generate new quote
@app.route("/generate", methods=["POST"])
def generate():
    quote = None
    error = None

    try:
        quote = fetch_quote()

        save_quote(
            quote["quote"],
            quote["author"]
        )

    except requests.RequestException:
        error = "Unable to fetch a quote. Please try again!"

    except (KeyError, ValueError):
        error = "Invalid response from quote service. Please try again!"

    return render_template(
        "index.html",
        quote=quote,
        history=get_history(),
        error=error
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)