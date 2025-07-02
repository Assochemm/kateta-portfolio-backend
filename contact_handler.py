# backend/contact_handler.py
# contact_handler.py

import os
from dotenv import load_dotenv
load_dotenv()  # ← MUST be called before any getenv()
import smtplib
from email.message import EmailMessage
from validate_email_address import validate_email
from datetime import datetime
import logging
import socket
import vonage
import time
import os

# Email config from env
EMAIL_FROM = os.getenv("EMAIL_FROM")
EMAIL_TO = os.getenv("EMAIL_TO").split(",")  # Comma-separated list
EMAIL_PASS = os.getenv("EMAIL_PASSWORD")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

# Logging setup
log_path = os.path.join(os.path.dirname(__file__), "logs/contact.log")
logging.basicConfig(filename=log_path, level=logging.INFO, format="%(asctime)s :: %(message)s")
LOCAL_BACKUP_PATH = os.path.join(os.path.dirname(__file__), "local_messages.txt")

def is_valid_input(data):
    # Basic security sanitization
    return (
        len(data.get("fullname", "")) >= 3 and
        validate_email(data.get("email", "")) and
        data.get("mobile", "").isdigit() and len(data["mobile"]) >= 10 and
        len(data.get("subject", "")) > 2 and
        len(data.get("message", "")) >= 4
    )

def send_email(data):
    msg = EmailMessage()
    msg["Subject"] = f"📩 New Portfolio Inquiry: {data['subject']}"
    msg["From"] = EMAIL_FROM
    msg["To"] = EMAIL_TO

    # Plaintext fallback
    msg.set_content(f"""
    New message from Portfolio website:

    Name: {data['fullname']}
    Email: {data['email']}
    Mobile: {data['mobile']}
    Subject: {data['subject']}
    Message: {data['message']}
    """)

    # HTML layout
    html_body = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background-color: #f9f9f9; padding: 20px;">
        <div style="max-width: 600px; margin: auto; background-color: #ffffff; padding: 20px; border-radius: 10px; border: 1px solid #e0e0e0;">
            <h2 style="color: #009688;">💬 Portfolio Contact Message</h2>
            <hr>
            <p><strong>Name:</strong> {data['fullname']}</p>
            <p><strong>Email:</strong> {data['email']}</p>
            <p><strong>Mobile:</strong> {data['mobile']}</p>
            <p><strong>Subject:</strong> {data['subject']}</p>
            <p><strong>Message:</strong><br>{data['message']}</p>
            <hr>
            <small>Received via KatetaTech Portfolio Site | {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</small>
        </div>
    </body>
    </html>
    """

    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        server.starttls()
        server.login(EMAIL_FROM, EMAIL_PASS)
        server.send_message(msg)

    logging.info(f"{data['fullname']} | {data['email']} | {data['mobile']} | {data['subject']}")

def is_online(host="8.8.8.8", port=53, timeout=3):
    try:
        socket.setdefaulttimeout(timeout)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        return True
    except Exception:
        return False

def backup_message(data):
    message = (
        f"{'-'*60}\n"
        f"📩 NEW MESSAGE\n"
        f"🕓 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"👤 Name: {data['fullname']}\n"
        f"📧 Email: {data['email']}\n"
        f"📱 Mobile: {data['mobile']}\n"
        f"📌 Subject: {data['subject']}\n"
        f"💬 Message:\n{data['message']}\n"
        f"{'-'*60}\n\n"
    )

    # Wait for online status to write
    while not is_online():
        print("🔌 Waiting for network to be online to write backup...")
        time.sleep(10)

    with open(LOCAL_BACKUP_PATH, "a", encoding="utf-8") as f:
        f.write(message)

def process_contact_form(data):
    if not is_valid_input(data):
        raise ValueError("Invalid input")

    send_email(data)


    # Optionally: send_sms(data) using Twilio or Africastalking

def send_sms_with_fallback(data):
    try:
        api_key = os.getenv("VONAGE_API_KEY")
        api_secret = os.getenv("VONAGE_API_SECRET")
        to_number = os.getenv("SMS_TO")
        from_name = os.getenv("SMS_FROM", "KatetaTech")

        if not api_key or not api_secret or not to_number:
            raise ValueError("Vonage SMS settings are missing")

        # Initialize Vonage client
        client = vonage.Client(key=api_key, secret=api_secret)
        sms = vonage.Sms(client)

        # Format message
        message_body = f"""[KATETA CONTACT]
Name: {data['fullname']}
Phone: {data['mobile']}
Msg: {data['message'][:100]}...
"""

        response = sms.send_message({
            "from": from_name,
            "to": to_number,
            "text": message_body.strip()
        })
        print("🔍 Vonage Response:", response)

        status = response["messages"][0]["status"]
        if status == "0":
            print("✅ SMS sent successfully.")
        else:
            error = response["messages"][0]["error-text"]
            logging.warning(f"⚠️ SMS failed: {error}")
            raise RuntimeError(f"SMS failure: {error}")

    except Exception as sms_error:
        logging.warning(f"⚠️ SMS Error: {sms_error}")
        print("⛔ SMS failed. Falling back to email only.")
        try:
            send_email(data)  # fallback to email
        except Exception as email_error:
            logging.error(f"❌ Email also failed: {email_error}")