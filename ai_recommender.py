"""Book recommendations powered by OpenAI (Responses API) – Bonus #5.

Needs OPENAI_API_KEY in the environment or in a .env file next to app.py.
Optionally set OPENAI_MODEL to use a different model.
"""

import json
import os

import openai

DEFAULT_MODEL = "gpt-6-luna"  # OpenAI's cheapest text model

SYSTEM_PROMPT = (
    "You are a warm, well-read librarian. You recommend books based on what "
    "a reader already owns and how they rated it. You only recommend real, "
    "published books, and never a book the reader already has."
)

# Structured output: the model must answer with exactly this JSON shape.
RECOMMENDATION_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "author": {"type": "string"},
        "year": {"type": "integer"},
        "reason": {
            "type": "string",
            "description": "2-3 sentences on why it fits the reader's "
                           "taste, referring to their books",
        },
        "alternatives": {
            "type": "array",
            "description": "Two more books worth a look",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "author": {"type": "string"},
                },
                "required": ["title", "author"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["title", "author", "year", "reason", "alternatives"],
    "additionalProperties": False,
}


class RecommendationError(Exception):
    """No recommendation could be generated (the message is user-facing)."""


def build_prompt(books):
    """Describe the user's library (with ratings) and ask for one book."""
    lines = []
    for book in books:
        year = f", {book.publication_year}" if book.publication_year else ""
        rating = f"rated {book.rating}/10" if book.rating else "not rated"
        lines.append(
            f'- "{book.title}" by {book.author.name}{year} — {rating}'
        )

    return (
        "Here are the books in my library:\n"
        + "\n".join(lines)
        + "\n\nRecommend ONE book I should read next that is NOT in this "
        "list. Give highly rated books the most weight and steer away from "
        "what I rated low. Also name two alternatives."
    )


def get_recommendation(books):
    """Ask OpenAI for a recommendation based on `books`. Returns a dict."""
    if not books:
        raise RecommendationError(
            "Add a few books first, so the AI knows your taste."
        )
    if not os.environ.get("OPENAI_API_KEY"):
        raise RecommendationError(
            "No OpenAI API key found. Put OPENAI_API_KEY=... into a .env "
            "file next to app.py and restart the app."
        )

    try:
        response = openai.OpenAI().responses.create(
            model=os.environ.get("OPENAI_MODEL", DEFAULT_MODEL),
            input=[
                {"role": "developer", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_prompt(books)},
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "book_recommendation",
                    "schema": RECOMMENDATION_SCHEMA,
                    "strict": True,
                }
            },
        )
    except openai.OpenAIError as exc:  # invalid key, network, rate limit …
        raise RecommendationError(
            f"OpenAI couldn't be reached: {exc}"
        ) from exc

    try:
        # The strict schema guarantees the shape; a refusal is not JSON.
        return json.loads(response.output_text)
    except json.JSONDecodeError as exc:
        raise RecommendationError(
            "The AI's answer couldn't be read. Please try again."
        ) from exc
