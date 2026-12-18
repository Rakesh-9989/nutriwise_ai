import asyncio
import base64
from email.message import EmailMessage
import html
import logging
import smtplib
from typing import Any, Dict, List, Optional
import httpx

from app.core.config import settings
from app.repositories.otp_repository import mask_email

logger = logging.getLogger(__name__)

_PLACEHOLDER_MARKERS = (
    "your_brevo_login",
    "your-actual-id",
    "your_brevo_api_key",
    "your_verified_email",
    "verified_sender@example.com",
    "replace_with",
)


class EmailDeliveryConfigError(RuntimeError):
    """Raised when required OTP email delivery configuration is missing or invalid."""


class EmailDeliveryError(RuntimeError):
    """Raised when the configured email provider fails to send an OTP email."""


def _is_missing_or_placeholder(value: str) -> bool:
    """Return True if a config value is blank or still uses a placeholder template."""
    cleaned = (value or "").strip()
    if not cleaned:
        return True
    lowered = cleaned.lower()
    return any(marker in lowered for marker in _PLACEHOLDER_MARKERS)


def _extract_brevo_error(response: httpx.Response) -> str:
    """Extract a concise provider error message from a failed Brevo API response."""
    try:
        data = response.json()
    except ValueError:
        text = response.text.strip()
        return text[:200] if text else f"HTTP {response.status_code}"

    if isinstance(data, dict):
        message = data.get("message") or data.get("detail") or ""
        code = data.get("code") or ""
        if message and code:
            return f"{code}: {message}"
        if message:
            return str(message)
        if code:
            return str(code)
    return f"HTTP {response.status_code}"


def _build_otp_email_content(otp_code: str, purpose: str) -> tuple[str, str, str]:
    """Build subject, plain-text body, and HTML body for an OTP verification email."""
    if purpose == "reset_password":
        subject = "NutriWise - Password Reset OTP"
        heading = "Reset Your NutriWise Password"
        intro = "Use the one-time verification code below to reset your password:"
    else:
        subject = "NutriWise - Verify Your Email Address"
        heading = "Verify Your NutriWise Account"
        intro = "Use the one-time verification code below to complete your registration:"

    text_body = (
        f"{heading}\n\n"
        f"{intro}\n\n"
        f"OTP Code: {otp_code}\n\n"
        f"This code expires in {settings.OTP_EXPIRE_MINUTES} minutes. "
        "If you did not request this, please ignore this email.\n"
    )
    html_body = f"""
    <div style="font-family: Arial, sans-serif; max-width: 520px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px;">
      <h2 style="color: #0f766e; margin-top: 0;">{heading}</h2>
      <p style="color: #334155;">{intro}</p>
      <div style="font-size: 28px; font-weight: bold; letter-spacing: 6px; text-align: center; padding: 14px; background: #f0fdfa; border: 1px solid #99f6e4; border-radius: 10px; color: #0f766e; margin: 18px 0;">
        {otp_code}
      </div>
      <p style="color: #64748b; font-size: 13px;">
        This code expires in {settings.OTP_EXPIRE_MINUTES} minutes. Do not share it with anyone.
      </p>
    </div>
    """
    return subject, text_body, html_body


