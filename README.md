# 🌸 Closira AI Agent — Bloom Aesthetics Clinic

An AI-powered customer support workflow built with the Anthropic Claude API. Handles inbound customer enquiries across four stages: FAQ answering, lead qualification, escalation detection, and session summarisation.

---

## Project Structure

```
closira-agent/
├── agent.py              # Core AI workflow (all 4 stages)
├── run_tests.py          # Automated test runner for all 5 scenarios
├── sop_data.json         # SOP knowledge base (Bloom Aesthetics Clinic)
├── prompt_design.md      # System prompt + design decisions
├── escalation_log.jsonl  # Auto-generated escalation audit log
├── requirements.txt      # Python dependencies
├── test_transcripts/     # Auto-generated test conversation transcripts
│   ├── 01_in_sop_question.md
│   ├── 02_out_of_scope.md
│   ├── 03_escalation_sentiment.md
│   ├── 04_lead_qualification.md
│   └── 05_conversation_summary.md
└── README.md
```

---

## Setup

### 1. Clone the repo

```bash
git clone <your-repo-url>
cd closira-agent
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set your Anthropic API key

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

Or create a `.env` file:

```
ANTHROPIC_API_KEY=sk-ant-...
```

---

## Running the Agent

### Interactive CLI mode

```bash
python agent.py
```

You'll see a prompt. Type customer messages freely.

**Special commands:**
- `/qualify` — triggers the lead qualification stage
- `/summary` — generates session summary and ends the session
- `/quit` — exits without summary

### Run all test scenarios

```bash
python run_tests.py
```

This automatically runs all 5 required test scenarios and writes transcripts to `test_transcripts/`.

---

## The Four Stages

| Stage | What it does |
|---|---|
| **1. FAQ Answering** | Answers customer questions strictly from `sop_data.json`. Will not guess. |
| **2. Lead Qualification** | Asks 3 structured questions one at a time; outputs a qualification JSON block. |
| **3. Escalation Detection** | Detects frustration, medical questions, pricing negotiation, out-of-scope queries, or explicit requests for a human. Logs to `escalation_log.jsonl`. |
| **4. Conversation Summary** | At `/summary`, generates a structured JSON summary of intent, details collected, SOP gaps, and recommended next action. |

---

## SOP Data

The AI operates exclusively on `sop_data.json`:

- **Business:** Bloom Aesthetics Clinic
- **Hours:** Mon–Sat, 9 AM–7 PM
- **Services:** Botox (from £200), Dermal Fillers (from £250), Free Consultation
- **Booking:** WhatsApp or website; 24-hour cancellation required
- **Escalation triggers:** complaints, medical questions, pricing negotiation, 2+ unanswered questions

To use a different SOP, replace `sop_data.json` with your own JSON and update the schema accordingly.

---

## Escalation Logging

Every escalation is logged to `escalation_log.jsonl`:

```json
{"timestamp": "2024-01-01T12:00:00Z", "conversation_id": "20240101_120000", "reason": "medical", "detail": "Customer asked about side effects of Botox"}
```

Reasons: `sentiment` | `medical` | `pricing` | `out_of_scope` | `explicit_request` | `low_confidence`

---

## Dependencies

```
anthropic>=0.25.0
```

Python 3.9+ required.

---

## Trade-offs & Known Limitations

| Limitation | Detail |
|---|---|
| **Confidence flagging is model-self-reported** | Claude doesn't expose numeric confidence scores. The model self-reports low confidence via the system prompt instruction. A logprobs-based or classifier approach would be more precise at scale. |
| **No persistent storage** | Conversation history lives in memory only. Production would need a DB layer for multi-session continuity and CRM integration. |
| **In-model sentiment detection** | Anger/frustration detection is handled by the LLM, not a dedicated sentiment classifier. Sufficient for MVP; a fine-tuned BERT classifier would be more reliable. |
| **Full SOP injection** | The full SOP JSON is injected into every prompt. Works well for small SOPs (< 5k tokens). For large knowledge bases, a RAG pipeline would be needed. |
| **No real handoff integration** | Escalations are logged to a `.jsonl` file. Production would fire a webhook to CRM, Slack, or WhatsApp Business API. |
| **CLI only** | No web UI. A WhatsApp integration via Twilio or the WhatsApp Business API would be the next step for production. |

---

## Design Decisions

See [`prompt_design.md`](./prompt_design.md) for full documentation of:
- System prompt with reasoning
- Hallucination prevention approach
- Confidence-based escalation logic
- Tone and persona choices
