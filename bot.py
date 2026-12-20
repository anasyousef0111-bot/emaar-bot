import os
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# حطي التوكنات بتاعة كل صفحة من Meta for Developers (أو من متغيرات البيئة)
PAGE_TOKENS = {
    "emaar": os.getenv("EMAAR_PAGE_TOKEN", "ضع_توكن_صفحة_إعمار_هنا"),
    "youssef": os.getenv("YOUSSEF_PAGE_TOKEN", "ضع_توكن_صفحة_يوسف_هنا"),
    "umm_anas": os.getenv("UMM_ANAS_PAGE_TOKEN", "ضع_توكن_صفحة_أم_أنس_هنا"),
}

VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "emaar_verify_11653")

CASH_REPLY = (
    "01015836173\n"
    "محفظه ان شاء الله \n"
    "بنفس اسم الصفحه \n"
    "جزاكم الله خيرا\n"
    "و ذا \n"
    "01126058049\n"
    "محغظه ان شاء الله \n"
    "بنفس اسم الصفحه \n"
    "يوسف محمد احمد"
)

BANK_REPLY = (
    "اسم الحساب: اعمار للتنميه والرعايه\n"
    "رقم الحساب (Account Number):\n"
    "1520001000009008\n"
    "رقم الآيبان (IBAN):\n"
    "EG570002015201520001000009008\n"
    "طريقة التبرع:\n"
    "1️⃣ افتح InstaPay\n"
    "2️⃣ اختار تحويل الأموال\n"
    "3️⃣ اختار إلى حساب بنكي\n"
    "4️⃣ البنك: بنك مصر\n"
    "5️⃣ اكتب رقم الحساب واسم المستفيد والمبلغ\n"
    "6️⃣ راجع البيانات وأكد التحويل ❤️"
)

# بيانات وقاعدة كلمات مفتاحية لكل صفحة
PAGES_CONFIG = {
    "emaar": {
        "name": "جمعية إعمار للتنمية والأعمار (رقم 11653)",
        "default_reply": "",
        "keywords": {
            ("كاش", "تبرع", "رقم تحويل", "اتصاللت كاش", "فودافون كاش", "كيفيه التبرع"): CASH_REPLY,
            ("رقم الجمعيه", "رقم البنك"): BANK_REPLY,
        },
    },
    "youssef": {
        "name": "يوسف الدندراوي",
        "default_reply": "",
        "keywords": {
            ("كاش", "تبرع", "رقم تحويل", "اتصاللت كاش", "فودافون كاش", "كيفيه التبرع"): CASH_REPLY,
            ("رقم الجمعيه", "رقم البنك"): BANK_REPLY,
        },
    },
    "umm_anas": {
        "name": "أم أنس",
        "default_reply": "",
        "keywords": {
            ("كاش", "تبرع", "رقم تحويل", "اتصاللت كاش", "فودافون كاش", "كيفيه التبرع"): CASH_REPLY,
            ("رقم الجمعيه", "رقم البنك"): BANK_REPLY,
        },
    },
}


def match_keyword_reply(page_key: str, text: str) -> str:
    cfg = PAGES_CONFIG.get(page_key, PAGES_CONFIG["emaar"])
    normalized = (text or "").strip().lower()
    for keys, reply in cfg["keywords"].items():
        if any(k in normalized for k in keys):
            return reply
    return cfg["default_reply"]


def send_message(page_key: str, recipient_id: str, text: str):
    token = PAGE_TOKENS.get(page_key)
    if not token or token.startswith("ضع_") or not text:
        return
    url = "https://graph.facebook.com/v21.0/me/messages"
    params = {"access_token": token}
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": text},
    }
    requests.post(url, params=params, json=payload, timeout=10)


@app.route("/webhook/<page_key>", methods=["GET", "POST"])
def webhook(page_key):
    if request.method == "GET":
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")
        if mode == "subscribe" and token == VERIFY_TOKEN:
            return challenge, 200
        return "Forbidden", 403

    data = request.get_json(silent=True) or {}
    if data.get("object") == "page":
        for entry in data.get("entry", []):
            for event in entry.get("messaging", []):
                sender_id = event.get("sender", {}).get("id")
                message = event.get("message", {})
                if sender_id and message and not message.get("is_echo"):
                    text = message.get("text", "")
                    reply = match_keyword_reply(page_key, text)
                    if reply:
                        send_message(page_key, sender_id, reply)
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
