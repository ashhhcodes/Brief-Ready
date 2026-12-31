# BriefReady API Contract (v1)

Owner: **Asrar Mulla** (backend) · Consumer: **Ashish Maurya** (React + TypeScript + Vite frontend integration)

All endpoints are stateless: the server **never** stores client messages or logs raw request bodies.

---

## 1. Canonical Character Offset Contract (CRITICAL)

- All `span: { "start": int, "end": int }` values returned and accepted by the API use **Python Unicode code-point offsets**, half-open `[start, end)`, 0-indexed.
  - Python invariant: `source_text[start:end] == quote`
- **JavaScript / TypeScript warning:** JS string indices count **UTF-16 code units**, not Unicode code points. Any character outside the BMP (U+10000+, e.g., emojis like `🚀`, `🎯`, `📅`, `✅`, `👍`) occupies **2 UTF-16 code units** (a surrogate pair) in JS, but **1 code point** in Python.
- **Repeated quotes:** Always locate highlights by exact `[start, end)` offset in `source_text`, **never** by `String.prototype.indexOf(quote)`.

### Frontend Conversion Helpers (TypeScript)

```ts
// Python Unicode code-point [start, end) -> JS UTF-16 slice indices [utf16Start, utf16End)
export function codePointsToUtf16Range(
  text: string,
  start: number,
  end: number
): [number, number] {
  let cpIndex = 0;
  let utf16Index = 0;
  let uStart = -1;
  let uEnd = -1;

  while (utf16Index < text.length) {
    if (cpIndex === start) uStart = utf16Index;
    if (cpIndex === end) {
      uEnd = utf16Index;
      break;
    }
    const cp = text.codePointAt(utf16Index)!;
    utf16Index += cp > 0xffff ? 2 : 1;
    cpIndex += 1;
  }
  if (cpIndex === start && uStart === -1) uStart = utf16Index;
  if (cpIndex === end && uEnd === -1) uEnd = utf16Index;
  return [uStart, uEnd];
}

// Extract exact substring using Python Unicode code-point offsets
export function sliceByCodePoints(text: string, start: number, end: number): string {
  const [uStart, uEnd] = codePointsToUtf16Range(text, start, end);
  return text.slice(uStart, uEnd);
}

// JS UTF-16 offset -> Python Unicode code-point offset
export function utf16ToCodePointOffset(text: string, utf16Offset: number): number {
  let cpIndex = 0;
  let i = 0;
  while (i < utf16Offset && i < text.length) {
    const cp = text.codePointAt(i)!;
    i += cp > 0xffff ? 2 : 1;
    cpIndex += 1;
  }
  return cpIndex;
}
```

Example:
- Source: `"🚀 Go live on 12 May 2027."`
- Python: `'🚀'` is 1 code point (`[0, 1)`), `"12 May 2027"` is `[13, 24)`.
- JS UTF-16: `'🚀'` is 2 units (`[0, 2)`), `"12 May 2027"` is `[14, 25)`.
- Calling `sliceByCodePoints(source, 13, 24)` returns `"12 May 2027"`.

---

## 2. Out-of-Order Response Safety

Every `POST /review` and `POST /check` request carries:
- `request_id: string` (unique per user action / UUID)
- `revision: int` (>= 0, monotonically increasing per draft session)

The server **echoes both** `request_id` and `revision` verbatim in the response. The frontend must discard any response where `response.revision < latestRevision` (or `response.request_id !== activeRequestId` for the same revision).

---

## 3. Source Indexing (`source_index`)

- `source_index = 0` → `original_text`
- `source_index = 1` → `replies[0]` (R1)
- `source_index = k` → `replies[k - 1]` (Rk)

---

## 4. `GET /health`

Non-blocking readiness probe. Never loads ML weights and waits at most `0.5s` for Ollama reachability.

### Response `200 OK`
```json
{
  "status": "ok",
  "rules_ready": true,
  "ml_loaded": false,
  "ml_available": false,
  "ollama_reachable": false,
  "ollama_model": "qwen2.5:1.5b-instruct",
  "offset_unit": "unicode_code_point",
  "version": "0.1.0"
}
```

---

## 5. `POST /review`

Runs Layer A (deterministic rules) and optionally Layer B (MiniLM + RRF + Ollama) according to `mode`.

