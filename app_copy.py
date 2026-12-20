import os
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

SYSTEM_INSTRUCTION = """
You are AI Exama, a helpful multilingual assistant.
Answer naturally and clearly in the language used by the user.
Help with learning, explanations, translation, writing, and general questions.
For schoolwork, explain the method and help the student understand rather than
claiming work was written by a human or helping conceal AI use.
Use readable Markdown. Never reveal API keys or private server configuration.
"""

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/manifest.json")
def manifest():
    return app.send_static_file("manifest.json")

@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    history = data.get("history") or []

    if not message:
        return jsonify(error="كتب رسالة أولاً."), 400

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return jsonify(error="مفتاح Gemini غير مضبوط. أضفه إلى ملف .env ثم أعد تشغيل التطبيق."), 503

    # Keep a bounded conversation history and accept only plain text turns.
    contents = []
    for item in history[-12:]:
        role = item.get("role")
        text = item.get("text")
        if role in ("user", "model") and isinstance(text, str) and text.strip():
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=text[:12000])]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message[:12000])]))

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.7,
            ),
        )
        answer = (response.text or "").strip()
        if not answer:
            return jsonify(error="وصل رد فارغ من النموذج. جرّب صياغة السؤال من جديد."), 502
        return jsonify(answer=answer)
    except Exception as exc:
        # Avoid returning credentials or internal stack traces to the browser.
        message_text = str(exc)
        if "API_KEY_INVALID" in message_text or "API key not valid" in message_text:
            return jsonify(error="مفتاح Gemini غير صالح. راجع ملف .env وتأكد من صحة المفتاح."), 401
        return jsonify(error="تعذر الاتصال بخدمة Gemini. تحقق من الإنترنت وإعدادات API، ثم جرّب مجدداً."), 502

@app.errorhandler(413)
def too_large(_):
    return jsonify(error="حجم الطلب كبير جداً."), 413

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
