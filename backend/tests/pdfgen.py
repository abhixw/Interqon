"""Build small text PDFs for tests and samples (no external dependencies)."""


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(lines: list[str]) -> bytes:
    body = " ".join(f"({_esc(line)}) Tj T*" for line in lines)
    content = f"BT /F1 10 Tf 50 800 Td 13 TL {body} ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(content.encode('latin-1'))} >>\nstream\n{content}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


SAMPLE_RESUME = [
    "Priya Sharma - priya@example.com",
    "Skills: Python, JavaScript, SQL, FastAPI, React, PostgreSQL, Redis, Docker, Git",
    "Experience",
    "Backend Intern, Acme Payments (May 2025 - Jul 2025)",
    "Built REST APIs in FastAPI for the refunds dashboard used by the support team.",
    "Reduced report generation time from 40 seconds to 3 seconds using Redis caching.",
    "Projects",
    "StudyBuddy - a note sharing platform for students",
    "Built with React frontend and FastAPI backend with PostgreSQL database.",
    "Implemented JWT authentication and role based access for teachers and students.",
    "Used Celery with Redis for sending email reminders in the background.",
    "Achievements",
    "Winner, Smart India Hackathon 2024 (software edition)",
    "Certifications",
    "AWS Certified Cloud Practitioner",
    "Education",
    "B.E. Computer Science, City Engineering College, 2026",
]