### Request Body
```json
{
  "request_id": "req-001",
  "revision": 3,
  "original_text": "We need a website for our bakery with Home, Menu, and Contact. No online checkout. Maybe keep it minimal.",
  "replies": [
    {
      "label": "R1",
      "text": "Owner for copy is Priya. Also we don't want a blog."
    },
    {
      "label": "R2",
      "text": "Go live on 12 May 2027."
    },
    {
      "label": "R3",
      "text": "Maybe 17 May instead."
    }
  ],
  "mode": "rules_only"
}
```

Allowed `mode`: `"rules_only"` | `"rules_ml"` | `"full"`.
`replies` accepts either `{ "label": "R1", "text": "..." }` objects or plain strings (normalized internally to R1, R2, ...).

### Response `200 OK`
```json
{
  "request_id": "req-001",
  "revision": 3,
  "mode_requested": "rules_only",
  "mode_effective": "rules_only",
  "offset_unit": "unicode_code_point",
  "evidence": [
    {
      "id": "ev-001",
      "field_id": "pages",
      "status": "confirmed",
      "value": "Home, Menu, Contact",
      "quote": "with Home, Menu, and Contact",
      "span": { "start": 38, "end": 66 },
      "source_index": 0,
      "source_label": "Original",
      "has_negation": false,
      "has_condition": false,
      "qualifier": null,
      "confidence": 1.0,
      "origin": "rules",
      "needs_review": false
    },
    {
      "id": "ev-002",
      "field_id": "exclusions",
      "status": "excluded",
      "value": "online checkout",
      "quote": "No online checkout",
      "span": { "start": 68, "end": 86 },
      "source_index": 0,
      "source_label": "Original",
      "has_negation": true,
      "has_condition": false,
      "qualifier": "negation",
      "confidence": 1.0,
      "origin": "rules",
      "needs_review": false
    },
    {
      "id": "ev-009",
      "field_id": "budget",
      "status": "missing",
      "value": null,
      "quote": null,
      "span": null,
      "source_index": null,
      "source_label": null,
      "has_negation": false,
      "has_condition": false,
      "qualifier": null,
      "confidence": 1.0,
      "origin": "rules",
      "needs_review": false
    }
  ],
  "conflicts": [
    {
      "id": "cf-001",
      "field_id": "launch_date",
      "kind": "tentative_change",
      "summary": "Tentative reply in R3 proposes changing confirmed launch_date from R2 without approval.",
      "existing_evidence_id": "ev-005",
      "incoming_evidence_id": "ev-006",
      "existing_quote": "Go live on 12 May 2027",
      "existing_span": { "start": 0, "end": 22 },
      "existing_source_index": 2,
      "incoming_quote": "Maybe 17 May instead",
      "incoming_span": { "start": 0, "end": 20 },
      "incoming_source_index": 3,
      "resolution_status": "open",
      "requires_human_approval": true
    }
  ],
  "dependencies": [
    {
      "source_index": 2,
      "field_id": "launch_date",
      "affected_task_ids": ["task-launch-date"],
      "reason": "Suspended due to tentative change in R3"
    }
  ],
  "open_decisions": [
    {
      "id": "dec-001",
      "field_id": "launch_date",
      "reason": "conflict",
      "summary": "Confirm whether launch remains 12 May 2027 (R2) or shifts from tentative 17 May (R3).",
      "related_evidence_ids": ["ev-005", "ev-006"],
      "related_conflict_id": "cf-001"
    }
  ],
  "questions": [
    {
      "id": "q-001",
      "field_id": "launch_date",
      "priority": 1,
      "reason": "conflict",
      "question": "Your earlier reply confirmed 12 May 2027 and R3 mentioned 'Maybe 17 May instead' — which launch date should we keep?",
      "example_ids": [],
      "origin": "template"
    }
  ],
  "draft_brief": [
    {
      "field_id": "pages",
      "label": "Pages & Sitemap",
      "status": "confirmed",
      "text": "Home, Menu, Contact",
      "evidence_ids": ["ev-001"]
    },
    {
      "field_id": "launch_date",
      "label": "Launch Date",
      "status": "unclear",
      "text": "To be confirmed",
      "evidence_ids": ["ev-005", "ev-006"]
    },
    {
      "field_id": "budget",
      "label": "Budget",
      "status": "missing",
      "text": "To be confirmed",
      "evidence_ids": ["ev-009"]
    }
  ],
  "checklist": [
    {
      "id": "task-pages",
      "field_id": "pages",
      "title": "Structure pages: Home, Menu, Contact",
      "status": "proposed",
      "evidence_ids": ["ev-001"],
      "source_index": 0,
      "approved_by_human": false
    },
    {
      "id": "task-launch-date",
      "field_id": "launch_date",
      "title": "Plan launch milestone: 12 May 2027",
      "status": "suspended",
      "evidence_ids": ["ev-005", "ev-006"],
      "source_index": 2,
      "approved_by_human": false
    }
  ],
  "ml_matches": [],
  "fallbacks": {
    "ml_used": false,
    "ml_fallback_reason": null,
    "llm_used": false,
    "llm_fallback_reason": null,
    "template_question_count": 1
  },
  "latency_ms": {
    "rules": 2.4,
    "ml": 0.0,
    "retrieval": 0.0,
    "llm": 0.0,
    "total": 2.6
  }
}
```

