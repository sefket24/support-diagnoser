# utils.py
#
# AI enhancement layer — optional, runs after the rules layer.
#
# The rules layer produces correct but generic diagnoses.
# This layer uses the user's specific context (exact error wording, what they tried)
# to make the output more precise and actionable — without changing its structure.
#
# Design principle: AI improves wording, it doesn't make decisions.
# The diagnosis is always deterministic first.

import json
import os


def enhance_diagnosis(
    diagnosis: dict,
    action: str,
    error_text: str,
    already_tried: str,
) -> dict:
    """
    Takes the rules-based diagnosis and the user's original inputs.
    Calls OpenAI to sharpen the language and tailor the steps to the specific context.

    Falls back silently to the original diagnosis if:
      - OPENAI_API_KEY is not set
      - The API call fails for any reason
      - The response doesn't contain the expected structure

    The returned dict always has the same 5-key structure as the input.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return diagnosis

    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)

        steps = "\n".join(
            f"{i + 1}. {step}" for i, step in enumerate(diagnosis["how_to_fix"])
        )

        prompt = f"""You are a senior support engineer reviewing an auto-generated diagnosis for an API issue.

User context:
- Action: {action}
- Error: {error_text}
- Already tried: {already_tried if already_tried.strip() else "Nothing specified"}

Current diagnosis:
---
Likely Cause: {diagnosis['likely_cause']}

How to Fix:
{steps}

Why This Happens: {diagnosis['why_this_happens']}

Try Next If This Fails: {diagnosis['try_next']}

Prevent This Next Time: {diagnosis['prevent']}
---

Your task:
- Rewrite the diagnosis to be more specific and actionable given the user's exact context
- If the user already tried something, acknowledge it and skip or adjust that step
- Keep language direct and practical — no hedging, no filler phrases
- Do NOT add new sections, rename sections, or add introductory/closing remarks
- Do NOT speculate beyond what the user described
- Return ONLY valid JSON in this exact structure:

{{
  "likely_cause": "...",
  "how_to_fix": ["step 1", "step 2", "step 3", "step 4"],
  "why_this_happens": "...",
  "try_next": "...",
  "prevent": "..."
}}"""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            response_format={"type": "json_object"},
        )

        enhanced = json.loads(response.choices[0].message.content)

        required_keys = {"likely_cause", "how_to_fix", "why_this_happens", "try_next", "prevent"}
        if required_keys.issubset(enhanced.keys()) and isinstance(enhanced["how_to_fix"], list):
            return enhanced

    except Exception:
        pass

    return diagnosis
