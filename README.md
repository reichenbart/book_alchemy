# Book Alchemy

A digital library built with Flask and Flask-SQLAlchemy.

## Features

- Add authors and books (the cover is loaded from Open Library using the ISBN)
- Search by title, author or ISBN; sort by title, author, year or your rating
- Detail pages for every book and author
- Rate books from 1 to 10
- Delete a book (its author is removed too if they have no books left)
- Delete an author together with all of their books
- "What to read next": OpenAI suggests a new book based on your library and ratings

## Setup

```bash
pip install -r requirements.txt
python seed_data.py   # optional: adds 6 authors and 7 books via the app's routes
python app.py         # open http://127.0.0.1:5000
```

## Book recommendations with OpenAI

1. Create an API key at https://platform.openai.com/api-keys
2. Create a file named `.env` next to `app.py` and add this line: `OPENAI_API_KEY=your_key_here`
3. Restart the app and open "What to read next"

`.env` is listed in `.gitignore`, so the key is never committed.
The default model is `gpt-6-luna` (OpenAI's cheapest text model); set `OPENAI_MODEL` in `.env` to use another one.