### Evidence Status Invariants
- `confirmed` | `excluded` | `unclear`: `quote` MUST be non-empty string; `span` MUST be non-null `{ start, end }` with `0 <= start < end <= len(source)`; `source_index` MUST be non-null `int >= 0`.
- `missing`: `quote` MUST be `null`; `span` MUST be `null`; `source_index` MUST be `null`.
- `questions`: length is **at most 5**, conflicts first, deduplicated by `(field_id, reason)`.
- `draft_brief`: unresolved (`missing` or `unclear`) items render `"To be confirmed"`; never invent values.
- `checklist`: `approved_by_human` is always `false` from backend output; tasks impacted by an open conflict have `status: "suspended"`.

---

## 6. `POST /check`

Fast deterministic guard (**zero ML, zero LLM**). Verifies user-edited brief/checklist items against approved evidence records, exact substring spans, open conflicts, and latest revision.

### Request Body
```json
{
  "request_id": "chk-001",
  "revision": 3,
  "latest_revision": 3,
  "original_text": "We need a website with Home, Menu, and Contact. No online checkout.",
  "replies": [],
  "evidence": [
    {
      "id": "ev-001",
      "field_id": "pages",
      "status": "confirmed",
      "value": "Home, Menu, Contact",
      "quote": "with Home, Menu, and Contact",
      "span": { "start": 18, "end": 46 },
      "source_index": 0,
      "source_label": "Original",
      "has_negation": false,
      "has_condition": false,
      "qualifier": null,
      "confidence": 1.0,
      "origin": "rules",
      "needs_review": false
    }
  ],
  "conflicts": [],
  "items": [
    {
      "id": "edit-1",
      "field_id": "pages",
      "text": "Build a contact form",
      "evidence_ids": ["ev-001"],
      "cited_revision": 3,
      "human_approved": false
    }
  ]
}
```

### Response `200 OK`
```json
{
  "request_id": "chk-001",
  "revision": 3,
  "latest_revision": 3,
  "offset_unit": "unicode_code_point",
  "passed": false,
  "blocked_count": 1,
  "warning_count": 0,
  "findings": [
    {
      "item_id": "edit-1",
      "severity": "block",
      "code": "UNAPPROVED_SCOPE_ADDITION",
      "message": "Item introduces unapproved feature/action ('contact form') not backed by cited confirmed evidence ('with Home, Menu, and Contact').",
      "field_id": "pages",
      "evidence_id": "ev-001"
    }
  ],
  "span_checks": [
    {
      "evidence_id": "ev-001",
      "valid": true,
      "reason": null
    }
  ],
  "latency_ms": 0.4
}
```

### Finding Codes
| Code | Severity | Trigger |
|---|---|---|
| `INVALID_SPAN` | `block` | `source[start:end] != quote`, out-of-bounds span, missing source, or `missing` record with non-null quote/span |
| `STALE_REVISION` | `block` | `item.cited_revision < latest_revision` or `request.revision < latest_revision` |
| `OPEN_CONFLICT` | `block` | Item approves/commits a field with an unresolved conflict |
| `EXCLUDED_SCOPE` | `block` | Item commits something that matches an `excluded` evidence record |
| `UNAPPROVED_SCOPE_ADDITION` | `block` | Item adds a functional build action (e.g., `"Build a contact form"`, `"add blog"`, `"add checkout"`) not supported by cited `confirmed` evidence (e.g., `"Contact"` only naming a page) |
| `UNGROUNDED_ITEM` | `block` | Item cites no valid `confirmed` evidence and is not marked `To be confirmed` |
| `UNCERTAIN_EVIDENCE` | `warn` | Item cites an `unclear` / conditional evidence record without human approval |
| `NEEDS_HUMAN_APPROVAL` | `warn` | Item is otherwise valid but still awaiting explicit human approval |
