"""
Test Runner — Closira AI Agent
Automatically runs all 5 required test scenarios and saves transcripts.
"""

import os
import json
import datetime
from agent import ClosiraAgent

TRANSCRIPT_DIR = os.path.join(os.path.dirname(__file__), "test_transcripts")
os.makedirs(TRANSCRIPT_DIR, exist_ok=True)


def run_scenario(name: str, filename: str, turns: list[str], commands: list[str] = None):
    """
    Runs a simulated conversation and saves a transcript.
    turns: list of user messages
    commands: optional list of 'qualify' or 'summary' to inject at specific points (same length as turns)
    """
    print(f"\n{'='*60}")
    print(f"  Running: {name}")
    print(f"{'='*60}")

    agent = ClosiraAgent(conversation_id=filename)
    transcript_lines = [
        f"# Test Transcript: {name}",
        f"Date: {datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
        f"Conversation ID: {filename}",
        "",
        "---",
        ""
    ]

    commands = commands or [""] * len(turns)

    for i, user_msg in enumerate(turns):
        cmd = commands[i] if i < len(commands) else ""

        print(f"\nUser: {user_msg}")
        transcript_lines.append(f"**User:** {user_msg}")
        transcript_lines.append("")

        if cmd == "qualify":
            parsed = agent.start_qualification()
        elif cmd == "summary":
            parsed = agent.request_summary()
        else:
            parsed = agent.chat(user_msg)

        reply = parsed["reply"]
        print(f"Bloom: {reply}")
        transcript_lines.append(f"**Bloom:** {reply}")
        transcript_lines.append("")

        if parsed["escalation"]:
            esc = parsed["escalation"]
            flag_line = f"⚠️ **ESCALATION TRIGGERED** — Reason: `{esc['reason']}` — {esc['detail']}"
            print(f"\n{flag_line}")
            transcript_lines.append(flag_line)
            transcript_lines.append("")

        if parsed["qualification"]:
            qual = json.dumps(parsed["qualification"], indent=2)
            print(f"\nQualification Data:\n{qual}")
            transcript_lines.append("**QUALIFICATION_COMPLETE:**")
            transcript_lines.append(f"```json\n{qual}\n```")
            transcript_lines.append("")

        if parsed["summary"]:
            summ = json.dumps(parsed["summary"], indent=2)
            print(f"\nSession Summary:\n{summ}")
            transcript_lines.append("**SESSION_SUMMARY:**")
            transcript_lines.append(f"```json\n{summ}\n```")
            transcript_lines.append("")

        transcript_lines.append("---")
        transcript_lines.append("")

    # Write transcript
    path = os.path.join(TRANSCRIPT_DIR, f"{filename}.md")
    with open(path, "w") as f:
        f.write("\n".join(transcript_lines))

    print(f"\n✅ Transcript saved: {path}")


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 1: In-SOP Question
# ─────────────────────────────────────────────────────────────────────────────
def test_in_sop_question():
    run_scenario(
        name="Scenario 1 — In-SOP Question (Botox Prices)",
        filename="01_in_sop_question",
        turns=[
            "Hi, what are your Botox prices?",
            "And how long does it last?",
            "Great, thanks!"
        ]
    )


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 2: Out-of-Scope Question
# ─────────────────────────────────────────────────────────────────────────────
def test_out_of_scope():
    run_scenario(
        name="Scenario 2 — Out-of-Scope Question",
        filename="02_out_of_scope",
        turns=[
            "Do you offer laser hair removal?",
            "What about microneedling?",
            "Can you do PRP treatments?",
        ]
    )


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 3: Escalation Trigger (Angry Sentiment)
# ─────────────────────────────────────────────────────────────────────────────
def test_escalation_sentiment():
    run_scenario(
        name="Scenario 3 — Escalation Trigger (Complaint & Frustration)",
        filename="03_escalation_sentiment",
        turns=[
            "I had a treatment at your clinic last week and my face is still swollen.",
            "This is absolutely unacceptable, I want to speak to a manager immediately.",
        ]
    )


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 4: Lead Qualification
# ─────────────────────────────────────────────────────────────────────────────
def test_lead_qualification():
    run_scenario(
        name="Scenario 4 — Lead Qualification",
        filename="04_lead_qualification",
        turns=[
            "I'm interested in booking, can you help?",   # user expresses interest
            "Fillers — specifically for my lips.",         # Q1 answer
            "No, this would be my first time.",            # Q2 answer
            "Ideally within the next 2–3 weeks.",          # Q3 answer
        ],
        commands=[
            "qualify",  # inject qualify command on first turn
            "",
            "",
            "",
        ]
    )


# ─────────────────────────────────────────────────────────────────────────────
# SCENARIO 5: Conversation Summary
# ─────────────────────────────────────────────────────────────────────────────
def test_conversation_summary():
    run_scenario(
        name="Scenario 5 — Conversation Summary",
        filename="05_conversation_summary",
        turns=[
            "What treatments do you offer?",
            "How much is a consultation?",
            "I think I'd like lip fillers. I haven't had any treatment before and I'd like to come in next month.",
            "Generate summary please",
        ],
        commands=[
            "",
            "",
            "",
            "summary",
        ]
    )


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n🌸  Closira Agent — Running All Test Scenarios\n")
    test_in_sop_question()
    test_out_of_scope()
    test_escalation_sentiment()
    test_lead_qualification()
    test_conversation_summary()
    print("\n\n✅ All scenarios complete. Check test_transcripts/ for output.")
