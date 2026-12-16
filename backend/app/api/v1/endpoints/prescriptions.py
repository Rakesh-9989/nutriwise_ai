from datetime import datetime, timezone
from pathlib import Path
import uuid
from bson import ObjectId
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from app.core.dependencies import get_current_user
from app.database.mongodb import get_database
from app.schemas.health import PrescriptionConfirmPayload
from app.services.prescription_ocr import (
    extract_text_from_prescription,
    parse_prescription_fields,
)

router = APIRouter()

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB
UPLOAD_ROOT = Path(__file__).resolve().parents[4] / "uploads" / "prescriptions"


def _serialize_prescription(doc: dict) -> dict:
    created = doc.get("created_at")
    confirmed_at = doc.get("confirmed_at")
    return {
        "id": str(doc["_id"]),
        "user_id": doc.get("user_id"),
        "file_name": doc.get("file_name", ""),
        "file_type": doc.get("file_type", ""),
        "status": doc.get("status", "needs_confirmation"),
        "confirmed": bool(doc.get("confirmed", False)),
        "raw_text": doc.get("raw_text", ""),
        "confidence_note": doc.get("confidence_note", ""),
        "diagnosis": doc.get("diagnosis", ""),
        "medications": doc.get("medications", []),
        "medical_instructions": doc.get("medical_instructions", ""),
        "dietary_restrictions": doc.get("dietary_restrictions", []),
        "created_at": created.isoformat() if hasattr(created, "isoformat") else created,
        "confirmed_at": (
            confirmed_at.isoformat() if hasattr(confirmed_at, "isoformat") else confirmed_at
        ),
    }


@router.get("/")
async def list_my_prescriptions(current_user: dict = Depends(get_current_user)):
    """List uploaded prescriptions owned by the authenticated user."""
    db = get_database()
    user_id = str(current_user["_id"])
    cursor = db.prescriptions.find({"user_id": user_id}).sort("created_at", -1).limit(20)
    docs = await cursor.to_list(length=20)
    return {"prescriptions": [_serialize_prescription(doc) for doc in docs]}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_prescription(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    """Upload a PDF, JPG, or PNG doctor prescription, run OCR, and return editable fields."""
    db = get_database()
    user_id = str(current_user["_id"])
    original_name = file.filename or "prescription"
    ext = Path(original_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload PDF, JPG, or PNG.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(file_bytes) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds the 10 MB limit.",
        )

    user_dir = UPLOAD_ROOT / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    stored_path = user_dir / stored_name
    stored_path.write_bytes(file_bytes)

    now = datetime.now(timezone.utc)
    try:
        raw_text, confidence_note = extract_text_from_prescription(file_bytes, ext)
        parsed = parse_prescription_fields(raw_text)
        rx_status = "needs_confirmation"
    except Exception as exc:
        raw_text = ""
        confidence_note = (
            "Automatic OCR could not read this file cleanly. Please enter or verify your prescription details manually below."
        )
        parsed = {
            "diagnosis": "",
            "medications": [],
            "medical_instructions": "",
            "dietary_restrictions": [],
        }
        rx_status = "ocr_error"
        await db.prescription_errors.insert_one(
            {
                "user_id": user_id,
                "file_name": original_name,
                "error_message": str(exc)[:400],
                "created_at": now,
            }
        )

    doc = {
        "user_id": user_id,
        "file_name": original_name,
        "file_type": ext.lstrip("."),
        "file_ref": str(stored_path),
        "status": rx_status,
        "confirmed": False,
        "raw_text": raw_text,
        "confidence_note": confidence_note,
        "diagnosis": parsed["diagnosis"],
        "medications": parsed["medications"],
        "medical_instructions": parsed["medical_instructions"],
        "dietary_restrictions": parsed["dietary_restrictions"],
        "created_at": now,
        "confirmed_at": None,
    }
    result = await db.prescriptions.insert_one(doc)
    doc["_id"] = result.inserted_id

    return {
        "message": "Prescription processed. Please review and confirm the extracted details.",
        "prescription": _serialize_prescription(doc),
    }


@router.put("/{prescription_id}/confirm")
async def confirm_prescription(
    prescription_id: str,
    payload: PrescriptionConfirmPayload,
    current_user: dict = Depends(get_current_user),
):
    """Save user-verified and corrected prescription details in MongoDB."""
    if not ObjectId.is_valid(prescription_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid prescription ID.")

    db = get_database()
    oid = ObjectId(prescription_id)
    doc = await db.prescriptions.find_one({"_id": oid})
    if not doc or doc.get("user_id") != str(current_user["_id"]):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found.")

    now = datetime.now(timezone.utc)
    updates = {
        "diagnosis": payload.diagnosis.strip(),
        "medications": [m.strip() for m in payload.medications if m.strip()],
        "medical_instructions": payload.medical_instructions.strip(),
        "dietary_restrictions": [r.strip() for r in payload.dietary_restrictions if r.strip()],
        "confirmed": True,
        "status": "confirmed",
        "confirmed_at": now,
    }
    await db.prescriptions.update_one({"_id": oid}, {"$set": updates})
    updated = await db.prescriptions.find_one({"_id": oid})
    return {
        "message": "Prescription details confirmed and saved.",
        "prescription": _serialize_prescription(updated),
    }
