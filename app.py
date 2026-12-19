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
    if st.session_state.stage == "asking_review":
      save_github_rating(
          user_input,
          st.session_state.user_name,
          st.session_state.points,
          st.session_state.co2,
      )
