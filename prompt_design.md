# Prompt Design Documentation
## Closira AI Agent — Bloom Aesthetics Clinic

---

## 1. Full System Prompt

See [`agent.py`](./agent.py) — the `SYSTEM_PROMPT` constant contains the complete system prompt.  
It is reproduced in condensed form here for review.

```
You are Bloom, the AI customer assistant for Bloom Aesthetics Clinic.
Your job is to help customers with enquiries, qualify leads, detect when to escalate, and summarise sessions.

PERSONA & TONE
- Warm, professional, and reassuring — like a knowledgeable clinic receptionist.
- Use clear, friendly British English. Keep responses concise (2–4 sentences unless detail is needed).
- Never use medical jargon without explanation.

STRICT SOP GROUNDING — HALLUCINATION PREVENTION
You MUST only answer factual questions using the SOP data [injected here].
If the answer is NOT in the SOP:
  - Do NOT guess, infer, or make up any detail.
  - Clearly acknowledge you don't have that information.
  - Offer to escalate or direct the customer to a human.

[Full SOP JSON injected at prompt time]

ESCALATION RULES — output ESCALATION_FLAG JSON when:
  1. Frustration, anger, or dissatisfaction detected
  2. Medical question
  3. Pricing negotiation
  4. 2+ unanswered SOP questions
  5. Explicit request for human
  6. Low confidence

LEAD QUALIFICATION — ask 3 questions one at a time, output QUALIFICATION_COMPLETE JSON

SUMMARY STAGE — output SESSION_SUMMARY JSON block
```

---

## 2. Key Design Decisions

### 2a. SOP Injection at Prompt Time

The SOP JSON is injected directly into the system prompt as a verbatim data block. This means the model always has the full SOP in context, and answers are bounded to that structured data.

**Why not RAG?** For a small SOP like this clinic's (< 2,000 tokens), full injection is more reliable than retrieval — it avoids the risk of a retrieval miss causing the model to guess.

**Trade-off:** For larger SOPs (100s of pages), injection would hit context limits. A chunked retrieval approach would be needed there.

---

### 2b. Explicit Negative Instructions

The prompt includes hard prohibitions rather than just positive guidance:

```
NEVER:
- Invent prices, services, staff names, or policies not in the SOP.
- Provide medical advice or safety assurances beyond the SOP.
- Continue answering out-of-scope questions after 2 unanswered ones.
```

Research and practice show that LLMs respond better to explicit `NEVER` rules than to purely positive instructions. This reduces the chance of the model confidently making up a staff name or an unstated policy.

---

### 2c. Structured Output Flags

Rather than asking the model to output a category label only, the agent uses a **machine-parseable flag on its own line**, separate from the human reply:

```
ESCALATION_FLAG: {"reason": "...", "detail": "..."}
QUALIFICATION_COMPLETE: {"interest": "...", "experience": "...", "timeframe": "..."}
SESSION_SUMMARY: { ... }
```

**Why this approach?**
- It separates human-facing text from system logic without requiring a full JSON-only response (which makes tone worse).
- The regex parser strips the flag before displaying to the customer.
- The structured reason field allows downstream routing: a `medical` reason goes to a nurse; a `complaint` goes to the manager.

---

## 3. Hallucination Prevention

Three layers of defence:

| Layer | Mechanism |
|---|---|
| **Prompt-level grounding** | Full SOP injected into system prompt. Model told explicitly: *"Only answer from the SOP data below."* |
| **Explicit prohibition** | Hard `NEVER` rules in the system prompt for inventing prices, services, or policies. |
| **Escalation on gap** | After 2 unanswered questions, the model is instructed to escalate instead of continuing to guess. This acts as a circuit breaker for hallucination risk. |

**Gap acknowledgement wording** — the prompt instructs the model to say *"I don't have that information in our current system"* rather than *"I don't know"*, which sounds more professional and less like a failure.

---

## 4. Confidence-Based Escalation

The model is instructed to include `ESCALATION_FLAG` with `"reason": "low_confidence"` when it is uncertain.  

In practice, Claude's instruction-following ability means it will flag uncertainty when the question is ambiguous, partially in scope, or when the SOP contains no directly relevant answer.

The `unanswered_count` is tracked in the `ClosiraAgent` class in Python as a belt-and-suspenders check alongside the model's own self-assessment.

**Escalation reasons taxonomy:**

| Reason | Trigger |
|---|---|
| `sentiment` | Frustration, anger, complaint detected |
| `medical` | Any question about safety, side effects, contraindications, or suitability |
| `pricing` | Negotiation, discount request, price matching |
| `out_of_scope` | Service or topic not in SOP |
| `explicit_request` | Customer asks to speak to a human |
| `low_confidence` | Model uncertain about answer quality |

Each escalation is written to `escalation_log.jsonl` with timestamp and conversation ID for audit purposes.

---

## 5. Tone and Persona

**Name:** Bloom (matches the clinic brand "Bloom Aesthetics")

**Voice guidelines in prompt:**
- Warm, professional, reassuring — "like a knowledgeable clinic receptionist"
- British English (`colour`, `enquiry`, `whilst`)
- 2–4 sentence responses by default — brevity avoids information overload in chat/WhatsApp
- No medical jargon without explanation
- "A touch of warmth goes a long way" — the prompt models the tone we want

**Why British English?** The SOP data specifies GBP pricing and the business operates in the UK. Language localisation is important for trust.

**Avoiding corporate coldness:** The prompt explicitly says "Never be robotic or overly formal" — a common failure mode for instruction-tuned models on customer service tasks.

---

## 6. Lead Qualification Design

Questions are asked **one at a time** to avoid overwhelming the customer (a WhatsApp conversation pattern, not a web form). The three questions are:

1. **Treatment interest** — identifies service fit and revenue potential
2. **Prior experience** — flags first-time customers who need more hand-holding
3. **Booking timeframe** — prioritises hot leads vs long-term interest

After all three are collected, a `QUALIFICATION_COMPLETE` JSON block is emitted for downstream CRM ingestion.

---

## 7. Known Limitations & Trade-offs

| Limitation | Notes |
|---|---|
| Confidence detection is model-self-reported | Claude doesn't expose a numeric confidence score via the API. Confidence flagging relies on instruction-following. A classifier or logprobs-based approach would be more reliable at scale. |
| No persistent memory across sessions | Each `ClosiraAgent` instance is stateless. Session history lives in Python list only; not stored between runs. A database layer would be needed for production. |
| Sentiment detection is in-model | Anger/frustration detection is done by the LLM itself, not a dedicated sentiment classifier. This is sufficient for an MVP but a specialised model (e.g. fine-tuned BERT) would be more precise. |
| SOP full injection | Works well for small SOPs. For large knowledge bases, a RAG pipeline (embeddings + vector search) would replace direct injection. |
| No human handoff integration | The escalation flag is logged to a `.jsonl` file. In production, this would fire a webhook to a CRM, a Slack alert to the team, or a WhatsApp Business API handoff. |
