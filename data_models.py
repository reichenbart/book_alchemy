"""Database models for the Book Alchemy digital library."""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Author(db.Model):
    """An author who has written one or more books."""

    __tablename__ = "authors"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(120), nullable=False)
    birth_date = db.Column(db.Date)
    date_of_death = db.Column(db.Date)

    # cascade="all, delete-orphan": deleting an author also deletes ALL of
    # their books (Bonus #3).
    books = db.relationship(
        "Book", back_populates="author", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Author id={self.id} name={self.name!r}>"

    def __str__(self):
        return self.name


class Book(db.Model):
    """A book in the library, linked to exactly one author."""

    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    isbn = db.Column(db.String(13), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    publication_year = db.Column(db.Integer)
    author_id = db.Column(
        db.Integer, db.ForeignKey("authors.id"), nullable=False
    )
    rating = db.Column(db.Integer)  # 1–10, None = not rated yet (Bonus #4)

    author = db.relationship("Author", back_populates="books")

    def cover_url(self, size="M"):
        """Cover from the Open Library Covers API (404 if there is none)."""
        return (
            f"https://covers.openlibrary.org/b/isbn/{self.isbn}-{size}.jpg"
            "?default=false"
        )

    @property
    def openlibrary_url(self):
        """Link to the book's page on Open Library."""
        return f"https://openlibrary.org/isbn/{self.isbn}"

    def __repr__(self):
        return f"<Book id={self.id} title={self.title!r} isbn={self.isbn}>"

    def __str__(self):
        year = f" ({self.publication_year})" if self.publication_year else ""
        return f"{self.title}{year}"
