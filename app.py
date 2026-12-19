import base64
import json
import urllib.error
import urllib.request
import streamlit as st

st.set_page_config(
    page_title="EcoChat AI - Carbon Credit Game", page_icon="🌍", layout="centered"
)
st.title("🌍 EcoChat: AI Carbon Credit Game")
st.caption(
    "Powered by real AI — chat naturally, survive the interrogation, and earn"
    " simulated carbon credits!"
)

api_key = ""
gh_token = ""
gh_repo = ""
try:
    api_key = st.secrets["GROQ_API_KEY"].strip()
    gh_token = st.secrets.get("GITHUB_TOKEN", "").strip()
    gh_repo = st.secrets.get("GITHUB_REPO", "").strip()
except Exception:
    pass


def get_github_url(repo):
    return "https://" + "api.github.com/repos/" + repo + "/contents/ratings.txt"


def load_github_ratings():
    if not (gh_token and gh_repo):
        return ""
    api_url = get_github_url(gh_repo)
    req = urllib.request.Request(
        api_url,
        headers={
            "Authorization": f"token {gh_token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "EcoChat-App",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
            return base64.b64decode(data["content"]).decode("utf-8")
    except Exception:
        return ""


def save_github_rating(rating_text, user_name="Player", points=0, co2=0):
    if not (gh_token and gh_repo):
        return
    api_url = get_github_url(gh_repo)
    headers = {
        "Authorization": f"token {gh_token}",
        "Accept": "application/vnd.github.v3+json",
        "Content-Type": "application/json",
        "User-Agent": "EcoChat-App",
    }
    sha, existing = None, ""
    try:
        r = urllib.request.urlopen(
            urllib.request.Request(api_url, headers=headers), timeout=8
        )
        data = json.loads(r.read().decode("utf-8"))
        sha = data["sha"]
        existing = base64.b64decode(data["content"]).decode("utf-8")
    except Exception:
        pass
    updated = (
        existing
        + f"- **{user_name}** ({points} pts, {co2} kg CO2):"
        f" {rating_text.strip()}\n"
    )
    payload = {
        "message": f"New rating from {user_name}",
        "content": base64.b64encode(updated.encode("utf-8")).decode("utf-8"),
    }
    if sha:
        payload["sha"] = sha
    try:
        urllib.request.urlopen(
            urllib.request.Request(
                api_url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="PUT",
            ),
            timeout=8,
        )
    except Exception:
        pass


saved_ratings = load_github_ratings()
recent_lines = [line for line in saved_ratings.strip().split("\n") if line][-8:]
past_feedback = ""
if recent_lines:
    past_feedback = (
        "\nPAST USER RATINGS & SUGGESTIONS TO APPLY IN THIS CHAT:\n"
        + "\n".join(recent_lines)
    )

with st.sidebar:
    if not api_key:
        api_key = st.text_input(
            "🔑 Paste Groq API Key (gsk_...)", type="password"
        ).strip()
        st.divider()

    st.header("📊 Live Stats")
    if "points" not in st.session_state:
        st.session_state.points = 50
        st.session_state.co2 = 0
        st.session_state.user_name = "Player"

    st.metric("Eco-Points", f"{st.session_state.points} pts")
    st.metric("Est. Annual CO2", f"{st.session_state.co2} kg")

    if st.button("🔄 Restart Game"):
        st.session_state.clear()
        st.rerun()

if not api_key:
    st.info(
        "👈 Paste your free Groq API key (starting with `gsk_`) in the sidebar to"
        " wake up EcoBot!"
    )
    st.stop()


def ask_groq_ai(messages, key):
    url = "https://" + "api.groq.com/openai/v1/chat/completions"
    payload = {
        "model": "openai/gpt-oss-120b",
        "messages": messages,
        "response_format": {"type": "json_object"},
        "temperature": 0.7,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "EcoChat-App/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        return result["choices"][0]["message"]["content"]


SYSTEM_PROMPT = f"""
You are EcoBot, a witty, playful, WhatsApp-style AI interrogator for a carbon credit game.
You are a REAL conversational AI—react naturally to whatever the user types, roast high-emission habits playfully, and hype up green habits.
{past_feedback}

You MUST always respond in valid JSON with these exact 4 keys:
{{
  "ai_message": "your WhatsApp-style reply with emojis and markdown formatting",
  "points_change": 0,
  "co2_added_kg": 0,
  "stage": "chatting"
}}

Rules:
1. Ask ONLY ONE question per turn. Keep messages punchy, fun, and clear.
2. STRICTLY apply any suggestions listed in PAST USER RATINGS & SUGGESTIONS above!
3. Calculate their actual earned simulated Carbon Credits based on their habits (ranging from 0.2 credits / ₹200 for high emitters up to 2.5 credits / ₹2,500 for super green lifestyles, where 1 Carbon Credit ≈ ₹1,000).
4. Conversation Flow:
   - Turn 1: User gives their name. Greet them by name, tell them they start with 50 points, and ask their age + if their lungs are healthy. (points_change = 0, stage = "chatting").
   - Turn 2: React playfully to their age/lungs (points_change MUST be 0). Ask what vehicle or transport they use daily. (stage = "chatting").
   - Turn 3: React to transport (-5 to -15 pts & +800 to +2500 kg CO2 for petrol cars/bikes; +10 to +15 pts for metro/bus/EV/walking). Ask about their high-power electricity usage—specifically heavy appliances like **AC, room heater, geyser, or microwave**. (stage = "chatting").
   - Turn 4: React to electricity (-5 to -10 pts & +900 to +1800 kg CO2 for heavy appliance usage; +10 pts for low usage). Ask about their diet (veg/plant-based vs heavy meat/dairy). (stage = "chatting").
   - Turn 5: React to diet (-5 pts & +600 kg CO2 for heavy meat; +10 pts & +100 kg CO2 for veg). Ask about fast-fashion / online shopping habits (briefly mention factories & delivery trucks emit CO2). (stage = "chatting").
   - Turn 6: React to shopping (-5 pts & +400 kg CO2 for frequent orders; +5 pts for mindful buying). Ask about screen time / streaming & e-waste habits (data centers & gadget mining emit CO2). (stage = "chatting").
   - Turn 7: React to screen time/e-waste (+/- 5 pts, 150-400 kg CO2). Set stage = "asking_credit_goal". In `ai_message`, give their **Earth Impact Summary** (mentioning how many mature trees are needed to absorb their CO2, where 1 tree = 21 kg/year) and then ask playfully:
       "Now, name your price! 💰 How many **Carbon Credits** (or how much ₹ money, where 1 credit ≈ ₹1,000) do you want to earn from your lifestyle?"
   - Turn 8 (User states how many credits/money they want):
       * Set stage = "asking_suggestions".
       * Compare what they guessed/asked for against what their actual habits earned (0.2 to 2.5 credits):
         - CASE A (If their guess is close to, equal to, or less than what they earned): Celebrate! Tell them *"BOOM! Yes, you got that! 🎉 Your green habits actually unlocked **[X] Carbon Credits (worth ~₹[Y])**!"* Then ask: *"Do you want to earn even **MORE** carbon credits and discover extra sustainable ways to boost your score? 🌍✨"*
         - CASE B (If they aimed HIGHER than what they earned): Tease them playfully! Tell them *"Love the ambition! 😎 You aimed for **[Goal]**, but based on your current CO2 footprint, you've only unlocked **[X] Carbon Credits (worth ~₹[Y])** so far."* Then ask: *"Want to know how you can earn that full amount? 🌍✨"*
   - Turn 9 (User replies whether they want suggestions or not):
       * Set stage = "asking_review".
       * If they agree / want suggestions: Give 5–6 super creative, punchy, action-oriented bullet points ("You should do this...") showing exact sustainable habits to adopt and how many extra credits/rupees each one unlocks!
       * If they decline: Tease them playfully ("Too cool for eco-tips? Respect! 😄").
       * In BOTH cases, end the message by asking for the Eco-Scale review: "Before you go save the world, rate our chat from 1 (Smoky Diesel Truck 🚛) to 5 (Fresh Himalayan Breeze 🏔️) and tell me one feature or question I should improve next!"
   - Turn 10 (after user gives their review): Thank them warmly, award +10 bonus Eco-Points (`points_change = 10`), and set `stage = "completed"`.
"""

if "messages" not in st.session_state:
    st.session_state.messages = [{
        "role": "assistant",
        "content": (
            "Hey there! 🌱 Before we save the planet, what is your name?"
        ),
    }]
    st.session_state.api_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    st.session_state.stage = "chatting"

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_input := st.chat_input("Reply like you're on WhatsApp..."):
    if len(st.session_state.messages) == 1:
        st.session_state.user_name = user_input.strip().title()

    if st.session_state.stage == "asking_review":
        save_github_rating(
            user_input,
            st.session_state.user_name,
            st.session_state.points,
            st.session_state.co2,
        )

    st.session_state.messages.append({"role": "user", "content": user_input})
    st.session_state.api_messages.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.markdown(user_input)

    try:
        raw_reply = ask_groq_ai(st.session_state.api_messages, api_key)
        turn_data = json.loads(raw_reply)
        ai_reply = turn_data.get("ai_message", "Tell me more! 🌱")
        pts = int(turn_data.get("points_change", 0))
        co2 = int(turn_data.get("co2_added_kg", 0))
        st.session_state.stage = turn_data.get("stage", "chatting")

        st.session_state.points += pts
        st.session_state.co2 += co2

        if pts > 0:
            ai_reply = ai_reply + f"\n\n(+{pts} Eco-Points! 🎉)"
        elif pts < 0:
            ai_reply = ai_reply + f"\n\n({pts} Eco-Points!)"

        st.session_state.api_messages.append(
            {"role": "assistant", "content": ai_reply}
        )
        st.session_state.messages.append(
            {"role": "assistant", "content": ai_reply}
        )

        if st.session_state.stage == "completed":
            st.balloons()

        st.rerun()

    except urllib.error.HTTPError as e:
        st.session_state.messages.pop()
        st.session_state.api_messages.pop()
        err_body = e.read().decode("utf-8", errors="ignore")
        st.error(f"Groq API Error ({e.code}): {err_body}")
    except Exception as e:
        st.session_state.messages.pop()
        st.session_state.api_messages.pop()
        st.error(f"Error: {e}")
