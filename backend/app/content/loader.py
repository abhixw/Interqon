"""Load curated content from YAML and upsert it into the database.

Content lives in backend/content/*.yaml, one file per subject. Rows are matched on
stable keys (subject slug, topic slug, question key), so re-seeding after an edit
updates content in place and keeps every user's progress and bookmarks.
"""

import re
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Question, Subject, Topic

CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"

Diff = Literal["Easy", "Medium", "Hard"]


def slugify(text: str, max_len: int = 100) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:max_len].rstrip("-") or "item"


class QuestionSpec(BaseModel):
    q: str
    difficulty: Diff = "Medium"
    answer: str = ""
    example: str = ""
    lang: str = ""
    follow_ups: list[str] = []
    key: str | None = None


class ProblemSpec(BaseModel):
    title: str
    difficulty: Diff
    statement: str
    brute: str
    optimized: str
    algorithm: str
    time: str
    space: str
    code: str = ""
    lang: str = "python"
    follow_ups: list[str] = []
    key: str | None = None


class SqlSpec(BaseModel):
    title: str
    difficulty: Diff
    task: str
    query: str
    explanation: str
    output: str = ""
    follow_ups: list[str] = []
    key: str | None = None


class TopicSpec(BaseModel):
    slug: str | None = None
    title: str
    difficulty: Diff
    overview: str
    explanation: str
    concepts: list[str] = Field(min_length=1)
    questions: list[QuestionSpec] = []
    problems: list[ProblemSpec] = []
    queries: list[SqlSpec] = []
    kind: Literal["concept", "behavioral"] = "concept"

    @model_validator(mode="after")
    def has_questions(self):
        if not (self.questions or self.problems or self.queries):
            raise ValueError(f"topic '{self.title}' has no questions, problems or queries")
        return self


class SubjectSpec(BaseModel):
    slug: str
    name: str
    short_name: str
    description: str
    position: int
    topics: list[TopicSpec] = Field(min_length=1)


def load_specs(directory: Path = CONTENT_DIR) -> list[SubjectSpec]:
    specs = []
    for path in sorted(directory.glob("*.yaml")):
        with path.open(encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        try:
            specs.append(SubjectSpec.model_validate(raw))
        except Exception as exc:  # surface the file name with the validation error
            raise ValueError(f"{path.name}: {exc}") from exc
    slugs = [s.slug for s in specs]
    if len(slugs) != len(set(slugs)):
        raise ValueError("duplicate subject slugs in content")
    return sorted(specs, key=lambda s: s.position)


def _question_rows(t: TopicSpec) -> list[dict]:
    rows: list[dict] = []
    for q in t.questions:
        rows.append(
            dict(
                key=q.key or slugify(q.q),
                kind=t.kind,
                prompt=q.q.strip(),
                answer=q.answer.strip(),
                example=q.example.rstrip(),
                example_lang=q.lang,
                difficulty=q.difficulty,
                follow_ups=q.follow_ups,
                details={},
            )
        )
    for p in t.problems:
        rows.append(
            dict(
                key=p.key or slugify(p.title),
                kind="problem",
                prompt=p.title.strip(),
                answer=p.optimized.strip(),
                example=p.code.rstrip(),
                example_lang=p.lang,
                difficulty=p.difficulty,
                follow_ups=p.follow_ups,
                details=dict(
                    statement=p.statement.strip(),
                    brute=p.brute.strip(),
                    optimized=p.optimized.strip(),
                    algorithm=p.algorithm.strip(),
                    time=p.time.strip(),
                    space=p.space.strip(),
                ),
            )
        )
    for s in t.queries:
        rows.append(
            dict(
                key=s.key or slugify(s.title),
                kind="sql",
                prompt=s.title.strip(),
                answer=s.explanation.strip(),
                example=s.query.rstrip(),
                example_lang="sql",
                difficulty=s.difficulty,
                follow_ups=s.follow_ups,
                details=dict(task=s.task.strip(), output=s.output.rstrip()),
            )
        )
    keys = [r["key"] for r in rows]
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate question keys in topic '{t.title}'")
    return rows


def seed(db: Session, directory: Path = CONTENT_DIR, prune: bool = True) -> dict:
    specs = load_specs(directory)
    stats = dict(subjects=0, topics=0, questions=0)
    seen_subjects = set()
    for spec in specs:
        subject = db.scalar(select(Subject).where(Subject.slug == spec.slug))
        if subject is None:
            subject = Subject(slug=spec.slug)
            db.add(subject)
        subject.name, subject.short_name = spec.name, spec.short_name
        subject.description, subject.position = spec.description.strip(), spec.position
        db.flush()
        seen_subjects.add(subject.id)
        stats["subjects"] += 1

        existing_topics = {t.slug: t for t in db.scalars(select(Topic).where(Topic.subject_id == subject.id))}
        seen_topics = set()
        for pos, t in enumerate(spec.topics):
            slug = t.slug or slugify(t.title)
            if slug in seen_topics:
                raise ValueError(f"duplicate topic slug '{slug}' in {spec.slug}")
            seen_topics.add(slug)
            topic = existing_topics.get(slug) or Topic(subject_id=subject.id, slug=slug)
            if topic.id is None:
                db.add(topic)
            topic.title, topic.difficulty, topic.position = t.title, t.difficulty, pos
            topic.overview, topic.explanation = t.overview.strip(), t.explanation.strip()
            topic.concepts = [c.strip() for c in t.concepts]
            db.flush()
            stats["topics"] += 1

            existing_q = {q.key: q for q in db.scalars(select(Question).where(Question.topic_id == topic.id))}
            rows = _question_rows(t)
            for qpos, row in enumerate(rows):
                q = existing_q.pop(row["key"], None) or Question(topic_id=topic.id)
                if q.id is None:
                    db.add(q)
                for k, v in row.items():
                    setattr(q, k, v)
                q.position = qpos
                stats["questions"] += 1
            if prune:
                for stale in existing_q.values():
                    db.delete(stale)
        if prune:
            for slug, stale in existing_topics.items():
                if slug not in seen_topics:
                    db.delete(stale)
    if prune:
        for stale in db.scalars(select(Subject)):
            if stale.id not in seen_subjects:
                db.delete(stale)
    db.commit()
    return stats
