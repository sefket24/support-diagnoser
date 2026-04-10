# diagnosis_rules.py
#
# Rules layer — deterministic diagnosis engine.
# This is the core of the tool. It maps known error patterns (status codes,
# error keywords) to structured diagnosis objects. No AI, no ambiguity.
#
# Why this reduces support tickets:
#   Most API errors fall into a small number of repeatable patterns.
#   By codifying those patterns here, we can resolve them instantly
#   without involving a human support engineer.

STATUS_CODE_RULES = {
    400: {
        "likely_cause": "Malformed or invalid request body",
        "how_to_fix": [
            "Confirm the request body is valid JSON (no trailing commas, unquoted keys, etc.)",
            "Verify all required fields are present in the payload",
            "Check that field types match the spec — strings vs integers are a common mismatch",
            "Review the API reference for the exact required and optional parameters",
        ],
        "why_this_happens": (
            "The server received your request but couldn't parse or process it. "
            "This is almost always a client-side issue: a missing field, a wrong type, "
            "or invalid JSON formatting."
        ),
        "try_next": (
            "Enable request logging and inspect the raw payload being sent. "
            "Compare it line-by-line against a working example from the API docs."
        ),
        "prevent": (
            "Validate request payloads against the API schema before sending. "
            "Consider using a request builder or schema validator in your dev environment."
        ),
    },
    401: {
        "likely_cause": "Missing or invalid API key / authentication credentials",
        "how_to_fix": [
            "Confirm your API key is included in every request — it's easy to miss on retries",
            "Check the header name is correct (e.g. Authorization: Bearer <token>)",
            "Verify the key hasn't been revoked, rotated, or accidentally deleted",
            "Make sure you're not mixing a test key with a production endpoint (or vice versa)",
        ],
        "why_this_happens": (
            "The server couldn't verify your identity. Either no credentials were sent, "
            "or the credentials provided don't match any active API key in the system."
        ),
        "try_next": (
            "Log the outgoing request headers and confirm the Authorization header is present "
            "and correctly formatted. Test with a known-good key in a tool like curl or Postman."
        ),
        "prevent": (
            "Store API keys in environment variables, never in source code. "
            "Add a startup check that validates credentials before the application begins handling requests."
        ),
    },
    403: {
        "likely_cause": "Permission denied or token expired",
        "how_to_fix": [
            "Check if the token has expired — if using JWTs, decode it and inspect the exp field",
            "Verify the API key or account has the required permission scope for this action",
            "Confirm you're accessing the correct environment (sandbox vs production)",
            "Review the endpoint's required scopes in the API reference",
        ],
        "why_this_happens": (
            "Your credentials were recognized, but you don't have permission to perform this action. "
            "Common causes: expired tokens, API keys with limited scopes, or accessing a restricted endpoint."
        ),
        "try_next": (
            "Inspect the token expiry (decode the JWT at jwt.io). "
            "Check your dashboard to confirm the key's permission scopes match what this endpoint requires."
        ),
        "prevent": (
            "Implement automatic token refresh before expiry. "
            "Apply least-privilege when creating API keys — only grant the scopes actually needed."
        ),
    },
    404: {
        "likely_cause": "Incorrect endpoint URL or resource not found",
        "how_to_fix": [
            "Double-check the full URL — base URL, path, version prefix, and any path parameters",
            "Confirm the resource ID or slug in the path is valid and exists",
            "Check for typos in the endpoint path (e.g. /user vs /users)",
            "Verify you're hitting the correct environment base URL (staging vs production)",
        ],
        "why_this_happens": (
            "The server couldn't find anything at the URL you requested. "
            "This usually means the path is wrong, the resource doesn't exist, "
            "or there's an API version mismatch."
        ),
        "try_next": (
            "Copy the exact URL from your request logs and compare it against the API reference "
            "character by character. Pay attention to trailing slashes and version segments."
        ),
        "prevent": (
            "Centralize your base URL and API version in a config constant. "
            "Avoid hardcoding full endpoint URLs in multiple places — one change breaks everything."
        ),
    },
    500: {
        "likely_cause": "Server-side error — the issue is on the API provider's end",
        "how_to_fix": [
            "Wait 30–60 seconds and retry the exact same request",
            "Check the API provider's status page for active incidents",
            "If retrying programmatically, use exponential backoff (1s, 2s, 4s, 8s...)",
            "If the error persists beyond 10 minutes, open a support ticket with your request ID",
        ],
        "why_this_happens": (
            "The server encountered an unexpected internal condition. "
            "This is not caused by your request and is typically transient — "
            "it usually resolves on its own within a few minutes."
        ),
        "try_next": (
            "Capture the full response body — it often contains a request ID or trace ID. "
            "Include this reference when filing a support ticket so the provider can locate the failure."
        ),
        "prevent": (
            "Add retry logic with exponential backoff for all 5xx errors. "
            "Set up alerting if sustained 5xx rates exceed a threshold so you catch outages early."
        ),
    },
}