async def _send_via_brevo_api(
    recipient: str,
    subject: str,
    text_body: str,
    html_body: str,
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Send a transactional email through Brevo's HTTP API using the api-key header."""
    api_key = (settings.BREVO_API_KEY or "").strip()
    if _is_missing_or_placeholder(api_key):
        raise EmailDeliveryConfigError(
            "Brevo API key (BREVO_API_KEY) is missing in backend/.env."
        )

    sender_email = (settings.BREVO_SENDER_EMAIL or "").strip()
    if _is_missing_or_placeholder(sender_email):
        raise EmailDeliveryConfigError(
            "Verified Brevo sender email (BREVO_SENDER_EMAIL) is missing in backend/.env."
        )

    sender_name = (settings.BREVO_SENDER_NAME or settings.APP_NAME or "NutriWise").strip()
    api_url = (settings.BREVO_API_URL or "https://api.brevo.com/v3/smtp/email").strip()

    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "content-type": "application/json",
    }
    payload: Dict[str, Any] = {
        "sender": {"name": sender_name, "email": sender_email},
        "to": [{"email": recipient}],
        "subject": subject,
        "textContent": text_body,
        "htmlContent": html_body,
    }
    if attachments:
        payload["attachment"] = [
            {
                "name": att["name"],
                "content": base64.b64encode(att["content_bytes"]).decode("ascii"),
            }
            for att in attachments
            if att.get("name") and att.get("content_bytes")
        ]

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(api_url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        logger.warning(
            "Brevo API network error while sending email to %s (%s)",
            mask_email(recipient),
            type(exc).__name__,
        )
        raise EmailDeliveryError(
            "Could not reach Brevo email service. Please try again later."
        ) from exc

    if response.status_code >= 400:
        provider_detail = _extract_brevo_error(response)
        logger.warning(
            "Brevo API rejected email to %s with status %s: %s",
            mask_email(recipient),
            response.status_code,
            provider_detail,
        )
        if response.status_code == 401:
            raise EmailDeliveryError(
                "Brevo API authentication failed. Please verify BREVO_API_KEY in backend/.env."
            )
        raise EmailDeliveryError(
            f"Failed to send email via Brevo: {provider_detail}"
        )

    logger.info("Email queued via Brevo API for %s", mask_email(recipient))
    return "brevo_api"


def _send_smtp_sync(
    recipient: str,
    subject: str,
    text_body: str,
    html_body: str,
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Send an email over SMTP when OTP_DELIVERY_CHANNEL=smtp is explicitly selected."""
    if _is_missing_or_placeholder(settings.SMTP_PASSWORD):
        raise EmailDeliveryConfigError("SMTP password (SMTP_PASSWORD) is not configured.")
    if _is_missing_or_placeholder(settings.SMTP_USER):
        raise EmailDeliveryConfigError("SMTP login (SMTP_USER) is missing in backend/.env.")

    sender_email = (settings.SMTP_SENDER or settings.SMTP_USER).strip()
    if _is_missing_or_placeholder(sender_email):
        sender_email = settings.SMTP_USER.strip()

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{settings.SMTP_SENDER_NAME} <{sender_email}>"
    msg["To"] = recipient
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")
    for att in attachments or []:
        if att.get("name") and att.get("content_bytes"):
            msg.add_attachment(
                att["content_bytes"],
                maintype=att.get("maintype", "application"),
                subtype=att.get("subtype", "pdf"),
                filename=att["name"],
            )

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(settings.SMTP_USER.strip(), settings.SMTP_PASSWORD.strip())
        server.send_message(msg)


async def send_transactional_email(
    recipient: str,
    subject: str,
    text_body: str,
    html_body: str,
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Deliver any NutriWise transactional email via the configured provider (Brevo API or SMTP)."""
    channel = (settings.OTP_DELIVERY_CHANNEL or "").strip().lower()
    if not channel:
        channel = "brevo" if (settings.BREVO_API_KEY or "").strip() else "smtp"

    if channel == "brevo":
        return await _send_via_brevo_api(
            recipient, subject, text_body, html_body, attachments=attachments
        )

    if channel == "smtp":
        try:
            await asyncio.to_thread(
                _send_smtp_sync, recipient, subject, text_body, html_body, attachments
            )
        except EmailDeliveryConfigError:
            raise
        except Exception as exc:
            logger.warning(
                "SMTP delivery failed for %s: %s", mask_email(recipient), type(exc).__name__
            )
            raise EmailDeliveryError(f"Failed to send email via SMTP: {exc}") from exc
        logger.info("Email sent via SMTP for %s", mask_email(recipient))
        return "smtp"

    raise EmailDeliveryConfigError(
        f"Unsupported OTP_DELIVERY_CHANNEL '{channel}'. Set OTP_DELIVERY_CHANNEL=brevo in backend/.env."
    )


async def send_otp_email(recipient: str, otp_code: str, purpose: str) -> str:
    """Deliver a 6-digit OTP email via Brevo Transactional Email API (or legacy SMTP if configured)."""
    subject, text_body, html_body = _build_otp_email_content(otp_code, purpose)
    return await send_transactional_email(recipient, subject, text_body, html_body)


def _build_diet_plan_email_content(user_name: str, plan: Dict[str, Any]) -> tuple[str, str, str]:
    """Build subject, plain text, and styled HTML email for a NutriWise Diet Plan."""
    safe_name = html.escape(user_name or "NutriWise Member")
    days = plan.get("duration_days") or 7
    pref = plan.get("dietary_preference") or "Personalized"
    safe_pref = html.escape(pref)
    water = plan.get("water_intake_guidance") or "Drink 2.0-2.5L plain water daily."
    schedule = plan.get("schedule") or []
    rec_foods = plan.get("recommended_foods") or []
    limit_foods = plan.get("foods_to_limit") or []

    subject = f"NutriWise - Your {days}-Day {pref} Diet Plan"

    lines = [
        f"Hello {user_name or 'Member'},",
        "",
        f"Your personalized {days}-Day {pref} Diet Plan from NutriWise is ready.",
        f"Water Guidance: {water}",
        "",
    ]
    for item in schedule:
        lines.append(f"Day {item.get('day')}:")
        for slot, label in (
            ("breakfast", "Breakfast"),
            ("lunch", "Lunch"),
            ("dinner", "Dinner"),
            ("snack", "Healthy Snack"),
        ):
            meal = item.get(slot) or {}
            lines.append(
                f"  - {label}: {meal.get('food_name', '')} ({meal.get('quantity', '')}) | {meal.get('nutrition', '')}"
            )
        lines.append("")
    if rec_foods:
        lines.append("Recommended Foods: " + ", ".join(str(x) for x in rec_foods[:6]))
    if limit_foods:
        lines.append("Foods to Limit: " + ", ".join(str(x) for x in limit_foods[:6]))
    lines.extend(
        [
            "",
            "Medical Safety Note: NutriWise diet plans are informational only and not medical prescriptions.",
        ]
    )
    text_body = "\n".join(lines)

    day_rows_html = []
    for item in schedule:
        cells = []
        for slot in ("breakfast", "lunch", "dinner", "snack"):
            meal = item.get(slot) or {}
            cells.append(
                f"<td style='padding:10px;border:1px solid #d5e8ce;vertical-align:top;font-size:13px;'>"
                f"<strong style='color:#121814;'>{html.escape(meal.get('food_name', ''))}</strong><br/>"
                f"<span style='color:#4b5563;'>{html.escape(meal.get('quantity', ''))}</span><br/>"
                f"<small style='color:#2c7420;'>{html.escape(meal.get('nutrition', ''))}</small></td>"
            )
        day_rows_html.append(
            f"<tr><td style='padding:10px;border:1px solid #d5e8ce;font-weight:bold;color:#2c7420;background:#f8fcf6;'>Day {item.get('day')}</td>"
            + "".join(cells)
            + "</tr>"
        )

    rec_li = "".join(f"<li>{html.escape(str(f))}</li>" for f in rec_foods[:6])
    limit_li = "".join(f"<li>{html.escape(str(f))}</li>" for f in limit_foods[:6])

    html_body = f"""
    <div style="font-family:Arial,sans-serif;max-width:720px;margin:0 auto;padding:24px;background:#f8fcf6;border:1px solid #cde4b8;border-radius:16px;">
      <h2 style="color:#2c7420;margin-top:0;">NutriWise {days}-Day {safe_pref} Diet Plan</h2>
      <p style="color:#334155;">Hello <strong>{safe_name}</strong>, here is your personalized meal schedule (also attached as a PDF).</p>
      <div style="background:#ffffff;border:1px solid #d5e8ce;border-radius:10px;padding:12px 14px;margin:12px 0;font-size:13px;color:#1e293b;">
        <strong>Water Intake Guidance:</strong> {html.escape(water)}
      </div>
      <table style="width:100%;border-collapse:collapse;background:#ffffff;margin:14px 0;">
        <thead>
          <tr style="background:#2c7420;color:#ffffff;font-size:13px;text-align:left;">
            <th style="padding:10px;border:1px solid #2c7420;">Day</th>
            <th style="padding:10px;border:1px solid #2c7420;">Breakfast</th>
            <th style="padding:10px;border:1px solid #2c7420;">Lunch</th>
            <th style="padding:10px;border:1px solid #2c7420;">Dinner</th>
            <th style="padding:10px;border:1px solid #2c7420;">Snack</th>
          </tr>
        </thead>
        <tbody>{"".join(day_rows_html)}</tbody>
      </table>
      <div style="display:block;margin-top:12px;font-size:13px;color:#334155;">
        <p><strong>Recommended Foods:</strong></p><ul>{rec_li}</ul>
        <p><strong>Foods to Limit or Avoid:</strong></p><ul>{limit_li}</ul>
      </div>
      <p style="color:#64748b;font-size:12px;border-top:1px solid #d5e8ce;padding-top:10px;">
        <strong>Medical Safety Notice:</strong> Informational nutrition suggestions only, not medical prescriptions. Consult your physician before changing prescribed medications.
      </p>
    </div>
    """
    return subject, text_body, html_body


async def send_diet_plan_email(
    recipient: str,
    user_name: str,
    plan: Dict[str, Any],
    pdf_bytes: Optional[bytes] = None,
) -> str:
    """Send a personalized Diet Plan summary (with PDF attachment when provided) to the user's email."""
    subject, text_body, html_body = _build_diet_plan_email_content(user_name, plan)
    attachments = None
    if pdf_bytes:
        days = plan.get("duration_days") or 7
        attachments = [
            {
                "name": f"nutriwise-diet-plan-{days}days.pdf",
                "content_bytes": pdf_bytes,
                "maintype": "application",
                "subtype": "pdf",
            }
        ]
    return await send_transactional_email(
        recipient, subject, text_body, html_body, attachments=attachments
    )


def _build_daily_alert_email_content(
    user_name: str,
    overview: Dict[str, Any],
    latest_plan: Optional[Dict[str, Any]] = None,
    unread_alerts: Optional[List[Dict[str, Any]]] = None,
) -> tuple[str, str, str]:
    """Build subject, text, and HTML email for today's automatic Daily Diet Plan & Wellness Alert."""
    macros = overview.get("macros") or {}
    water = overview.get("water") or {}
    fitness = overview.get("fitness") or {}
    date_str = overview.get("date") or "Today"
    safe_name = html.escape(user_name or "NutriWise Member")

    if latest_plan:
        days = latest_plan.get("duration_days") or 7
        pref = latest_plan.get("dietary_preference") or "Personalized"
        subject = f"NutriWise Daily Diet Plan ({days}-Day {pref}) & Wellness Alert ({date_str})"
    else:
        subject = f"NutriWise Daily Diet & Wellness Alert ({date_str})"

    latest_day = None
    schedule = (latest_plan or {}).get("schedule") or []
    if schedule:
        latest_day = schedule[-1]

    alerts = unread_alerts or []
    lines = [
        f"Good day {user_name or 'Member'},",
        "",
    ]
    if latest_plan and latest_day:
        pref = latest_plan.get("dietary_preference") or "Personalized"
        days = latest_plan.get("duration_days") or len(schedule)
        water_guidance = latest_plan.get("water_intake_guidance") or "Aim for 2.0-2.5L water daily."
        lines.extend(
            [
                f"Here is your daily NutriWise {days}-Day {pref} Diet Plan for {date_str} (Day {latest_day.get('day')}):",
                f"Water Intake Guidance: {water_guidance}",
            ]
        )
        for slot, lbl in (("breakfast", "Breakfast"), ("lunch", "Lunch"), ("dinner", "Dinner"), ("snack", "Healthy Snack")):
            m = latest_day.get(slot) or {}
            lines.append(
                f"  - {lbl}: {m.get('food_name', '')} ({m.get('quantity', '')}) | {m.get('nutrition', '')}"
            )
        rec_foods = latest_plan.get("recommended_foods") or []
        limit_foods = latest_plan.get("foods_to_limit") or []
        if rec_foods:
            lines.append("Recommended Foods: " + ", ".join(str(x) for x in rec_foods[:6]))
        if limit_foods:
            lines.append("Foods to Limit: " + ", ".join(str(x) for x in limit_foods[:6]))
        lines.append("")
    lines.extend(
        [
            f"Daily Wellness Summary ({date_str}):",
            f"- Calories: {macros.get('calories', 0)} / {macros.get('calorie_goal', 2000)} kcal (Protein {macros.get('protein_g', 0)}g / {macros.get('protein_goal_g', 120)}g)",
            f"- Hydration: {water.get('ml_consumed', 0)} / {water.get('goal_ml', 2500)} ml",
            f"- Activity: {fitness.get('steps', 0)} / {fitness.get('steps_goal', 8000)} steps ({fitness.get('calories_burned', 0)} kcal burned)",
            "",
        ]
    )
    if alerts:
        lines.append("Today's Reminders:")
        for a in alerts[:6]:
            lines.append(f"  * [{a.get('scheduled_time', 'Today')}] {a.get('title', '')}: {a.get('message', '')}")
    text_body = "\n".join(lines)

    meal_html = ""
    if latest_plan and latest_day:
        days = latest_plan.get("duration_days") or len(schedule)
        pref = latest_plan.get("dietary_preference") or "Personalized"
        water_guidance = latest_plan.get("water_intake_guidance") or "Aim for 2.0-2.5L water daily."
        meal_items = "".join(
            f"<li style='margin-bottom:6px;'><strong>{lbl}:</strong> {html.escape((latest_day.get(slot) or {}).get('food_name', ''))} "
            f"<span style='color:#475569;'>({html.escape((latest_day.get(slot) or {}).get('quantity', ''))})</span> "
            f"<small style='color:#2c7420;'>{html.escape((latest_day.get(slot) or {}).get('nutrition', ''))}</small></li>"
            for slot, lbl in (("breakfast", "Breakfast"), ("lunch", "Lunch"), ("dinner", "Dinner"), ("snack", "Healthy Snack"))
        )
        rec_foods = latest_plan.get("recommended_foods") or []
        limit_foods = latest_plan.get("foods_to_limit") or []
        rec_note = (
            f"<p style='margin:8px 0 2px;font-size:12px;color:#334155;'><strong>Recommended Foods:</strong> {html.escape(', '.join(str(x) for x in rec_foods[:5]))}</p>"
            if rec_foods
            else ""
        )
        limit_note = (
            f"<p style='margin:2px 0;font-size:12px;color:#334155;'><strong>Limit / Avoid:</strong> {html.escape(', '.join(str(x) for x in limit_foods[:5]))}</p>"
            if limit_foods
            else ""
        )
        meal_html = (
            f"<div style='background:#ffffff;border:1px solid #d5e8ce;border-radius:10px;padding:14px;margin:12px 0;'>"
            f"<h3 style='margin:0 0 8px;color:#2c7420;font-size:15px;'>Today&apos;s Diet Plan — Day {latest_day.get('day')} ({days}-Day {html.escape(pref)} Plan)</h3>"
            f"<p style='margin:0 0 8px;font-size:12px;color:#475569;'><strong>Water Guidance:</strong> {html.escape(water_guidance)}</p>"
            f"<ul style='margin:0;padding-left:18px;font-size:13px;color:#1e293b;'>{meal_items}</ul>"
            f"{rec_note}{limit_note}"
            f"<p style='margin:8px 0 0;font-size:12px;color:#2c7420;'><strong>Attachment:</strong> Full diet plan schedule PDF included.</p>"
            f"</div>"
        )

    alert_items = "".join(
        f"<li style='margin-bottom:6px;'><strong>{html.escape(a.get('title', ''))}</strong> "
        f"<span style='color:#2c7420;font-size:12px;'>({html.escape(a.get('scheduled_time', 'Today'))})</span><br/>"
        f"<span style='color:#475569;'>{html.escape(a.get('message', ''))}</span></li>"
        for a in alerts[:6]
    ) or "<li>All daily hydration, step, and meal targets are on track.</li>"

    html_body = f"""
    <div style="font-family:Arial,sans-serif;max-width:620px;margin:0 auto;padding:24px;background:#f8fcf6;border:1px solid #cde4b8;border-radius:16px;">
      <h2 style="color:#2c7420;margin-top:0;">NutriWise Daily Diet Plan &amp; Wellness Reminder</h2>
      <p style="color:#334155;">Hello <strong>{safe_name}</strong>, here is your automated daily diet plan and nutrition check-in for <strong>{html.escape(str(date_str))}</strong>:</p>
      {meal_html}
      <div style="background:#ffffff;border:1px solid #d5e8ce;border-radius:10px;padding:14px;margin:12px 0;font-size:13px;color:#1e293b;">
        <p style="margin:4px 0;"><strong>Calories &amp; Macros:</strong> {macros.get('calories', 0)} / {macros.get('calorie_goal', 2000)} kcal · {macros.get('protein_g', 0)}g Protein · {macros.get('carbohydrates_g', 0)}g Carbs</p>
        <p style="margin:4px 0;"><strong>Water Intake:</strong> {water.get('ml_consumed', 0)} / {water.get('goal_ml', 2500)} ml</p>
        <p style="margin:4px 0;"><strong>Steps &amp; Burn:</strong> {fitness.get('steps', 0)} / {fitness.get('steps_goal', 8000)} steps · {fitness.get('calories_burned', 0)} kcal burned</p>
      </div>
      <div style="background:#ffffff;border:1px solid #d5e8ce;border-radius:10px;padding:12px 14px;margin:12px 0;font-size:13px;">
        <h3 style="margin:0 0 8px;color:#2c7420;font-size:15px;">Today&apos;s Reminders &amp; Alerts</h3>
        <ul style="margin:0;padding-left:18px;">{alert_items}</ul>
      </div>
      <p style="color:#64748b;font-size:12px;margin-bottom:0;">
        Sent automatically each day according to your schedule in NutriWise Settings.
      </p>
    </div>
    """
    return subject, text_body, html_body


async def send_daily_alert_email(
    recipient: str,
    user_name: str,
    overview: Dict[str, Any],
    latest_plan: Optional[Dict[str, Any]] = None,
    unread_alerts: Optional[List[Dict[str, Any]]] = None,
    pdf_bytes: Optional[bytes] = None,
) -> str:
    """Send today's automatic Daily Diet Plan & Wellness Reminder email (with PDF when available)."""
    subject, text_body, html_body = _build_daily_alert_email_content(
        user_name, overview, latest_plan=latest_plan, unread_alerts=unread_alerts
    )
    attachments = None
    if pdf_bytes and latest_plan:
        days = latest_plan.get("duration_days") or 7
        attachments = [
            {
                "name": f"nutriwise-diet-plan-{days}days.pdf",
                "content_bytes": pdf_bytes,
                "maintype": "application",
                "subtype": "pdf",
            }
        ]
    return await send_transactional_email(
        recipient, subject, text_body, html_body, attachments=attachments
    )


def _build_health_profile_email_content(user_name: str, profile: Dict[str, Any]) -> tuple[str, str, str]:
    """Build subject, plain-text, and HTML email confirming saved Health Information."""
    safe_name = html.escape(user_name or "NutriWise Member")
    pref = profile.get("dietary_preference") or "Vegetarian"
    conditions = profile.get("health_conditions") or []
    allergies = profile.get("allergies") or []
    avoided = profile.get("avoided_foods") or []
    concerns = (profile.get("health_concerns") or "").strip()
    notes = (profile.get("other_notes") or "").strip()
    age = profile.get("age")
    gender = profile.get("gender") or "Not specified"
    height_cm = profile.get("height_cm")
    weight_kg = profile.get("weight_kg")
    bmi = profile.get("bmi")
    activity = profile.get("activity_level") or "moderate"
    calorie_goal = profile.get("calorie_goal")

    cond_str = ", ".join(conditions) if conditions else "None reported"
    allergy_str = ", ".join(allergies) if allergies else "None reported"
    avoided_str = ", ".join(avoided) if avoided else "None reported"
    bmi_str = f"{bmi}" if bmi is not None else "Not calculated"
    cal_str = f"{calorie_goal} kcal/day" if calorie_goal else "Calculated upon height/weight entry"

    subject = "NutriWise - Health Information Saved Successfully"
    lines = [
        f"Hello {user_name or 'Member'},",
        "",
        "Your NutriWise Health Information has been saved cleanly:",
        f"- Dietary Preference: {pref}",
        f"- Age / Gender: {age if age is not None else '-'} / {gender}",
        f"- Height / Weight / BMI: {height_cm if height_cm is not None else '-'} cm / {weight_kg if weight_kg is not None else '-'} kg / BMI {bmi_str}",
        f"- Activity Level: {activity}",
        f"- Estimated Calorie Target: {cal_str}",
        f"- Health Conditions: {cond_str}",
        f"- Food Allergies: {allergy_str}",
        f"- Foods to Avoid: {avoided_str}",
    ]
    if concerns:
        lines.append(f"- Health Concerns: {concerns}")
    if notes:
        lines.append(f"- Additional Notes: {notes}")
    lines.extend(
        [
            "",
            "Next Step: Generate your personalized AI Diet Plan inside NutriWise (your plan and PDF will also be emailed to you).",
            "Safety Notice: NutriWise provides informational nutrition guidance only and is not a medical prescription.",
        ]
    )
    text_body = "\n".join(lines)

    concerns_row = (
        f"<p style='margin:6px 0;'><strong>Health Concerns:</strong> {html.escape(concerns)}</p>"
        if concerns
        else ""
    )
    notes_row = (
        f"<p style='margin:6px 0;'><strong>Additional Notes:</strong> {html.escape(notes)}</p>"
        if notes
        else ""
    )

    html_body = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;padding:24px;background:#f8fcf6;border:1px solid #cde4b8;border-radius:16px;">
      <h2 style="color:#2c7420;margin-top:0;">NutriWise Health Profile Confirmation</h2>
      <p style="color:#334155;">Hello <strong>{safe_name}</strong>, your health information has been updated cleanly in NutriWise and is ready for AI diet plan personalization.</p>
      <div style="background:#ffffff;border:1px solid #d5e8ce;border-radius:12px;padding:14px 16px;margin:14px 0;font-size:13px;color:#1e293b;">
        <p style="margin:6px 0;"><strong>Dietary Preference:</strong> {html.escape(str(pref))}</p>
        <p style="margin:6px 0;"><strong>Age / Gender:</strong> {html.escape(str(age if age is not None else '-'))} / {html.escape(str(gender))}</p>
        <p style="margin:6px 0;"><strong>Metrics &amp; BMI:</strong> {html.escape(str(height_cm if height_cm is not None else '-'))} cm · {html.escape(str(weight_kg if weight_kg is not None else '-'))} kg · BMI {html.escape(bmi_str)}</p>
        <p style="margin:6px 0;"><strong>Activity &amp; Calorie Target:</strong> {html.escape(str(activity).title())} · {html.escape(cal_str)}</p>
        <p style="margin:6px 0;"><strong>Health Conditions:</strong> {html.escape(cond_str)}</p>
        <p style="margin:6px 0;"><strong>Food Allergies:</strong> {html.escape(allergy_str)}</p>
        <p style="margin:6px 0;"><strong>Avoided Foods:</strong> {html.escape(avoided_str)}</p>
        {concerns_row}
        {notes_row}
      </div>
      <p style="color:#334155;font-size:13px;">
        <strong>Next Step:</strong> Click <em>Let AI Agent Choose &amp; Generate</em> in your NutriWise Dashboard to receive your personalized meal schedule and PDF.
      </p>
      <p style="color:#64748b;font-size:12px;border-top:1px solid #d5e8ce;padding-top:10px;margin-bottom:0;">
        Informational nutrition guidance only, not medical diagnosis or prescription.
      </p>
    </div>
    """
    return subject, text_body, html_body


async def send_health_profile_email(
    recipient: str,
    user_name: str,
    profile: Dict[str, Any],
) -> str:
    """Send a Health Information confirmation summary email to the user's inbox."""
    subject, text_body, html_body = _build_health_profile_email_content(user_name, profile)
    return await send_transactional_email(recipient, subject, text_body, html_body)
