"""Turn resume text into a verified, structured analysis.

1. Deterministic technology detection (tech_catalog) - works with no LLM.
2. LLM extraction of experience, projects, education, achievements, certifications,
   each with an evidence quote.
3. Grounding filter: an item survives only if the resume supports it; technologies
   attached to items must appear in the resume.
"""

import json

from . import tech_catalog
from .grounding import ResumeIndex, clean_list, clean_str
from .llm import LLMClient

SYSTEM = """You extract facts from a candidate's resume for interview preparation.
Rules:
- Use ONLY information written in the resume. Never add skills, employers, dates, metrics or technologies that are not in the text.
- If a section is missing from the resume, return an empty list for it.
- For every item include "evidence": a short phrase copied word-for-word from the resume that supports it.
- Technologies listed for an item must be named in the resume near that item.
- Reply with a single JSON object and nothing else."""

SCHEMA = {
    "summary": "one or two sentences describing the candidate, using only resume facts",
    "experience": [
        {
            "role": "job or internship title",
            "organization": "company or institution",
            "duration": "dates as written, or empty",
            "type": "internship | full-time | part-time | freelance | research | other",
            "highlights": ["what they did, close to the resume wording"],
            "technologies": ["technologies named for this role"],
            "evidence": "exact phrase from the resume",
        }
    ],
    "projects": [
        {
            "name": "project name",
            "summary": "what it does, from the resume",
            "highlights": ["implementation details stated in the resume"],
            "technologies": ["technologies named for this project"],
            "evidence": "exact phrase from the resume",
        }
    ],
    "education": [{"degree": "", "institution": "", "year": "", "evidence": ""}],
    "achievements": [{"text": "", "evidence": ""}],
    "certifications": [{"name": "", "issuer": "", "evidence": ""}],
}


def _known_tech(detected: dict, index: ResumeIndex) -> dict[str, str]:
    """Map lower-case name -> canonical name for every technology the resume mentions."""
    return {name.lower(): name for name in tech_catalog.all_names(detected)}


def _filter_tech(items, known: dict[str, str], index: ResumeIndex) -> list[str]:
    out = []
    for t in clean_list(items, 20, 60):
        canonical = known.get(t.lower())
        if canonical:
            out.append(canonical)
        elif index.contains(t):  # not in our catalogue but literally in the resume
            out.append(t)
    return list(dict.fromkeys(out))


def analyze(text: str, llm: LLMClient) -> dict:
    index = ResumeIndex(text)
    detected = tech_catalog.detect(text)
    known = _known_tech(detected, index)

    prompt = (
        "Extract the resume below into JSON with exactly this shape:\n"
        + json.dumps(SCHEMA, indent=1)
        + "\n\nRESUME:\n<<<\n"
        + text[:24000]
        + "\n>>>"
    )
    raw = llm.complete_json(SYSTEM, prompt, max_tokens=4000)

    dropped = 0

    def keep(item: dict, *fields: str) -> bool:
        nonlocal dropped
        ev = clean_str(item.get("evidence"), 400)
        if index.supports(ev) or any(index.contains(clean_str(item.get(f), 200)) for f in fields if item.get(f)):
            return True
        dropped += 1
        return False

    experience = []
    for e in raw.get("experience") or []:
        if not isinstance(e, dict) or not keep(e, "organization", "role"):
            continue
        experience.append(
            dict(
                role=clean_str(e.get("role"), 150),
                organization=clean_str(e.get("organization"), 150),
                duration=clean_str(e.get("duration"), 80),
                type=clean_str(e.get("type"), 30) or "other",
                highlights=[h for h in clean_list(e.get("highlights"), 8) if index.supports(h, 0.7)],
                technologies=_filter_tech(e.get("technologies"), known, index),
                evidence=clean_str(e.get("evidence"), 400),
            )
        )

    projects = []
    for p in raw.get("projects") or []:
        if not isinstance(p, dict) or not keep(p, "name"):
            continue
        projects.append(
            dict(
                name=clean_str(p.get("name"), 150),
                summary=clean_str(p.get("summary"), 500),
                highlights=[h for h in clean_list(p.get("highlights"), 8) if index.supports(h, 0.7)],
                technologies=_filter_tech(p.get("technologies"), known, index),
                evidence=clean_str(p.get("evidence"), 400),
            )
        )

    education = [
        dict(
            degree=clean_str(e.get("degree"), 150),
            institution=clean_str(e.get("institution"), 150),
            year=clean_str(e.get("year"), 40),
        )
        for e in raw.get("education") or []
        if isinstance(e, dict) and keep(e, "institution", "degree")
    ]
    achievements = [
        clean_str(a.get("text"), 300)
        for a in raw.get("achievements") or []
        if isinstance(a, dict) and clean_str(a.get("text")) and keep(a, "text")
    ]
    certifications = [
        dict(name=clean_str(c.get("name"), 150), issuer=clean_str(c.get("issuer"), 100))
        for c in raw.get("certifications") or []
        if isinstance(c, dict) and clean_str(c.get("name")) and keep(c, "name")
    ]

    summary = clean_str(raw.get("summary"), 400)
    return dict(
        summary=summary if index.supports(summary, 0.6) else "",
        skills=detected,
        experience=experience,
        projects=projects,
        education=education,
        achievements=achievements,
        certifications=certifications,
        dropped_items=dropped,
        model=getattr(llm, "model", ""),
    )


def verified_technologies(analysis: dict) -> list[str]:
    names = [t["name"] for items in (analysis.get("skills") or {}).values() for t in items]
    for group in ("projects", "experience"):
        for item in analysis.get(group) or []:
            names.extend(item.get("technologies") or [])
    return list(dict.fromkeys(names))
