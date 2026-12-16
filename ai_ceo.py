import os
import json
import smtplib
import urllib.request
from datetime import datetime, timezone
from email.mime.text import MIMEText

GROQ_KEY = os.environ["GROQ_API_KEY"]
MJ_USER = os.environ["MAILJET_API_KEY"]
MJ_PASS = os.environ["MAILJET_SECRET_KEY"]
TARGET_EMAIL = "apex.grc.ai@outlook.com"

GROQ_ENDPOINT = "https://" + "https://groq.com"
MAILJET_HOST = "in-v3." + "mailjet.com"

def call_groq(prompt, json_mode=False):
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        GROQ_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {GROQ_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        }
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]

def send_email(subject, body):
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = TARGET_EMAIL
    msg["To"] = TARGET_EMAIL
    with smtplib.SMTP(MAILJET_HOST, 587) as server:
        server.starttls()
        server.login(MJ_USER, MJ_PASS)
        server.sendmail(TARGET_EMAIL, [TARGET_EMAIL], msg.as_string())

def main():
    tracker_file = "venture_tracker.json"
    history = []
    if os.path.exists(tracker_file):
        with open(tracker_file, "r", encoding="utf-8") as f:
            history = json.load(f)

    past_names = [item.get("name", "") for item in history]

    idea_prompt = (
        f"You are an Autonomous Venture Strategist. Past ideas already built: {past_names}. "
        "Invent 1 brand-new, zero-hustle digital micro-product or micro-SaaS solvable as a single-file web app "
        "that requires zero ongoing maintenance and can sell globally. "
        "Return ONLY valid JSON with keys: 'slug' (snake_case), 'name', 'pitch', 'monetization', 'spec'."
    )
    raw_idea = call_groq(idea_prompt, json_mode=True)
    idea = json.loads(raw_idea)

    build_prompt = (
        f"Build the complete, single-file production HTML/CSS/JS MVP for: {idea['name']}.\n"
        f"Specification: {idea['spec']}\n"
        "Include modern dark-mode UI, full working JavaScript logic, and zero placeholders. Output ONLY raw HTML code."
    )
    html_code = call_groq(build_prompt).strip().removeprefix("```html").removesuffix("```").strip()

    folder = os.path.join("ventures", idea["slug"])
    os.makedirs(folder, exist_ok=True)
    index_path = os.path.join(folder, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html_code)

    history.append({
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "name": idea["name"],
        "slug": idea["slug"],
        "path": index_path,
        "status": "Built - Ready for CEO Approval"
    })
    with open(tracker_file, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    briefing = (
        f"AUTONOMOUS CEO BRIEFING — {idea['name']}\n\n"
        f"1. WHAT WAS BUILT: {idea['pitch']}\n"
        f"2. SAVED IN GITHUB: {index_path}\n"
        f"3. MONETIZATION: {idea['monetization']}\n"
        f"4. CEO DECISION NEEDED: Reply 'DEPLOY' or enable GitHub Pages on /{folder} to launch live."
    )
    send_email(f"AI CEO Build Ready: {idea['name']}", briefing)
    print("Success:", idea["name"])

if __name__ == "__main__":
    main()
