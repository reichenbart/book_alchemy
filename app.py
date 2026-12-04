"""Book Alchemy – a small digital library built with Flask-SQLAlchemy."""

import os
from datetime import date, datetime

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy  # noqa: F401 (required by assignment)
from sqlalchemy import func, or_

from ai_recommender import RecommendationError, get_recommendation
from data_models import db, Author, Book

load_dotenv()  # reads OPENAI_API_KEY (and SECRET_KEY) from .env

app = Flask(__name__)

# Absolute path, so the database is found from any working directory.
basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"sqlite:///{os.path.join(basedir, 'data/library.sqlite')}"
)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")

db.init_app(app)

SORT_OPTIONS = {
    "title": (func.lower(Book.title),),
    "author": (func.lower(Author.name), func.lower(Book.title)),
    "year": (Book.publication_year.desc(), func.lower(Book.title)),
    # rated books first (best first), unrated ones at the end
    "rating": (
        Book.rating.is_(None),
        Book.rating.desc(),
        func.lower(Book.title),
    ),
}


def parse_date(value):
    """Turn 'YYYY-MM-DD' from an HTML date input into a date (or None)."""
    value = (value or "").strip()
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


def normalize_isbn(value):
    """Strip spaces/hyphens and upper-case a trailing 'x'."""
    return (value or "").replace("-", "").replace(" ", "").upper()


def is_valid_isbn(isbn):
    """Accept ISBN-10 (last char may be X) or ISBN-13."""
    if len(isbn) == 13:
        return isbn.isdigit()
    if len(isbn) == 10:
        return isbn[:9].isdigit() and (isbn[9].isdigit() or isbn[9] == "X")
    return False


def parse_rating(value):
    """'' -> None, '1'..'10' -> int; anything else raises ValueError."""
    value = (value or "").strip()
    if not value:
        return None
    rating = int(value)
    if not 1 <= rating <= 10:
        raise ValueError("rating out of range")
    return rating


@app.template_filter("nice_date")
def nice_date(value):
    """date(1903, 6, 25) -> '25 June 1903'."""
    return f"{value.day} {value:%B %Y}" if value else ""


@app.context_processor
def inject_library_size():
    """Make the number of books available in every template (footer)."""
    return {"library_size": Book.query.count()}


@app.route("/")
def home():
    """List all books, with optional sorting and keyword search."""
    sort = request.args.get("sort", "title")
    if sort not in SORT_OPTIONS:
        sort = "title"
    search = request.args.get("q", "").strip()

    query = Book.query.join(Author)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Book.title.ilike(pattern),
                Author.name.ilike(pattern),
                Book.isbn.ilike(pattern),
            )
        )
    books = query.order_by(*SORT_OPTIONS[sort]).all()

    return render_template(
        "home.html", books=books, sort=sort, search=search
    )


@app.route("/add_author", methods=["GET", "POST"])
def add_author():
    """Show the add-author form and save a new author."""
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        try:
            birth_date = parse_date(request.form.get("birthdate"))
            date_of_death = parse_date(request.form.get("date_of_death"))
        except ValueError:
            flash("Please enter valid dates.", "error")
            return render_template("add_author.html", form=request.form), 400

        error = None
        if not name:
            error = "The author's name is required."
        elif birth_date and birth_date > date.today():
            error = "The birth date can't be in the future."
        elif birth_date and date_of_death and date_of_death < birth_date:
            error = "The date of death can't be before the birth date."

        if error:
            flash(error, "error")
            return render_template("add_author.html", form=request.form), 400

        author = Author(
            name=name, birth_date=birth_date, date_of_death=date_of_death
        )
        db.session.add(author)
        db.session.commit()
        flash(f"Author '{author.name}' was added successfully.", "success")
        return redirect(url_for("add_author"))

    # GET: query parameters pre-fill the form (used by the recommendation)
    return render_template("add_author.html", form=request.args)


