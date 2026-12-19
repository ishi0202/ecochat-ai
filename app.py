if user_input := st.chat_input("Reply like you're on WhatsApp..."):
  if len(st.session_state.messages) == 1:
    st.session_state.user_name = user_input.strip().title()

  if st.session_state.stage == "asking_review":
    save_github_rating(user_input)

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
    st.session_state.messages.append({"role": "assistant", "content": ai_reply})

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
def get_github_url(repo):
  return f"https://github.com{repo}/contents/ratings.txt"
def ask_groq_ai(messages, key):
  url = "https://groq.com"