# Keyword rules match on the error text or 'already tried' field.
# These take priority over status codes when a match is found.
KEYWORD_RULES = {
    "timeout": {
        "likely_cause": "Network timeout — the request took too long and the connection was dropped",
        "how_to_fix": [
            "Increase the client-side timeout value in your HTTP client configuration",
            "Check your network connection stability — run a ping test to the API host",
            "If sending large payloads, consider pagination or chunking the data",
            "Test the same request from a different network to rule out local routing issues",
        ],
        "why_this_happens": (
            "A connection was established but the server didn't respond within the allowed time window. "
            "Causes include slow networks, oversized payloads, server-side processing delays, or throttling."
        ),
        "try_next": (
            "Run a traceroute to the API host to identify where latency is occurring. "
            "Test the same request with curl or Postman to rule out client-side timeout configuration."
        ),
        "prevent": (
            "Set sensible timeout values — not too short (causes false timeouts) and not too long (blocks threads). "
            "Implement retry logic specifically for timeout errors."
        ),
    },
    "dns": {
        "likely_cause": "DNS resolution failure — the domain name couldn't be resolved to an IP",
        "how_to_fix": [
            "Verify the domain name is spelled correctly in your configuration",
            "If the domain is newly created, wait for DNS propagation (up to 48 hours)",
            "Try switching to a public DNS resolver such as 8.8.8.8 or 1.1.1.1",
            "Flush your local DNS cache: `sudo dscacheutil -flushcache` (macOS) or `ipconfig /flushdns` (Windows)",
        ],
        "why_this_happens": (
            "Your system couldn't translate the domain name into an IP address. "
            "This can be caused by a propagation delay after a new domain or DNS record change, "
            "a misconfigured DNS record, or a stale local DNS cache."
        ),
        "try_next": (
            "Run `nslookup yourdomain.com` or `dig yourdomain.com` to check resolution. "
            "Compare the returned IP against your expected DNS records."
        ),
        "prevent": (
            "Don't use newly created or recently changed domains in production until DNS is fully propagated. "
            "Add DNS health checks to your monitoring setup."
        ),
    },
}

DEFAULT_RULE = {
    "likely_cause": "Unable to determine the cause from the information provided",
    "how_to_fix": [
        "Review the full error message and response body carefully — look for specific field names or codes",
        "Check the API documentation for this specific operation",
        "Enable verbose/debug logging to capture the full request and response cycle",
        "Isolate the issue with a minimal reproducible example (simplest possible request that fails)",
    ],
    "why_this_happens": (
        "Without a specific status code or recognizable error pattern, "
        "the root cause isn't clear from the information provided. "
        "More context is needed to narrow it down."
    ),
    "try_next": (
        "Collect the full request headers, request body, response headers, response body, "
        "and a timestamp. Include these when filing a support ticket."
    ),
    "prevent": (
        "Add structured error logging that captures the full request/response context "
        "whenever a failure occurs. This makes future diagnosis much faster."
    ),
}


def diagnose(action: str, error_text: str, status_code: int | None, already_tried: str) -> dict:
    """
    Main rules engine. Returns a structured diagnosis dict with 5 keys:
    likely_cause, how_to_fix, why_this_happens, try_next, prevent.

    Evaluation order:
      1. Keyword rules (timeout, DNS) — checked against error text + already tried
      2. Status code rules (400, 401, 403, 404, 500)
      3. Default fallback if nothing matches
    """
    combined_text = (error_text + " " + already_tried).lower()

    for keyword, rule in KEYWORD_RULES.items():
        if keyword in combined_text:
            return rule.copy()

    if status_code and status_code in STATUS_CODE_RULES:
        return STATUS_CODE_RULES[status_code].copy()

    return DEFAULT_RULE.copy()