@app.route("/add_book", methods=["GET", "POST"])
def add_book():
    """Show the add-book form (with an author dropdown) and save a book."""
    authors = Author.query.order_by(func.lower(Author.name)).all()

    if request.method == "POST":
        isbn = normalize_isbn(request.form.get("isbn"))
        title = request.form.get("title", "").strip()
        year_raw = request.form.get("publication_year", "").strip()
        author_id = request.form.get("author_id", type=int)

        error = None
        publication_year = None
        rating = None
        if not title:
            error = "The title is required."
        elif not is_valid_isbn(isbn):
            error = "Please enter a valid ISBN-10 or ISBN-13."
        elif Book.query.filter_by(isbn=isbn).first():
            error = f"A book with ISBN {isbn} is already in your library."
        elif author_id is None or db.session.get(Author, author_id) is None:
            error = "Please choose an author."
        elif year_raw:
            try:
                publication_year = int(year_raw)
                if publication_year > date.today().year:
                    error = "The publication year can't be in the future."
            except ValueError:
                error = "The publication year must be a number."
        if error is None:
            try:
                rating = parse_rating(request.form.get("rating"))
            except ValueError:
                error = "The rating must be a number from 1 to 10."

        if error:
            flash(error, "error")
            return render_template(
                "add_book.html", authors=authors, form=request.form
            ), 400

        book = Book(
            isbn=isbn,
            title=title,
            publication_year=publication_year,
            author_id=author_id,
            rating=rating,
        )
        db.session.add(book)
        db.session.commit()
        flash(f"Book '{book.title}' was added successfully.", "success")
        return redirect(url_for("add_book"))

    return render_template(
        "add_book.html", authors=authors, form=request.args
    )


@app.route("/book/<int:book_id>")
def book_detail(book_id):
    """Detail page for one book (Bonus #2)."""
    book = db.get_or_404(Book, book_id)
    more_by_author = [b for b in book.author.books if b.id != book.id]
    return render_template(
        "book_detail.html", book=book, more_by_author=more_by_author
    )


@app.route("/author/<int:author_id>")
def author_detail(author_id):
    """Detail page for one author with all of their books (Bonus #2)."""
    author = db.get_or_404(Author, author_id)
    books = sorted(
        author.books,
        key=lambda b: (b.publication_year is None, b.publication_year or 0),
    )
    return render_template("author_detail.html", author=author, books=books)


@app.route("/book/<int:book_id>/rate", methods=["POST"])
def rate_book(book_id):
    """Set (or clear) a book's 1–10 rating (Bonus #4)."""
    book = db.get_or_404(Book, book_id)
    try:
        book.rating = parse_rating(request.form.get("rating"))
    except ValueError:
        flash("The rating must be a number from 1 to 10.", "error")
        return redirect(url_for("book_detail", book_id=book.id))

    db.session.commit()
    if book.rating:
        flash(f"You rated '{book.title}' {book.rating}/10.", "success")
    else:
        flash(f"The rating for '{book.title}' was removed.", "success")
    return redirect(url_for("book_detail", book_id=book.id))


@app.route("/book/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    """Delete a book; also delete its author if no other books are left."""
    book = db.get_or_404(Book, book_id)
    author = book.author
    title = book.title  # read before the commit expires the deleted object

    db.session.delete(book)
    db.session.commit()

    message = f"Book '{title}' was deleted successfully."
    if not author.books:
        db.session.delete(author)
        db.session.commit()
        message += (
            f" Author '{author.name}' had no other books and was removed too."
        )

    flash(message, "success")
    return redirect(url_for("home"))


@app.route("/author/<int:author_id>/delete", methods=["POST"])
def delete_author(author_id):
    """Delete an author AND all of their books (Bonus #3, via cascade)."""
    author = db.get_or_404(Author, author_id)
    name = author.name  # read before the commit expires the deleted object
    book_count = len(author.books)

    db.session.delete(author)  # cascade="all, delete-orphan" removes books
    db.session.commit()

    books_text = "1 book" if book_count == 1 else f"{book_count} books"
    flash(
        f"Author '{name}' was deleted successfully, "
        f"together with {books_text}.",
        "success",
    )
    return redirect(url_for("home"))


@app.route("/recommend", methods=["GET", "POST"])
def recommend():
    """Ask OpenAI for a book recommendation based on the library."""
    books = Book.query.join(Author).order_by(func.lower(Book.title)).all()
    recommendation = None
    error = None
    author_in_library = None

    if request.method == "POST":
        try:
            recommendation = get_recommendation(books)
        except RecommendationError as exc:
            error = str(exc)
        else:
            author_in_library = Author.query.filter(
                func.lower(Author.name) == recommendation["author"].lower()
            ).first()

    return render_template(
        "recommend.html",
        books=books,
        rated_count=sum(1 for book in books if book.rating),
        recommendation=recommendation,
        author_in_library=author_in_library,
        error=error,
    )


@app.errorhandler(404)
def not_found(_error):
    """Show a friendly page for unknown URLs, books and authors."""
    return render_template("404.html"), 404



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
