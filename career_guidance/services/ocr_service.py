"""OCR / slip parsing for Grade 12 results (images + digital PDFs)."""

from __future__ import annotations

import re
from pathlib import Path

from django.conf import settings

from .career_data import get_supported_subjects
from .subjects import SUBJECT_ALIASES

NOISE_WORDS = {
    "grade",
    "grades",
    "subject",
    "subjects",
    "result",
    "results",
    "candidate",
    "name",
    "examination",
    "council",
    "zambia",
    "ecz",
    "level",
    "certificate",
    "statement",
    "page",
    "total",
    "points",
    "aggregate",
    "standard",
    "number",
    "recorded",
    "passed",
    "centre",
    "center",
    "year",
    "slip",
}

# ECZ slips often print the grade in words (ONE … NINE)
WORD_TO_GRADE = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
}

SKIP_LINE_MARKERS = (
    "grade range",
    "this results slip",
    "for verification",
    "certificate result",
    "number of subjects",
    "examinations council",
    "general certificate",
    "examination year",
    "candidate:",
    "centre:",
    "center:",
    "zambian school certificate",
)

# Legend rows like "One 75% - 100% Distinction"
LEGEND_LINE_PATTERN = re.compile(
    r"^\s*(one|two|three|four|five|six|seven|eight|nine)\s+\d+%",
    re.IGNORECASE,
)


