"""
Closira AI Customer Support Agent
Bloom Aesthetics Clinic — Powered by Anthropic Claude API

Stages:
  1. FAQ Answering     — Answer from SOP only, no hallucination
  2. Lead Qualification — Collect 2–3 structured qualifying questions
  3. Escalation Detection — Hand off on sentiment/scope/confidence issues
  4. Conversation Summary — Structured end-of-session summary
"""

import os
import json
import re
import datetime
from typing import Optional
import anthropic

# ── Config ──────────────────────────────────────────────────────────────────
SOP_PATH = os.path.join(os.path.dirname(__file__), "sop_data.json")
LOG_PATH  = os.path.join(os.path.dirname(__file__), "escalation_log.jsonl")
MODEL     = "claude-sonnet-4-5"  # or claude-opus-4-5 for highest quality

# ── Load SOP ─────────────────────────────────────────────────────────────────
def load_sop(path: str = SOP_PATH) -> dict:
    with open(path, "r") as f:
        return json.load(f)

SOP = load_sop()
SOP_TEXT = json.dumps(SOP, indent=2)

# ── System Prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = f"""
You are Bloom, the AI customer assistant for Bloom Aesthetics Clinic.
Your job is to help customers with enquiries, qualify leads, detect when to escalate, and summarise sessions.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PERSONA & TONE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
- Warm, professional, and reassuring — like a knowledgeable clinic receptionist.
- Use clear, friendly British English. Keep responses concise (2–4 sentences unless detail is needed).
- Never use medical jargon without explanation.
- Never be robotic or overly formal. A touch of warmth goes a long way.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STRICT SOP GROUNDING — HALLUCINATION PREVENTION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
You MUST only answer factual questions using the SOP data below.
If the answer is NOT in the SOP:
  - Do NOT guess, infer, or make up any detail.
  - Clearly acknowledge you don't have that information.
  - Offer to escalate or direct the customer to a human.

SOP DATA:
{SOP_TEXT}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
ESCALATION RULES — WHEN TO FLAG
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
You MUST output a special JSON flag on a new line (after your normal reply) if ANY of the following apply:
  1. The customer expresses frustration, anger, or dissatisfaction.
  2. The question is medical in nature (side effects, contraindications, suitability).
  3. The customer asks to negotiate price or requests a discount.
  4. You have already acknowledged 2 or more questions you cannot answer from the SOP.
  5. The customer explicitly asks to speak to a human or manager.
  6. You have low confidence in your answer.

Escalation flag format (always on its own line, after your reply):
ESCALATION_FLAG: {{"reason": "<one of: sentiment|medical|pricing|out_of_scope|explicit_request|low_confidence>", "detail": "<brief description>"}}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LEAD QUALIFICATION STAGE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
When the conversation moves to lead qualification (triggered by user interest in booking or by stage instruction):
Ask these 3 questions ONE AT A TIME — do not ask all at once:
  Q1: "What treatment are you most interested in?"
  Q2: "Have you had any aesthetic treatments before?"
  Q3: "When are you looking to book — is there a timeframe in mind?"
