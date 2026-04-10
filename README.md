## support-diagnoser

Most support tickets shouldn't exist.

This tool is a simple attempt at fixing that. It takes a common API issue, runs it through a lightweight rules layer, and returns a clear diagnosis with steps to fix it.

Instead of reacting to tickets, the goal is to prevent them.

This is the kind of thing I'd want sitting in front of a support team or plugged into an auto-response system.

---

## Demo Scenarios

### 1. Missing API Key → 401

**Input:**
- Action: Authenticate
- Error: "Unauthorized — no API key provided"
- Status code: 401
- Already tried: Nothing

**Output:**
```
Likely Cause
  Missing or invalid API key / authentication credentials

How to Fix
  1. Confirm your API key is included in every request
  2. Check the header name is correct (Authorization: Bearer <token>)
  3. Verify the key hasn't been revoked or rotated
  4. Make sure you're not mixing a test key with a production endpoint

Why This Happens
  The server couldn't verify your identity. Either no credentials were sent,
  or the credentials provided don't match any active API key in the system.

Try Next If This Fails
  Log outgoing request headers and confirm the Authorization header is present.
  Test with a known-good key in curl or Postman.

Prevent This Next Time
  Store API keys in environment variables. Add a startup check that validates
  credentials before the application begins handling requests.
```

---

### 2. Wrong Endpoint → 404

**Input:**
- Action: Send a request
- Error: "Not found"
- Status code: 404
- Already tried: Checked the URL visually

**Output:**
```
Likely Cause
  Incorrect endpoint URL or resource not found

How to Fix
  1. Double-check the full URL — base URL, path, version prefix, and path parameters
  2. Confirm the resource ID or slug in the path is valid and exists
  3. Check for typos in the endpoint path (e.g. /user vs /users)
  4. Verify you're hitting the correct environment base URL (staging vs production)

Why This Happens
  The server couldn't find anything at the URL you requested. This usually means
  the path is wrong, the resource doesn't exist, or there's an API version mismatch.

Try Next If This Fails
  Copy the exact URL from your request logs and compare it against the API reference
  character by character. Pay attention to trailing slashes and version segments.

Prevent This Next Time
  Centralize your base URL and API version in a config constant. Avoid hardcoding
  full endpoint URLs in multiple places.
```

---

### 3. Expired Token → 403

**Input:**
- Action: Authenticate
- Error: "Forbidden — token expired"
- Status code: 403
- Already tried: Re-generated the API key

**Output:**
```
Likely Cause
  Permission denied or token expired

How to Fix
  1. Check if the token has expired — decode the JWT and inspect the exp field
  2. Verify the API key has the required permission scope for this action
  3. Confirm you're accessing the correct environment (sandbox vs production)
  4. Review the required scopes for this endpoint in the API reference

Why This Happens
  Your credentials were recognized, but you don't have permission to perform this action.
  Common causes: expired tokens, API keys with limited scopes, or a restricted endpoint.

Try Next If This Fails
  Inspect the token expiry at jwt.io. Check your dashboard to confirm the key's
  permission scopes match what this endpoint requires.

Prevent This Next Time
  Implement automatic token refresh before expiry. Apply least-privilege when
  creating API keys — only grant the scopes actually needed.
```

---

## How to Run Locally

**Requirements:** Python 3.10+

```bash
# 1. Clone the repo
git clone https://github.com/yourname/support-diagnoser.git
cd support-diagnoser

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate      # macOS/Linux
.venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Set your OpenAI API key for AI enhancement
export OPENAI_API_KEY=sk-...   # macOS/Linux
set OPENAI_API_KEY=sk-...      # Windows

# 5. Run the app
streamlit run app.py
```

The app opens at `http://localhost:8501`.

The AI enhancement layer is optional. The tool works fully without an API key — the rules engine handles all diagnoses.

---

## How to Deploy

### Streamlit Cloud

1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io) and connect your GitHub account.
3. Click **New app**, select this repo, set the main file to `app.py`, and click **Deploy**.
4. To enable AI enhancement: go to **Settings → Secrets** in your Streamlit Cloud dashboard and add:
   ```
   OPENAI_API_KEY = "sk-..."
   ```

### Replit (Optional)

1. Go to [replit.com](https://replit.com) and create a new **Python** Repl.
2. Upload the project files or connect via GitHub.
3. In the Shell tab, run: `pip install -r requirements.txt`
4. Create a `.env` file with `OPENAI_API_KEY=sk-...` (or use Replit's Secrets panel).
5. Set the run command to: `streamlit run app.py --server.port 8080`
6. Click Run.

---

## Notes

### Extending into an API endpoint for auto-replies

The rules engine in `diagnosis_rules.py` is fully decoupled from the Streamlit UI. To use it as an API backend:

```python
from fastapi import FastAPI
from diagnosis_rules import diagnose

app = FastAPI()

@app.post("/diagnose")
def diagnose_issue(action: str, error: str, status_code: int = None, tried: str = ""):
    return diagnose(action, error, status_code, tried)
```

This endpoint could power an auto-reply bot that intercepts incoming support tickets, runs the rules layer, and sends a structured response before a human engineer ever sees the ticket.

### Integrating into support workflows

- **Intercom / Zendesk webhook**: POST incoming ticket data to the `/diagnose` endpoint, then inject the structured response as a first-reply draft for the support agent to review and send.
- **Slack bot**: Listen for messages in a `#api-errors` channel and respond with a diagnosis when a status code or error keyword is detected.
- **Internal docs portal**: Embed the Streamlit app in an internal tools page so developers can self-serve before opening tickets.
- **Pre-submit deflection**: Add the rules engine as a check in your ticketing form — if the issue matches a known pattern, surface the diagnosis before the ticket is submitted.