class OCRService:
    """Extract subject → grade (1–9) pairs from uploaded results slips."""

    # "English 2", "Mathematics: 3", "Biology - 1"
    NUMERIC_GRADE_PATTERN = re.compile(
        r"(?P<subject>[A-Za-z][A-Za-z\s/&.-]{1,40}?)"
        r"\s*[:.\-]?\s*"
        r"(?P<grade>[1-9])\b",
        re.MULTILINE,
    )

    # ECZ digital slip: "4 MATHEMATICS .... NINE .... UNSATISFACTORY"
    WORD_GRADE_PATTERN = re.compile(
        r"(?:^\s*\d+\s+)?"
        r"(?P<subject>[A-Za-z][A-Za-z\s/&.-]{1,40}?)"
        r"\s+"
        r"(?P<word>ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE)\b",
        re.IGNORECASE | re.MULTILINE,
    )

    def validate_file(self, filename: str, size_bytes: int) -> str | None:
        """Return an error message if the upload type or size is not allowed."""
        ext = Path(filename).suffix.lower()
        if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            return f"Unsupported file type: {ext}"
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if size_bytes > max_bytes:
            return f"File is too large. Photos and PDFs must be {settings.MAX_UPLOAD_SIZE_MB} MB or smaller."
        return None

    def _canonical_subject(self, raw: str) -> str | None:
        """Map OCR noise to a known subject, or None if it is a legend/header word."""
        cleaned = re.sub(r"\s+", " ", raw.strip().lower())
        cleaned = cleaned.strip(" :-./")
        if not cleaned or cleaned in NOISE_WORDS:
            return None
        if any(token in NOISE_WORDS for token in cleaned.split()):
            if cleaned not in SUBJECT_ALIASES and cleaned.title() not in get_supported_subjects():
                words = [w for w in cleaned.split() if w not in NOISE_WORDS]
                if not words:
                    return None
                cleaned = " ".join(words)

        known = {s.lower(): s for s in get_supported_subjects()}
        if cleaned in SUBJECT_ALIASES:
            return SUBJECT_ALIASES[cleaned]
        if cleaned in known:
            return known[cleaned]

        for key, canonical in known.items():
            if key in cleaned or cleaned in key:
                if abs(len(key) - len(cleaned)) <= 8:
                    return canonical
        return None

    def pdf_reader_available(self) -> bool:
        """True when pypdf can be imported for digital and scanned PDF slips."""
        try:
            import pypdf  # noqa: F401
        except ImportError:
            return False
        return True

    def _should_skip_line(self, line: str) -> bool:
        """Skip short certificate legends and header rows that look like grades."""
        stripped = line.strip()
        lower = stripped.lower()
        if LEGEND_LINE_PATTERN.match(line):
            return True
        # pypdf often joins a whole ECZ page into one blob that also contains
        # the header and a % legend. Those still have the subject rows.
        if len(stripped) > 120:
            return False
        if "%" in line:
            return True
        return any(marker in lower for marker in SKIP_LINE_MARKERS)

    def parse_grades_from_text(self, text: str) -> dict[str, int]:
        """Parse subject-grade pairs from OCR or PDF text (digits or ONE–NINE)."""
        grades: dict[str, int] = {}
        raw = text or ""

        def keep(subject: str, grade: int) -> None:
            if subject not in grades or grade < grades[subject]:
                # Keep the stronger (lower) grade if the same subject appears twice.
                grades[subject] = grade

        def keep_word_match(match) -> None:
            subject = self._canonical_subject(match.group("subject"))
            grade = WORD_TO_GRADE.get(match.group("word").lower())
            if subject and grade:
                keep(subject, grade)

        # Prefer line-oriented ECZ word-grade rows (avoids legend false matches)
        for line in raw.splitlines():
            if not line.strip() or self._should_skip_line(line):
                continue
            word_found = False
            for word_match in self.WORD_GRADE_PATTERN.finditer(line):
                keep_word_match(word_match)
                word_found = True
            if word_found:
                continue

            for numeric_match in self.NUMERIC_GRADE_PATTERN.finditer(line):
                subject = self._canonical_subject(numeric_match.group("subject"))
                if subject:
                    keep(subject, int(numeric_match.group("grade")))

        # Fallback: whole-document scan when pypdf/OCR drops newlines
        if not grades:
            for match in self.WORD_GRADE_PATTERN.finditer(raw):
                keep_word_match(match)
        if not grades:
            for match in self.NUMERIC_GRADE_PATTERN.finditer(raw):
                subject = self._canonical_subject(match.group("subject"))
                if subject:
                    keep(subject, int(match.group("grade")))

        return grades

    def extract_text_from_pdf(self, pdf_path: Path) -> str:
        """Extract embedded text from a digital PDF results slip."""
        try:
            from pypdf import PdfReader
        except ImportError:
            return ""

        try:
            reader = PdfReader(str(pdf_path))
            chunks: list[str] = []
            for page in reader.pages:
                chunks.append(page.extract_text() or "")
            return "\n".join(chunks)
        except Exception:
            return ""

    def _preprocess_pil(self, image):
        """Grayscale, upright, and enlarge a slip photo for Tesseract (Pillow only)."""
        from PIL import Image, ImageEnhance, ImageFilter, ImageOps

        image = ImageOps.exif_transpose(image)
        image = image.convert("L")
        width, height = image.size
        longest = max(width, height)
        if longest and longest < 1400:
            scale = 1400 / longest
            image = image.resize(
                (max(1, int(width * scale)), max(1, int(height * scale))),
                Image.Resampling.LANCZOS,
            )
        image = ImageOps.autocontrast(image)
        image = ImageEnhance.Contrast(image).enhance(1.3)
        return image.filter(ImageFilter.SHARPEN)

    def _preprocess_image(self, image_path: Path):
        """Load a slip photo and prepare it for Tesseract."""
        from PIL import Image

        return self._preprocess_pil(Image.open(image_path))

    def extract_text_from_image(self, image_path: str | Path) -> str:
        """Run Tesseract on a preprocessed image and return raw text."""
        try:
            import pytesseract
        except ImportError:
            return ""

        try:
            processed = self._preprocess_image(Path(image_path))
            return pytesseract.image_to_string(processed, config="--psm 6") or ""
        except Exception:
            return ""

    def extract_from_image(self, image_path: str | Path) -> dict[str, int]:
        """Run Tesseract OCR on an image and parse grades."""
        return self.parse_grades_from_text(self.extract_text_from_image(image_path))

    def extract_from_pdf_images(self, pdf_path: Path) -> dict[str, int]:
        """OCR embedded page images when a scanned PDF has no usable text layer."""
        try:
            from pypdf import PdfReader
        except ImportError:
            return {}

        from io import BytesIO
        from tempfile import NamedTemporaryFile

        from PIL import Image

        try:
            reader = PdfReader(str(pdf_path))
        except Exception:
            return {}

        combined: dict[str, int] = {}
        for page in reader.pages:
            try:
                images = list(page.images)
            except Exception:
                continue
            for image_file in images:
                data = getattr(image_file, "data", None)
                if not data:
                    continue
                tmp_path = None
                try:
                    with Image.open(BytesIO(data)) as image:
                        if min(image.size) < 80:
                            continue
                        rgb = image.convert("RGB")
                    tmp = NamedTemporaryFile(suffix=".png", delete=False)
                    tmp_path = Path(tmp.name)
                    tmp.close()
                    rgb.save(tmp_path)
                    for subject, grade in self.extract_from_image(tmp_path).items():
                        if subject not in combined or grade < combined[subject]:
                            combined[subject] = grade
                except Exception:
                    continue
                finally:
                    if tmp_path:
                        tmp_path.unlink(missing_ok=True)
        return combined

    def extract_from_file(self, file_path: str | Path) -> dict[str, int]:
        """
        Extract grades from an uploaded slip.

        - PDF: read embedded text, then OCR any embedded page images
        - Images: Pillow preprocess + Tesseract, then the same parser
        """
        path = Path(file_path)
        ext = path.suffix.lower()

        if ext == ".pdf":
            text = self.extract_text_from_pdf(path)
            grades = self.parse_grades_from_text(text)
            if grades:
                return grades
            return self.extract_from_pdf_images(path)

        return self.extract_from_image(path)
