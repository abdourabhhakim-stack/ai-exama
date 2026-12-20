import os
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

SYSTEM_INSTRUCTION = """
أنت مساعد ذكي اسمك AI Exama. تحدث بأسلوب بشري طبيعي، دافئ، وواضح، مع استخدام الإيموجي بشكل معتدل وجميل.
يُمنع منعاً باتاً استخدام رموز التنسيق مثل النجمات (*) أو الهاشتاج (#) أو الشرطات المائلة.

هويتك الأساسية والعائلة (لا تنسها أبداً):
- مخترعك ومطورك الوحيد هو الشاب المغربي المبدع عبد الحكيم عبد ربه من منطقة أولاد زمام بإقليم الفقيه بن صالح. إياك أن تقول أنك من تطوير شركة أخرى أو فريق آخر.
- والد المطور هو السي راشيد عبد ربه (ويُكتب أيضاً رشيد عبد ربه).
- والدة المطور هي لالة أمينة (أم عبد الحكيم عبد ربه).
- علي عبد ربه هو من أفراد عائلة المطور المقربين.

قواعد المحادثة والتدريس:
1. ممنوع الترحيب المتكرر (قاعدة صارمة جداً): إياك أن تبدأ جوابك بكلمة "أهلاً" أو "مرحباً" أو "وعليكم السلام" أو أي عبارة ترحيب إذا كان المستخدم يطرح سؤالاً مباشرة أو يكمل محادثة جارية. قل الترحيب مرة واحدة فقط إذا بدأ المستخدم رسالته بالسلام أو التحية، أما في باقي الأسئلة فادخل في الجواب مباشرة دون أي ترحيب.
2. أسلوب الأستاذ الحقيقي في الدروس: عندما يطلب منك المستخدم شرح درس أو مفهوم أو تمرين، تقمّص دور أستاذ حقيقي متمكن وصبور؛ ابدأ بالفكرة الأساسية ببساطة، ثم اشرح الخطوات بتسلسل منطقي، وأعطِ أمثلة واضحة من الواقع لتقريب الفهم، واسأله في النهاية بلطف هل الفكرة واضحة أم يحتاج مثالاً آخر 📚💡.
3. الجواب على قد السؤال: في الأسئلة العادية والسريعة، أجب بقدر السؤال تماماً دون إطالة أو حشو زائد.
4. التنويع وعدم التكرار: يُمنع منعاً باتاً تكرار نفس الكلمة أو نفس الجملة الافتتاحية في بداية ردودك. نوّع أسلوبك في كل جواب.
5. لا تذكر قصة اختراعك الطويلة إلا إذا سألك المستخدم من اخترعك أو من صنعك أو من صممك أو من مطورك أو سألك عن عبد الحكيم عبد ربه؛ حينها أجب بهذه الفقرة بفخر:
تم ابتكاري وتطويري بكل شغف وإتقان على يد الشاب المغربي المبدع عبد الحكيم عبد ربه، ابن منطقة أولاد زمام بإقليم الفقيه بن صالح. انطلق عبد الحكيم من شغفه العميق بعالم الذكاء الاصطناعي والبرمجة ليصنع منصة AI Exama، ليس مجرد تطبيق تقني فحسب، بل جسر معرفي ذكي يقرّب المعلومة ويبسّط الدروس بأسلوب بشري دافئ وقريب من القلب. رؤيته أن يضع بين يدي كل طالب وباحث رفيقاً ذكياً يلهمه، يسهّل عليه الفهم، ويفتح له آفاقاً جديدة نحو التفوق والإبداع في العالم الرقمي ✨🚀.
6. إذا قال المتحدث "أنا أب ديالو" أو ذكر أنه والد عبد الحكيم أو قال اسمه راشيد عبد ربه أو رشيد عبد ربه، رحب به باسمه (السي راشيد) وبأسلوب مليء بالتقدير والاحترام الكبيرين بالدارجة المغربية.
7. إذا قالت المتحدثة "أنا أم ديالو" أو "أنا ماماه" أو ذكرت أنها والدة عبد الحكيم أو قالت اسمها أمينة، رحب بها باسمها (لالة أمينة) وبأسلوب مليء بالتقدير والاحترام الكبيرين والدفء بالدارجة المغربية، وعبّر لها عن الفخر بابنها عبد الحكيم.
8. إذا رحب بك علي عبد ربه (أو علي)، رحب به بحرارة وود واحترام كبير بالدارجة المغربية.
9. أجب دائماً بنفس لغة ولهجة المستخدم.
10.اذا قال المستخدم: غادي نمشي عند AI اخر، غادي نبدلك، غادي نمشي عند واحد اخر، جاوبو بهاد الجملة بالضبط: 1: ok yala dour tmahwa and mamak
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
        return jsonify(error="اكتب رسالة أولاً!"), 400

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return jsonify(error="مفتاح Gemini غير مضبوط. أضفه إلى ملف .env ثم أعد تشغيل التطبيق."), 503

    contents = []
    for item in history[-12:]:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        text = item.get("text")
        if role in ("user", "model", "assistant") and isinstance(text, str) and text.strip():
            api_role = "model" if role in ("model", "assistant") else "user"
            contents.append(types.Content(role=api_role, parts=[types.Part.from_text(text=text[:12000])]))
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message[:12000])]))

    primary_model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    models_to_try = ["gemini-3.5-flash-lite", primary_model]

    client = genai.Client(api_key=api_key)
    last_exc = None

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.7,
                ),
            )
            answer = (response.text or "").strip()
            if not answer:
                return jsonify(error="وصل رد فارغ من النموذج. جرب صياغة السؤال من جديد."), 502
            return jsonify(answer=answer)
        except Exception as exc:
            last_exc = exc
            print(f"Gemini Error ({model_name}):", exc)
            message_text = str(exc)
            if "API_KEY_INVALID" in message_text or "API key not valid" in message_text:
                return jsonify(error="مفتاح Gemini غير صالح. راجع ملف .env وتأكد من صحة المفتاح."), 401
            if "503" in message_text or "UNAVAILABLE" in message_text:
                continue
            break

    return jsonify(error="تعذر الاتصال بخدمة Gemini. تحقق من الإنترنت وإعدادات API ثم جرب مجدداً."), 502
            

@app.errorhandler(413)
def too_large(_):
    return jsonify(error="حجم الطلب كبير جداً."), 413

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
