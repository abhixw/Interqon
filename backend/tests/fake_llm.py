"""Deterministic stand-in for the LLM provider, including deliberately ungrounded output."""


class FakeLLM:
    model = "fake-model"

    def __init__(self):
        self.calls: list[str] = []

    def complete_json(self, system: str, user: str, *, max_tokens: int = 4000) -> dict:
        if "extract facts" in system:
            self.calls.append("analyze")
            return {
                "summary": "Computer science student with backend internship experience at Acme Payments.",
                "experience": [
                    {
                        "role": "Backend Intern",
                        "organization": "Acme Payments",
                        "duration": "May 2025 - Jul 2025",
                        "type": "internship",
                        "highlights": [
                            "Built REST APIs in FastAPI for the refunds dashboard",
                            "Led a team of 20 engineers at Google",  # invented: must be dropped
                        ],
                        "technologies": ["FastAPI", "Redis", "Kubernetes"],  # Kubernetes is invented
                        "evidence": "Backend Intern, Acme Payments",
                    },
                    {  # an employer that doesn't exist in the resume
                        "role": "SDE",
                        "organization": "Microsoft",
                        "duration": "2024",
                        "type": "full-time",
                        "highlights": [],
                        "technologies": [],
                        "evidence": "Software engineer at Microsoft building Azure",
                    },
                ],
                "projects": [
                    {
                        "name": "StudyBuddy",
                        "summary": "A note sharing platform for students",
                        "highlights": ["Implemented JWT authentication and role based access"],
                        "technologies": ["React", "FastAPI", "PostgreSQL", "Celery", "MongoDB"],
                        "evidence": "StudyBuddy - a note sharing platform for students",
                    },
                    {
                        "name": "CryptoTrader",
                        "summary": "High frequency trading bot",
                        "highlights": [],
                        "technologies": ["Rust"],
                        "evidence": "Built a high frequency crypto trading bot in Rust",
                    },
                ],
                "education": [{"degree": "B.E. Computer Science", "institution": "City Engineering College", "year": "2026", "evidence": "B.E. Computer Science, City Engineering College"}],
                "achievements": [
                    {"text": "Winner, Smart India Hackathon 2024", "evidence": "Winner, Smart India Hackathon 2024"},
                    {"text": "Google Code Jam finalist", "evidence": "Google Code Jam finalist 2023"},
                ],
                "certifications": [{"name": "AWS Certified Cloud Practitioner", "issuer": "AWS", "evidence": "AWS Certified Cloud Practitioner"}],
            }
        if "senior technical interviewer" in system:
            self.calls.append("generate")
            n = len([c for c in self.calls if c == "generate"])
            return {
                "questions": [
                    {
                        "category": "project",
                        "difficulty": "Medium",
                        "question": f"How did you design JWT authentication and role based access in StudyBuddy? (run {n})",
                        "grounding": "resume",
                        "evidence": "Implemented JWT authentication and role based access for teachers and students.",
                        "technologies": ["FastAPI", "React"],
                        "rationale": "Checks depth of the auth implementation.",
                        "follow_ups": ["Where did you store the token?", "How do you revoke it?"],
                    },
                    {
                        "category": "technology",
                        "difficulty": "Easy",
                        "question": f"What problem does Redis caching solve in your report generation work? (run {n})",
                        "grounding": "resume",
                        "evidence": "Reduced report generation time from 40 seconds to 3 seconds using Redis caching.",
                        "technologies": ["Redis"],
                        "rationale": "Basic caching fundamentals.",
                        "follow_ups": ["What was your cache invalidation strategy?"],
                    },
                    {  # claims resume grounding with made-up evidence -> relabelled inferred
                        "category": "cross_tech",
                        "difficulty": "Hard",
                        "question": f"How does your React frontend talk to the FastAPI backend securely? (run {n})",
                        "grounding": "resume",
                        "evidence": "Deployed a GraphQL gateway in front of twelve microservices",
                        "technologies": ["React", "FastAPI"],
                        "rationale": "Connects two technologies.",
                        "follow_ups": ["How is CORS configured?"],
                    },
                    {  # technology not in the resume -> dropped
                        "category": "technology",
                        "difficulty": "Hard",
                        "question": "How do you configure Kubernetes autoscaling for your services?",
                        "grounding": "inferred",
                        "evidence": "",
                        "technologies": ["Kubernetes"],
                        "rationale": "",
                        "follow_ups": [],
                    },
                    {  # invalid category -> dropped
                        "category": "trivia",
                        "difficulty": "Easy",
                        "question": "What is your favourite colour and why?",
                        "grounding": "inferred",
                        "evidence": "",
                        "technologies": [],
                        "follow_ups": [],
                    },
                ]
            }
        if "candidate just answered" in system:
            self.calls.append("follow_ups")
            return {"follow_ups": ["You mentioned refresh tokens - where are they stored?", "How do you rotate them?"]}
        raise AssertionError("unexpected prompt")
