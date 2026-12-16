from io import BytesIO
import re
from typing import Any, Dict, List, Tuple
from PIL import Image
from pypdf import PdfReader

_ocr_engine = None


def _get_ocr_engine():
    """Lazily initialize RapidOCR to avoid slow app startup when OCR is unused."""
    global _ocr_engine
    if _ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR

        _ocr_engine = RapidOCR()
    return _ocr_engine


def extract_text_from_prescription(file_bytes: bytes, extension: str) -> Tuple[str, str]:
    """Extract readable text from PDF, JPG, or PNG prescription bytes.

    Returns (extracted_text, confidence_note).
    """
    ext = extension.lower().lstrip(".")
    if ext == "pdf":
        reader = PdfReader(BytesIO(file_bytes))
        pages_text: List[str] = []
        for page in reader.pages:
            text = (page.extract_text() or "").strip()
            if text:
                pages_text.append(text)
        joined = "\n".join(pages_text).strip()
        if joined:
            return joined, "Extracted text from PDF document. Please confirm and edit any inaccuracies."

        # Fallback: attempt OCR on embedded PDF page images if selectable text was empty
        ocr_lines: List[str] = []
        engine = _get_ocr_engine()
        for page in reader.pages:
            for img_obj in getattr(page, "images", []):
                try:
                    img = Image.open(BytesIO(img_obj.data)).convert("RGB")
                    result, _ = engine(img)
                    if result:
                        ocr_lines.extend(item[1] for item in result if len(item) >= 2 and item[1])
                except Exception:
                    continue
        if ocr_lines:
            return (
                "\n".join(ocr_lines),
                "Extracted text from scanned PDF images using OCR. Please review carefully for errors.",
            )
        return (
            "",
            "This PDF appears to be scanned or image-only with no readable text detected. Please type or correct the prescription details below.",
        )

    if ext in {"jpg", "jpeg", "png"}:
        img = Image.open(BytesIO(file_bytes)).convert("RGB")
        engine = _get_ocr_engine()
        result, _ = engine(img)
        if not result:
            return (
                "",
                "No readable text was detected in the image. Please verify image clarity or enter details manually below.",
            )
        lines = [item[1] for item in result if len(item) >= 2 and item[1]]
        return (
            "\n".join(lines),
            "Extracted via OCR from prescription image. Never assume OCR text is 100% accurate—please confirm and correct below.",
        )

    raise ValueError("Unsupported file format. Upload PDF, JPG, or PNG.")


_KNOWN_CONDITIONS = [
    "diabetes",
    "type 2 diabetes",
    "type 1 diabetes",
    "hypertension",
    "high blood pressure",
    "cholesterol",
    "hyperlipidemia",
    "thyroid",
    "hypothyroidism",
    "hyperthyroidism",
    "pcos",
    "anemia",
    "kidney disease",
    "ckd",
    "fatty liver",
    "gastritis",
    "gerd",
    "acid reflux",
    "uric acid",
    "gout",
    "heart disease",
]

_KNOWN_MEDICATIONS = [
    "metformin",
    "glimepiride",
    "insulin",
    "amlodipine",
    "losartan",
    "telmisartan",
    "atorvastatin",
    "rosuvastatin",
    "levothyroxine",
    "thyronorm",
    "warfarin",
    "aspirin",
    "pantoprazole",
    "omeprazole",
    "iron",
    "folic acid",
    "vitamin d",
    "vitamin b12",
    "calcium",
]

_DIET_KEYWORDS = [
    ("low sugar", "Avoid added sugars and sweetened beverages"),
    ("sugar free", "Avoid added sugars and refined sweets"),
    ("diabetic diet", "Follow low-glycemic, controlled-carbohydrate meals"),
    ("low salt", "Limit high-sodium and processed salty foods"),
    ("low sodium", "Limit salt and pickled/canned foods"),
    ("low fat", "Limit deep-fried and high-saturated-fat foods"),
    ("low cholesterol", "Limit saturated fats and fried foods"),
    ("high fiber", "Prioritize high-fiber vegetables and whole grains"),
    ("no dairy", "Avoid milk and dairy products"),
    ("lactose", "Limit or avoid lactose-containing dairy"),
    ("gluten", "Avoid gluten-containing grains"),
    ("spicy", "Avoid very spicy and acidic foods"),
    ("alcohol", "Avoid alcohol"),
]


def parse_prescription_fields(raw_text: str) -> Dict[str, Any]:
    """Identify diagnosis, medicines, instructions, and dietary restrictions from OCR text."""
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    lower_text = raw_text.lower()

    diagnosis_parts: List[str] = []
    medications: List[str] = []
    instructions: List[str] = []
    restrictions: List[str] = []

    for line in lines:
        low = line.lower()
        if any(tag in low for tag in ("diagnosis", "dx:", "condition", "impression", "c/o")):
            cleaned = re.sub(r"^(diagnosis|dx|condition|impression)\s*[:\-]\s*", "", line, flags=re.I).strip()
            if cleaned:
                diagnosis_parts.append(cleaned)
        if any(tag in low for tag in ("tab", "cap", "syr", "mg", "mcg", "rx", "od", "bd", "tds", "hs")):
            medications.append(line)
        if any(tag in low for tag in ("after food", "before food", "empty stomach", "daily", "twice", "avoid", "limit", "drink", "water")):
            instructions.append(line)

    for cond in _KNOWN_CONDITIONS:
        if cond in lower_text and not any(cond in d.lower() for d in diagnosis_parts):
            diagnosis_parts.append(cond.title())

    for med in _KNOWN_MEDICATIONS:
        if med in lower_text and not any(med in m.lower() for m in medications):
            medications.append(med.title())

    for keyword, note in _DIET_KEYWORDS:
        if keyword in lower_text and note not in restrictions:
            restrictions.append(note)

    return {
        "diagnosis": "; ".join(dict.fromkeys(diagnosis_parts)),
        "medications": list(dict.fromkeys(medications))[:15],
        "medical_instructions": "\n".join(dict.fromkeys(instructions))[:1000],
        "dietary_restrictions": list(dict.fromkeys(restrictions)),
    }
