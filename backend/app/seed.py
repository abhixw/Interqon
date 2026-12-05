"""Seed or update curated content: `python -m app.seed`."""

from .content.loader import seed
from .db import SessionLocal


def main() -> None:
    with SessionLocal() as db:
        stats = seed(db)
    print(f"Seeded {stats['subjects']} subjects, {stats['topics']} topics, {stats['questions']} questions.")


if __name__ == "__main__":
    main()
