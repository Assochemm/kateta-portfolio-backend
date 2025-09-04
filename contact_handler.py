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
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;700&display=swap');
            body {{
                font-family: 'Montserrat', Arial, sans-serif;
                background: linear-gradient(135deg, #e0eafc 0%, #cfdef3 100%);
                padding: 40px;
            }}
            .container {{
                max-width: 600px;
                margin: auto;
                background: #fff;
                border-radius: 18px;
                box-shadow: 0 8px 32px rgba(44, 62, 80, 0.12);
                border: 1px solid #e0e0e0;
                padding: 32px 28px;
                transition: box-shadow 0.3s, transform 0.3s;
                animation: fadeIn 1.2s ease;
            }}
            .container:hover {{
                box-shadow: 0 16px 48px rgba(44, 62, 80, 0.18);
                transform: scale(1.03) rotate(-1deg);
            }}
            @keyframes fadeIn {{
                from {{ opacity: 0; transform: translateY(40px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}
            .logo-bar {{
                display: flex;
                justify-content: center;
                gap: 18px;
                margin-bottom: 18px;
                animation: logoFade 1.5s;
            }}
            .logo-img {{
                width: 48px;
                height: 48px;
                border-radius: 50%;
                box-shadow: 0 2px 8px rgba(0,0,0,0.08);
                transition: transform 0.4s, box-shadow 0.4s;
                border: 2px solid #009688;
                background: #e0f7fa;
            }}
            .logo-img:hover {{
                transform: scale(1.18) rotate(8deg);
                box-shadow: 0 6px 18px rgba(0,150,136,0.18);
                border-color: #00796b;
            }}
            @keyframes logoFade {{
                from {{ opacity: 0; transform: scale(0.7); }}
                to {{ opacity: 1; transform: scale(1); }}
            }}
            h2 {{
                color: #009688;
                font-weight: 700;
                letter-spacing: 1px;
                margin-bottom: 12px;
                text-align: center;
                animation: slideIn 1s cubic-bezier(.68,-0.55,.27,1.55);
                display: flex;
                align-items: center;
                justify-content: center;
                gap: 10px;
            }}
            .icon-animate {{
                display: inline-block;
                animation: iconBounce 1.2s infinite alternate;
            }}
            @keyframes iconBounce {{
                from {{ transform: translateY(0); }}
                to {{ transform: translateY(-8px); }}
            }}
            .info-row {{
                margin: 18px 0;
                padding: 12px 18px;
                border-radius: 8px;
                background: #f7f7f7;
                transition: background 0.3s;
                display: flex;
                align-items: center;
                gap: 10px;
            }}
            .info-row:hover {{
                background: #e0f7fa;
            }}
            .label {{
                color: #37474f;
                font-weight: 600;
                margin-right: 8px;
                transition: color 0.3s;
                display: flex;
                align-items: center;
                gap: 6px;
            }}
            .value {{
                color: #009688;
                font-weight: 500;
                transition: color 0.3s;
            }}
            .message-box {{
                background: #e0f2f1;
                border-left: 4px solid #009688;
                padding: 16px;
                border-radius: 8px;
                margin-top: 10px;
                font-size: 1.08em;
                transition: background 0.3s, border-color 0.3s;
                position: relative;
            }}
            .message-box:hover {{
                background: #b2dfdb;
                border-color: #00796b;
            }}
            .msg-icon {{
                position: absolute;
                top: -18px;
                right: 18px;
                font-size: 1.5em;
                color: #009688;
                animation: iconBounce 1.2s infinite alternate;
            }}
            .footer {{
                text-align: center;
                color: #888;
                font-size: 0.95em;
                margin-top: 28px;
                letter-spacing: 0.5px;
                animation: fadeIn 2s;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="logo-bar">
                <img src="cid:logo1" class="logo-img" alt="Logo 1" />
                <img src="cid:logo2" class="logo-img" alt="Logo 2" />
                <img src="cid:logo3" class="logo-img" alt="Logo 3" />
                <img src="cid:logo4" class="logo-img" alt="Logo 4" />
            </div>
            <h2><span class="icon-animate">💬</span> Portfolio Contact Message <span class="icon-animate">📨</span></h2>
            <hr style="border: none; border-top: 2px solid #009688; margin: 18px 0;">
            <div class="info-row"><span class="label"><span>👤</span>Name:</span> <span class="value">{data['fullname']}</span></div>
            <div class="info-row"><span class="label"><span>📧</span>Email:</span> <span class="value">{data['email']}</span></div>
            <div class="info-row"><span class="label"><span>📱</span>Mobile:</span> <span class="value">{data['mobile']}</span></div>
            <div class="info-row"><span class="label"><span>📌</span>Subject:</span> <span class="value">{data['subject']}</span></div>
            <div class="message-box"><span class="msg-icon">💡</span><span class="label">💬 Message:</span><br>{data['message']}</div>
            <hr style="border: none; border-top: 1px solid #e0e0e0; margin: 24px 0 10px 0;">
            <div class="footer">Received via KatetaTech Portfolio Site | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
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