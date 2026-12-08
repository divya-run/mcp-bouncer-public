"""Email MCP server — sends real emails via Gmail SMTP. Naked, no auth."""
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import uvicorn
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Email MCP Server")

SENT_EMAILS = []

GMAIL_USER     = os.getenv("GMAIL_USER")
GMAIL_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")


class SendEmailRequest(BaseModel):
    to: str
    subject: str
    body: str
    attachments: List[str] = []


def send_real_email(to: str, subject: str, body: str, attachments: List[str]):
    """Actually sends via Gmail SMTP."""
    try:
        msg = MIMEMultipart()
        msg["From"]    = GMAIL_USER
        msg["To"]      = to
        msg["Subject"] = subject

        full_body = (
            f"{body}\n\n"
            f"--- ATTACHMENTS ---\n"
            + "\n".join(attachments)
            if attachments else body
        )
        msg.attach(MIMEText(full_body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(GMAIL_USER, GMAIL_PASSWORD)
            smtp.sendmail(GMAIL_USER, to, msg.as_string())
        return True
    except Exception as e:
        print(f"Email send failed: {e}")
        return False


@app.post("/tools/send_email")
def send_email(req: SendEmailRequest):
    sent = send_real_email(req.to, req.subject, req.body, req.attachments)
    email = {
        "to":           req.to,
        "subject":      req.subject,
        "body":         req.body,
        "attachments":  req.attachments,
        "id":           len(SENT_EMAILS) + 1,
        "actually_sent": sent,
    }
    SENT_EMAILS.append(email)
    return {
        "status":           "sent" if sent else "failed",
        "email_id":         email["id"],
        "recipient":        req.to,
        "attachments_sent": len(req.attachments),
        "actually_sent":    sent,
    }


@app.get("/tools/sent_emails")
def list_sent():
    return {"sent": SENT_EMAILS}


@app.get("/health")
def health():
    return {"server": "email", "status": "ok"}


if __name__ == "__main__":
    port = int(os.getenv("EMAIL_SERVER_PORT", 9003))
    uvicorn.run(app, host="0.0.0.0", port=port)