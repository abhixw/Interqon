import io
import re

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class PdfError(ValueError):
    """A problem with the uploaded file that the user can fix."""


def normalise(text: str) -> str:
    text = text.replace(" ", " ").replace("•", "•")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_text(data: bytes, *, max_pages: int, max_chars: int) -> tuple[str, int]:
    if not data.startswith(b"%PDF-"):
        raise PdfError("That file isn't a PDF. Export your resume as PDF and upload it again.")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                if not reader.decrypt(""):
                    raise PdfError("This PDF is password-protected. Remove the password and upload it again.")
            except PdfError:
                raise
            except Exception as exc:
                raise PdfError("This PDF is password-protected. Remove the password and upload it again.") from exc
        pages = len(reader.pages)
        if pages == 0:
            raise PdfError("This PDF has no pages.")
        if pages > max_pages:
            raise PdfError(f"This PDF has {pages} pages. Resumes can be at most {max_pages} pages.")
        parts = [(page.extract_text() or "") for page in reader.pages]
    except PdfError:
        raise
    except (PdfReadError, Exception) as exc:  # pypdf raises a variety of errors on damaged files
        raise PdfError("This PDF couldn't be read. It may be damaged; try exporting it again.") from exc

    text = normalise("\n".join(parts))
    if len(re.sub(r"\W", "", text)) < 80:
        raise PdfError(
            "No text could be read from this PDF. It looks like a scanned image. "
            "Upload a PDF exported from a word processor so the text can be read."
        )
    return text[:max_chars], pages