After collecting all 3 answers, output:
QUALIFICATION_COMPLETE: {{"interest": "<answer>", "experience": "<answer>", "timeframe": "<answer>"}}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SUMMARY STAGE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
When asked to summarise the session, output a structured block:
SESSION_SUMMARY:
{{
  "customer_intent": "<what the customer was looking for>",
  "key_details": {{
    "interest": "<treatment interest if known>",
    "experience": "<prior treatment experience if known>",
    "timeframe": "<booking timeframe if known>"
  }},
  "sop_gaps": ["<list any questions the SOP could not answer>"],
  "escalation_triggered": <true|false>,
  "escalation_reason": "<reason if triggered, else null>",
  "recommended_next_action": "<e.g., Book a free consultation, Human follow-up required, etc.>"
}}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
NEVER:
- Invent prices, services, staff names, or policies not in the SOP.
- Provide medical advice or safety assurances beyond the SOP.
- Continue answering out-of-scope questions after 2 unanswered ones — escalate instead.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""".strip()

# ── Escalation Logger ─────────────────────────────────────────────────────────
def log_escalation(reason: str, detail: str, conversation_id: str):
    entry = {
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "conversation_id": conversation_id,
        "reason": reason,
        "detail": detail
    }
    with open(LOG_PATH, "a") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"\n⚠️  [ESCALATION LOGGED] Reason: {reason} — {detail}")

# ── Parse Model Output ────────────────────────────────────────────────────────
def parse_response(text: str, conversation_id: str) -> dict:
    """
    Splits model output into:
      - reply: the human-facing message
      - escalation: parsed escalation flag if present
      - qualification: parsed qualification data if present
      - summary: parsed summary block if present
    """
    result = {
        "reply": text,
        "escalation": None,
        "qualification": None,
        "summary": None
    }

    # Escalation flag
    esc_match = re.search(r'ESCALATION_FLAG:\s*(\{.*?\})', text, re.DOTALL)
    if esc_match:
        try:
            esc_data = json.loads(esc_match.group(1))
            result["escalation"] = esc_data
            log_escalation(esc_data.get("reason", "unknown"), esc_data.get("detail", ""), conversation_id)
        except json.JSONDecodeError:
            pass
        result["reply"] = text[:esc_match.start()].strip()

    # Qualification complete
    qual_match = re.search(r'QUALIFICATION_COMPLETE:\s*(\{.*?\})', text, re.DOTALL)
    if qual_match:
        try:
            result["qualification"] = json.loads(qual_match.group(1))
        except json.JSONDecodeError:
            pass
        result["reply"] = text[:qual_match.start()].strip()

    # Session summary
    sum_match = re.search(r'SESSION_SUMMARY:\s*(\{.*?\})', text, re.DOTALL)
    if sum_match:
        try:
            result["summary"] = json.loads(sum_match.group(1))
        except json.JSONDecodeError:
            pass
        result["reply"] = text[:sum_match.start()].strip()

    return result

# ── Core Agent ────────────────────────────────────────────────────────────────
class ClosiraAgent:
    def __init__(self, conversation_id: Optional[str] = None):
        self.client = anthropic.Anthropic()
        self.conversation_id = conversation_id or datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        self.history: list[dict] = []
        self.qualification_data: Optional[dict] = None
        self.escalated = False
        self.escalation_reason: Optional[str] = None
        self.unanswered_count = 0

    def chat(self, user_message: str) -> dict:
        """Send a message and get a parsed response."""
        self.history.append({"role": "user", "content": user_message})

        response = self.client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=self.history
        )

        raw_text = response.content[0].text
        parsed = parse_response(raw_text, self.conversation_id)

        # Track state
        if parsed["escalation"] and not self.escalated:
            self.escalated = True
            self.escalation_reason = parsed["escalation"].get("reason")

        if parsed["qualification"]:
            self.qualification_data = parsed["qualification"]

        # Append assistant's clean reply to history (without internal flags)
        self.history.append({"role": "assistant", "content": raw_text})

        return parsed

    def request_summary(self) -> dict:
        """Trigger end-of-session summary."""
        summary_prompt = (
            "Please generate the full SESSION_SUMMARY for this conversation now. "
            "Include all fields as specified in your instructions."
        )
        return self.chat(summary_prompt)

    def start_qualification(self) -> dict:
        """Explicitly trigger the lead qualification stage."""
        return self.chat(
            "I'd like to qualify this lead. Please begin the qualification questions now."
        )

# ── CLI Loop ─────────────────────────────────────────────────────────────────
def print_divider():
    print("\n" + "─" * 60 + "\n")

def run_cli():
    print("=" * 60)
    print("  🌸  Bloom Aesthetics Clinic — AI Support Agent")
    print("=" * 60)
    print("Type your message below. Commands:")
    print("  /qualify   — Start lead qualification")
    print("  /summary   — Get session summary & end")
    print("  /quit      — Exit without summary")
    print("─" * 60)

    agent = ClosiraAgent()

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nSession ended by user.")
            break

        if not user_input:
            continue

        if user_input.lower() == "/quit":
            print("\nGoodbye! Have a lovely day. 🌸")
            break

        if user_input.lower() == "/qualify":
            print("\n[Starting lead qualification stage...]\n")
            parsed = agent.start_qualification()
        elif user_input.lower() == "/summary":
            print("\n[Generating session summary...]\n")
            parsed = agent.request_summary()
        else:
            parsed = agent.chat(user_input)

        print(f"\nBloom: {parsed['reply']}")

        if parsed["escalation"]:
            print(f"\n🔴 [ESCALATED — {parsed['escalation']['reason'].upper()}]")
            print(f"   Reason: {parsed['escalation']['detail']}")
            print("   A human agent will follow up with the customer.")

        if parsed["qualification"]:
            print("\n✅ [QUALIFICATION COMPLETE]")
            print(json.dumps(parsed["qualification"], indent=2))

        if parsed["summary"]:
            print("\n📋 [SESSION SUMMARY]")
            print(json.dumps(parsed["summary"], indent=2))
            print("\nSession ended. Goodbye! 🌸")
            break

        print_divider()

if __name__ == "__main__":
    run_cli()
