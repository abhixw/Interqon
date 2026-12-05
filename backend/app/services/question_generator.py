"""Generate personalised interview questions from a verified resume analysis."""

import json
import re

from .grounding import ResumeIndex, clean_list, clean_str
from .llm import LLMClient, LLMError
from .resume_analyzer import verified_technologies

CATEGORIES = {
    "resume": "Resume-based: about the candidate's own internships, roles, experience and achievements.",
    "technology": "Technology-based: interview questions on a technology the resume names (e.g. FastAPI -> FastAPI questions).",
    "project": "Project deep-dive: architecture, technology choices, database design, API design, authentication, performance, scalability, challenges, trade-offs, improvements.",
    "cross_tech": "Cross-technology: how two or more technologies from the resume work together (e.g. React talking to FastAPI, auth between frontend and backend).",
}
DIFFICULTY = {
    "Easy": "definitions and fundamentals",
    "Medium": "implementation and practical understanding",
    "Hard": "architecture, debugging, optimisation and trade-offs",
}

SYSTEM = """You are a senior technical interviewer preparing questions for one specific candidate.
Ground rules:
- Base every question on the resume and the verified analysis provided. Never invent projects, employers, metrics, features or technologies.
- Mentioning a technology is not proof the candidate built something with it. Phrase questions so they let the candidate show depth ("Your resume lists Redis. Where did you use it, and why?") rather than assuming implementation details the resume doesn't state.
- Only reference technologies from the VERIFIED TECHNOLOGIES list.
- "grounding" is "resume" when the question is about something the resume states; give the supporting phrase, copied word-for-word from the resume, as "evidence". Use "inferred" for questions about related fundamentals the resume implies but doesn't state (e.g. general PostgreSQL indexing because PostgreSQL is listed); then "evidence" names what in the resume prompted it.
- Each question gets 2-3 follow-ups an interviewer would ask next.
- Questions must be specific, one or two sentences, and not repeat each other.
- Reply with a single JSON object and nothing else."""

OUTPUT_SHAPE = {
    "questions": [
        {
            "category": "resume | technology | project | cross_tech",
            "difficulty": "Easy | Medium | Hard",
            "question": "the interview question",
            "grounding": "resume | inferred",
            "evidence": "exact phrase from the resume",
            "technologies": ["names from VERIFIED TECHNOLOGIES"],
            "rationale": "one sentence: why an interviewer would ask this",
            "follow_ups": ["follow-up 1", "follow-up 2"],
        }
    ]
}


def _plan(categories: list[str], difficulties: list[str], count: int) -> str:
    lines = []
    per_cat, extra = divmod(count, len(categories))
    for i, c in enumerate(categories):
        n = per_cat + (1 if i < extra else 0)
        if n:
            lines.append(f"- {n} x {c}: {CATEGORIES[c]}")
    diffs = ", ".join(f"{d} ({DIFFICULTY[d]})" for d in difficulties)
    lines.append(f"Spread difficulty across: {diffs}.")
    return "\n".join(lines)


def _compact_analysis(analysis: dict) -> dict:
    return {k: analysis.get(k) for k in ("summary", "experience", "projects", "achievements", "certifications")}


def _norm_q(q: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", q.lower()).strip()


def _match_tech(names, verified: dict[str, str]) -> list[str]:
    out = []
    for n in clean_list(names, 8, 60):
        if n.lower() in verified:
            out.append(verified[n.lower()])
    return list(dict.fromkeys(out))


def generate(
    *,
    text: str,
    analysis: dict,
    categories: list[str],
    difficulties: list[str],
    count: int,
    focus: str,
    llm: LLMClient,
    avoid: list[str] | None = None,
) -> list[dict]:
    index = ResumeIndex(text)
    verified_list = verified_technologies(analysis)
    verified = {t.lower(): t for t in verified_list}

    if "project" in categories and not analysis.get("projects"):
        categories = [c for c in categories if c != "project"] or ["technology"]
    if "cross_tech" in categories and len(verified_list) < 2:
        categories = [c for c in categories if c != "cross_tech"] or ["technology"]

    parts = [
        f"Write {count} interview questions for this candidate.",
        _plan(categories, difficulties, count),
    ]
    if focus.strip():
        parts.append(f"The candidate wants extra focus on: {focus.strip()[:200]} (only where the resume supports it).")
    if avoid:
        parts.append("Do not repeat or closely rephrase these earlier questions:\n" + "\n".join(f"- {q}" for q in avoid[:40]))
    parts += [
        "VERIFIED TECHNOLOGIES: " + (", ".join(verified_list) or "(none detected)"),
        "VERIFIED ANALYSIS:\n" + json.dumps(_compact_analysis(analysis), ensure_ascii=False)[:9000],
        "RESUME TEXT:\n<<<\n" + text[:14000] + "\n>>>",
        "Return JSON with exactly this shape:\n" + json.dumps(OUTPUT_SHAPE, indent=1),
    ]
    raw = llm.complete_json(SYSTEM, "\n\n".join(parts), max_tokens=6000)

    out, seen = [], {_norm_q(q) for q in (avoid or [])}
    for item in raw.get("questions") or []:
        if not isinstance(item, dict):
            continue
        q = clean_str(item.get("question"), 600)
        cat = item.get("category")
        diff = item.get("difficulty")
        if not q or len(q) < 15 or cat not in categories or diff not in DIFFICULTY:
            continue
        key = _norm_q(q)
        if key in seen:
            continue
        seen.add(key)
        evidence = clean_str(item.get("evidence"), 400)
        grounding = "resume" if item.get("grounding") == "resume" and index.supports(evidence) else "inferred"
        techs = _match_tech(item.get("technologies"), verified)
        # Drop questions that lean on a technology the resume never mentions.
        named_unverified = [
            t for t in clean_list(item.get("technologies"), 8, 60) if t.lower() not in verified and not index.contains(t)
        ]
        if named_unverified and not techs:
            continue
        out.append(
            dict(
                category=cat,
                difficulty=diff,
                question=q,
                grounding=grounding,
                evidence=evidence if grounding == "resume" or index.supports(evidence, 0.6) else "",
                rationale=clean_str(item.get("rationale"), 300),
                technologies=techs,
                follow_ups=clean_list(item.get("follow_ups"), 4, 300),
            )
        )
        if len(out) >= count:
            break
    if not out:
        raise LLMError("The AI didn't return any usable questions. Try generating again.")
    return out


FOLLOW_UP_SYSTEM = """You are a technical interviewer. The candidate just answered a question.
Write 3 follow-up questions that probe their answer: test claims they made, ask for specifics,
trade-offs or edge cases, and check consistency with their resume. Do not introduce technologies
that appear in neither the answer nor the resume. Reply with JSON: {"follow_ups": ["...", "...", "..."]}"""


def follow_ups_for_answer(*, question: str, answer: str, resume_text: str, llm: LLMClient) -> list[str]:
    prompt = (
        f"QUESTION:\n{question}\n\nCANDIDATE'S ANSWER:\n<<<\n{answer[:5000]}\n>>>\n\n"
        f"RESUME (for context):\n<<<\n{resume_text[:8000]}\n>>>"
    )
    raw = llm.complete_json(FOLLOW_UP_SYSTEM, prompt, max_tokens=800)
    items = clean_list(raw.get("follow_ups"), 4, 300)
    if not items:
        raise LLMError("The AI didn't return follow-up questions. Try again.")
    return items
