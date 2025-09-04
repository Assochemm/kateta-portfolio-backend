# backend/app.py

from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from contact_handler import backup_message, is_valid_input, send_sms_with_fallback
import os
import logging
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "https://assochemm.github.io"}})
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

# Rate limiter to prevent abuse (10 requests per IP per hour)
limiter = Limiter(get_remote_address, app=app, default_limits=["10 per minute", "100 per day"], storage_uri="memory://")

@app.route("/api/contact", methods=["POST"])
@limiter.limit("100 per hour")
def contact():
    data = request.get_json()
    if not is_valid_input(data):
        return jsonify({"status": "error", "message": "Invalid input"}), 400

    try:
        # send_email(data)
        send_sms_with_fallback(data)
        backup_message(data)
        return jsonify({"status": "success", "message": "Message sent successfully."}), 200
    except Exception as e:
        logging.error(str(e))
        return jsonify({"status": "error", "message": "Internal server error"}), 500

if __name__ == "__main__":
    app.run(debug=True)

