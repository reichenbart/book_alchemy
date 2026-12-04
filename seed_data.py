"""Seed the library with authors and books through the app's own routes.

Every author is posted to /add_author and every book to /add_book, exactly
as if you filled in the forms in the browser, so the same validation applies.

Run once with:  python seed_data.py
"""

from app import app
from data_models import Author, Book

# (name, birth date, date of death, [(isbn, title, publication year), ...])
SEED = [
    ("George Orwell", "1903-06-25", "1950-01-21", [
        ("9780451524935", "1984", "1949"),
        ("9780451526342", "Animal Farm", "1945"),
    ]),
    ("Jane Austen", "1775-12-16", "1817-07-18", [
        ("9780141439518", "Pride and Prejudice", "1813"),
    ]),
    ("J.R.R. Tolkien", "1892-01-03", "1973-09-02", [
        ("9780547928227", "The Hobbit", "1937"),
    ]),
    ("Frank Herbert", "1920-10-08", "1986-02-11", [
        ("9780441172719", "Dune", "1965"),
    ]),
    ("Mary Shelley", "1797-08-30", "1851-02-01", [
        ("9780141439471", "Frankenstein", "1818"),
    ]),
    ("Haruki Murakami", "1949-01-12", "", [
        ("9780375704024", "Norwegian Wood", "1987"),
    ]),
]


def seed():
    """Post every author and book in SEED to the app's routes."""
    with app.app_context():
        if Author.query.first():
            print("The library already has data – nothing to seed.")
            return

    client = app.test_client()
    for name, born, died, books in SEED:
        client.post(
            "/add_author",
            data={"name": name, "birthdate": born, "date_of_death": died},
        )
        with app.app_context():
            author_id = Author.query.filter_by(name=name).one().id

        for isbn, title, year in books:
            client.post(
                "/add_book",
                data={
                    "isbn": isbn,
                    "title": title,
                    "publication_year": year,
                    "author_id": author_id,
                },
            )

    with app.app_context():
        print(
            f"The library now has {Author.query.count()} authors "
            f"and {Book.query.count()} books."
        )


if __name__ == "__main__":
    seed()
