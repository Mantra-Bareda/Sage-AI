# Product Requirements Document
## SAGE AI — Interactive Multi-Modal Study Interfaces & Note Customization

| Field | Value |
|---|---|
| **Document Owner** | Product Management |
| **Status** | Draft v1.0 — For Engineering Review |
| **Target Release** | Q3 2026 (Phased) |
| **Stakeholders** | Product, Engineering (Backend/Flask), Engineering (Frontend), AI/Prompt Engineering, QA, Design |

---

## 1. Overview & Objective

### 1.1 Problem Statement
SAGE AI currently converts uploaded syllabi into a single output format: long-form text notes followed by a static quiz. User telemetry and qualitative feedback point to a consistent failure mode we're calling **"reading fatigue"** — users open a generated note set, scroll for 30–60 seconds, and abandon the session before reaching the underlying content that actually helps them learn. Because there is only one presentation format, we are forcing a single learning modality (dense reading) on all users regardless of how they actually retain information, and we give users no way to inject their own learning preferences into the AI's output.

### 1.2 Objective
Transform SAGE AI from a **single-format note generator** into a **multi-modal study platform** where the same underlying syllabus content can be consumed as:
1. A **gamified, game-like progression map** (primary engagement driver, default view),
2. **Bite-sized swipeable micro-learning cards** (for fast review / mobile-first sessions), or
3. **Traditional long-form notes** (preserved for users who prefer it, and as the underlying content source for the other two modes).

In parallel, we will give users direct control over *how* the AI writes their notes via a pre-generation customization panel, including free-text prompt injection.

This is an additive architecture change: the AI content-generation pipeline is refactored to produce **one structured, chunked content object** that all three views render differently, rather than three independent generation pipelines. This is the single most important architectural decision in this PRD and governs the phasing below.

### 1.3 Goals
- Reduce note-abandonment rate (session ends within 60s of opening notes) by 40%.
- Increase average session length and D7 retention by introducing habit-forming game mechanics (streaks, EXP, unlockable progression).
- Give users agency over content style, increasing perceived relevance of AI output.
- Do all of this **without breaking or regressing the existing Traditional Notes + Quiz experience**, which remains a fully supported mode, not a deprecated legacy path.

### 1.4 Non-Goals (Out of Scope for this PRD)
- Multiplayer / social / leaderboard features (may be a future PRD building on the EXP system).
- Spaced-repetition scheduling engine (future consideration; this PRD only tracks completion, not recall decay).
- Native mobile app changes beyond responsive web gestures (swipe is implemented as a web touch/gesture interaction, not a native SDK feature).
- Monetization/paywall gating of specific modes (to be addressed in a separate pricing PRD).

### 1.5 Success Metrics

| Metric | Baseline | Target (90 days post full launch) |
|---|---|---|
| Note session abandonment (<60s) | ~X% (current analytics) | -40% relative |
| Avg. session length | baseline | +25% |
| D7 retention | baseline | +15% |
| % of syllabi generated using ≥1 customization option | 0% (feature doesn't exist) | 50%+ |
| Boss Fight completion rate (attempts that end in pass) | N/A | 65–80% (tuned for challenge without excessive frustration) |
| Mode distribution (A/B/C usage split) | N/A | Track only — informs future default-view decisions |

---

## 2. User Flow & User Experience

### 2.1 High-Level Flow

```
Upload Syllabus
      │
      ▼
[NEW] Note Customization Panel  ──(user sets style + optional custom prompt)
      │
      ▼
AI Generation (single structured pipeline — see Section 4)
      │
      ▼
Lands on [Mode A: Gamified Map] (default view)
      │
      ├── View Switcher ──► [Mode B: Swipe Cards]
      │
      └── View Switcher ──► [Mode C: Traditional Notes]
```

Content generated once is shared across all three modes. Switching modes mid-session does not regenerate content or lose progress — a user who has completed 3 of 8 nodes on the map and switches to Swipe Cards sees a progress indicator reflecting that same 3/8 state.

### 2.2 The View Switcher (Foundational UI Element)

- Persistent, always-visible UI element (segmented control / toggle group) present on every study screen, typically pinned to the top of the content viewport.
- Three states: **Map | Cards | Notes**, with the currently active mode visually highlighted.
- Switching is instantaneous (client-side re-render against already-fetched structured content); no loading spinner unless chunked card data hasn't been fetched yet, in which case a lightweight skeleton loader appears.
- State (scroll position / current node / current card index) is preserved per-mode in local component state and in the backend progress table, so returning to a mode restores the user's place.
- Accessibility: switcher must be keyboard-navigable and screen-reader labeled ("Study mode: Gamified Map, selected").

### 2.3 Mode A: Gamified Map (Default View)

**Structure**
- Each **Unit** from the syllabus renders as a **World** — a distinct visual chapter on the path (e.g., different background theme/color per world).
- Each **Topic** within a Unit renders as a **Level** — a circular node on a winding vertical path, connected by a curved line to the next node (visually modeled on Duolingo's path screen).
- Node states: `locked` (greyed out, not tappable), `unlocked/available` (tappable, pulsing highlight if it's the "next" node), `completed` (checkmark/star badge), `boss_locked` (final node of a unit, requires all preceding levels in that unit to be completed).

**Progression Mechanics**
- Topics must be completed sequentially — completing Level N unlocks Level N+1. No skipping ahead.
- Opening a level surfaces that topic's notes (rendered as the customized long-form content, possibly in a condensed "level" reading view) plus a short knowledge check.
- **EXP (Experience Points)** are awarded for two actions:
  1. Reading/completing a topic's notes (small, fixed EXP reward, awarded once).
  2. Passing that topic's Boss Fight or checkpoint quiz (larger EXP reward, scaled by performance).
- A visible EXP total and a simple level/rank (derived from cumulative EXP thresholds) is shown in a persistent header, reinforcing progress across the whole syllabus, not just the current unit.

**Boss Fights**
- Triggered at the final node of each Unit/World instead of a standard quiz.
- User starts with a fixed HP pool, default **3 hearts**.
- Presented with a sequence of MCQ questions drawn from that unit's content.
- Each incorrect answer deducts 1 HP (with clear visual/haptic feedback — heart-break animation).
- If the user answers enough questions correctly to finish the set before HP reaches 0 → **Victory**: unit marked complete, bonus EXP awarded, next World unlocked.
- If HP reaches 0 before completion → **Defeat**: user is returned to a retry screen; the unit remains locked at the boss node; no permanent penalty beyond needing to retry (progress on already-completed levels within that unit is NOT lost — only the boss attempt resets).
- Retry uses a reshuffled/re-sampled question set (not the identical failed set) to discourage pure memorization of question order and to keep repeat attempts meaningfully fresh, pulled from the same underlying topic content pool.

### 2.4 Mode B: Swipe Cards (Micro-learning)

- The same structured content is chunked into atomic, single-concept cards (see Section 4 for how chunking is produced by the generation pipeline, not the frontend).
- Each card shows exactly **one** of: a core concept explanation, a single formula with brief context, or a single analogy — never a mixed wall of text.
- Navigation:
  - **Mobile**: native touch swipe gestures (left = next, right = previous), implemented via touch event handling (e.g., a lightweight swipe/gesture library) with a snap-back animation on incomplete swipes.
  - **Desktop**: left/right arrow key support plus on-screen chevron buttons, and click-drag with mouse as a secondary affordance.
- A slim progress bar or "3 / 24" counter indicates position within the current topic's card stack.
- Cards belonging to a completed swipe-through count toward the same completion/EXP tracking as Mode A — finishing a topic's card stack in Swipe mode marks that topic's "notes read" milestone complete, exactly as reading it in Notes or Map mode would.
- Optional lightweight interactions per card: "star/bookmark" for later review, and a compact self-check ("Got it" / "Review again") tap that doesn't block navigation but feeds a simple per-card confidence signal for future spaced-repetition work (data collected now, not acted on in this release).

### 2.5 Mode C: Traditional Notes (Legacy View, Retained)

- Preserves the current long-form note reading experience essentially as-is today.
- The only functional changes: (1) notes rendered here now reflect whatever customization options the user selected pre-generation, and (2) reading/scrolling through a topic's notes in this view now also triggers the same "topic read" EXP/completion event used by the other two modes, so a user's progress stays unified regardless of which mode they actually study in.
- This mode remains fully functional standalone — a user could in principle never touch Map or Cards mode and have an experience indistinguishable from today's app, aside from the customization panel at generation time.

### 2.6 Customizable Notes Engine (Pre-Generation Panel)

Presented once, immediately after syllabus upload and before the AI generates any content.

- **Checkbox style modifiers** (multi-select, not mutually exclusive):
  - "Exam-Oriented" — prioritizes likely-tested facts, definitions, and past-paper-style emphasis.
  - "Code & Implementation Heavy" — for technical syllabi, biases toward code snippets, pseudocode, and implementation detail over pure theory.
  - "ELI5 Analogies" — simplifies language and leans on everyday analogies.
  - "Step-by-Step Walkthroughs" — restructures explanations as numbered procedural steps rather than prose.
- **Custom prompt textarea** — free text injected into the generation prompt (e.g., "Explain everything using Marvel movie analogies"), capped at a reasonable character limit (e.g., 500 characters) with basic client-side validation and server-side sanitization before it's interpolated into the AI prompt (see Section 4.3 for prompt-injection safety handling).
- Selections are saved per-user as a **default preference profile** that pre-fills (but does not lock) the panel on the next syllabus upload, and are also stored per-syllabus so regenerating notes for an existing syllabus reuses the same settings unless changed.
- A "Regenerate with new settings" action is available later from the Notes/Map view, re-opening this panel for an already-uploaded syllabus.

---

## 3. Database Schema Updates (SQLite)

The current schema (assumed) has at minimum `users`, `syllabi`, `units`, `topics`, and `notes` tables, plus some existing quiz-related table. Below are the **new tables** and **modifications to existing tables** required. All new tables use `INTEGER PRIMARY KEY AUTOINCREMENT` for internal IDs and foreign keys with `ON DELETE CASCADE` where a child record has no meaning without its parent.

### 3.1 Modifications to Existing Tables

```sql
-- Add ordering + boss-level flag + world theming to existing structural tables
ALTER TABLE units  ADD COLUMN world_order      INTEGER DEFAULT 0;
ALTER TABLE units  ADD COLUMN world_theme      TEXT DEFAULT 'default';   -- drives map visual skin
ALTER TABLE units  ADD COLUMN unit_exp_reward  INTEGER DEFAULT 100;      -- bonus EXP for boss fight victory

ALTER TABLE topics ADD COLUMN node_order       INTEGER DEFAULT 0;        -- sequence within unit's path
ALTER TABLE topics ADD COLUMN is_boss_level    BOOLEAN DEFAULT 0;        -- marks the final node of a unit
ALTER TABLE topics ADD COLUMN topic_exp_reward INTEGER DEFAULT 20;       -- EXP for reading/completing this node
```

### 3.2 New Table: `user_stats`
Tracks a user's aggregate gamification state. One row per user (or per user+syllabus if EXP should be scoped per-syllabus rather than account-wide — recommend account-wide for a stronger sense of overall progression).

```sql
CREATE TABLE user_stats (
    user_id           INTEGER PRIMARY KEY,
    total_exp         INTEGER NOT NULL DEFAULT 0,
    current_level     INTEGER NOT NULL DEFAULT 1,       -- derived from total_exp thresholds
    current_streak    INTEGER NOT NULL DEFAULT 0,
    last_active_date  DATE,
    updated_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### 3.3 New Table: `topic_progress`
Tracks per-topic completion state — powers node lock/unlock logic on the Map and completion badges everywhere.

```sql
CREATE TABLE topic_progress (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    topic_id        INTEGER NOT NULL,
    status          TEXT NOT NULL DEFAULT 'locked'
                        CHECK (status IN ('locked', 'unlocked', 'completed')),
    exp_awarded     INTEGER NOT NULL DEFAULT 0,
    completed_at    TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)  REFERENCES users(id)  ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE,
    UNIQUE (user_id, topic_id)
);

CREATE INDEX idx_topic_progress_user ON topic_progress(user_id);
```

### 3.4 New Table: `boss_fight_attempts`
Every attempt at a unit's Boss Fight, including failed ones, for analytics and retry logic.

```sql
CREATE TABLE boss_fight_attempts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    unit_id         INTEGER NOT NULL,
    starting_hp     INTEGER NOT NULL DEFAULT 3,
    ending_hp       INTEGER NOT NULL,
    result          TEXT NOT NULL CHECK (result IN ('victory', 'defeat', 'in_progress')),
    questions_seen  TEXT,          -- JSON array of question IDs served this attempt (for reshuffle-avoidance)
    started_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at    TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (unit_id) REFERENCES units(id) ON DELETE CASCADE
);

CREATE INDEX idx_boss_attempts_user_unit ON boss_fight_attempts(user_id, unit_id);
```

### 3.5 New Table: `note_customization_preferences`
Stores both the reusable per-user default profile and the per-syllabus snapshot actually used for a given generation run.

```sql
CREATE TABLE note_customization_preferences (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL,
    syllabus_id         INTEGER,                 -- NULL when this row is the user's saved default profile
    exam_oriented       BOOLEAN DEFAULT 0,
    code_heavy          BOOLEAN DEFAULT 0,
    eli5_analogies      BOOLEAN DEFAULT 0,
    step_by_step        BOOLEAN DEFAULT 0,
    custom_prompt_text  TEXT,                    -- free-text injection, sanitized before storage
    is_default_profile  BOOLEAN DEFAULT 0,
    created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)     REFERENCES users(id)    ON DELETE CASCADE,
    FOREIGN KEY (syllabus_id) REFERENCES syllabi(id)  ON DELETE CASCADE
);

CREATE INDEX idx_note_prefs_user ON note_customization_preferences(user_id);
```

### 3.6 New Table: `note_chunks`
The core structural change: AI generation output is split into addressable chunks that both Swipe Cards mode and (via aggregation) Traditional Notes mode render from — a single source of truth rather than two parallel content formats.

```sql
CREATE TABLE note_chunks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id        INTEGER NOT NULL,
    sequence_order  INTEGER NOT NULL,            -- render/swipe order within the topic
    chunk_type      TEXT NOT NULL
                        CHECK (chunk_type IN ('concept', 'formula', 'analogy', 'example', 'summary')),
    title           TEXT,                        -- short card headline, e.g. "Newton's Second Law"
    content         TEXT NOT NULL,                -- the actual chunk body (markdown-safe text)
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (topic_id) REFERENCES topics(id) ON DELETE CASCADE
);

CREATE INDEX idx_note_chunks_topic ON note_chunks(topic_id, sequence_order);
```

### 3.7 New Table: `card_review_signals` (lightweight, forward-looking)
Captures the optional "Got it / Review again" tap in Swipe mode. Not acted upon this release, but cheap to capture now rather than retrofit later.

```sql
CREATE TABLE card_review_signals (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    chunk_id    INTEGER NOT NULL,
    signal      TEXT NOT NULL CHECK (signal IN ('got_it', 'review_again', 'bookmarked')),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id)  REFERENCES users(id)       ON DELETE CASCADE,
    FOREIGN KEY (chunk_id) REFERENCES note_chunks(id) ON DELETE CASCADE
);
```

### 3.8 Schema Summary Diagram

```
users ──< user_stats
      ──< topic_progress >── topics ──< note_chunks ──< card_review_signals
      ──< boss_fight_attempts >── units
      ──< note_customization_preferences >── syllabi
```

---

## 4. Backend API Updates (Flask + Gemini Prompting Logic)

### 4.1 Guiding Principle
Today's pipeline likely does: `upload → single Gemini call → save long-form text → render notes page`. The new pipeline must become: `upload → customization panel → single Gemini call requesting STRUCTURED JSON → parse into note_chunks + topic metadata → all three views render from that same structured store`. This is the change that lets us add two new UIs without maintaining three separate generation paths.

### 4.2 New / Modified Endpoints

**`POST /api/syllabus/<id>/customize`** *(new)*
Saves the user's chosen customization options for a specific syllabus prior to generation.
```json
// Request
{
  "exam_oriented": true,
  "code_heavy": false,
  "eli5_analogies": true,
  "step_by_step": false,
  "custom_prompt_text": "Explain everything using Marvel movie analogies"
}
// Response: 200 OK, echoes saved note_customization_preferences row
```

**`POST /api/syllabus/<id>/generate`** *(modified)*
Now reads the saved customization row, assembles the dynamic system prompt (Section 4.3), and requests structured JSON output from Gemini rather than free-form prose. Parses the response into `topics`, `note_chunks`, and quiz/boss-fight question banks in a single transaction. Returns a generation job/status object since this may run asynchronously for large syllabi.

**`GET /api/syllabus/<id>/map`** *(new)*
Returns the full map structure for rendering Mode A: worlds (units), their ordered levels (topics), and this user's `topic_progress` status for each node, plus current `user_stats`.

**`GET /api/topics/<id>/cards`** *(new)*
Returns the ordered `note_chunks` for a topic, formatted for Swipe Cards mode.

**`GET /api/topics/<id>/notes`** *(modified)*
Existing endpoint for Traditional Notes mode; now assembles its long-form view by concatenating that topic's `note_chunks` in order (with type-aware formatting) instead of reading a single flat text blob, so Mode C and Mode B are guaranteed to stay in sync.

**`POST /api/topics/<id>/complete`** *(new)*
Fired when a user finishes reading a topic (in any of the three modes). Marks `topic_progress.status = 'completed'`, awards `topic_exp_reward` to `user_stats.total_exp`, and — if this was the last non-boss node in its unit — unlocks the boss node.

**`POST /api/units/<id>/boss-fight/start`** *(new)*
Initializes a `boss_fight_attempts` row with `starting_hp = 3`, samples a question set from the unit's content, and returns the first batch of questions (excluding correct-answer data, obviously).

**`POST /api/units/<id>/boss-fight/answer`** *(new)*
```json
// Request
{ "attempt_id": 501, "question_id": 88, "selected_option": "B" }
// Response
{ "correct": false, "hp_remaining": 2, "next_question_id": 89 }
```
Deducts HP server-side on incorrect answers (never trust client-side HP state), and returns whether the attempt has ended (HP = 0 → defeat, or question set exhausted with HP > 0 → victory), triggering EXP award and unit unlock on victory via the same logic as `/topics/<id>/complete`.

**`POST /api/units/<id>/boss-fight/retry`** *(new)*
Starts a fresh `boss_fight_attempts` row, resampling questions while excluding (where the pool allows) the exact set from the immediately preceding failed attempt.

### 4.3 Gemini Prompting Logic Changes

**Structured output requirement.** The generation prompt must instruct Gemini to return a strict JSON object (no prose, no markdown fences) matching a defined schema, e.g.:
```json
{
  "topics": [
    {
      "title": "string",
      "chunks": [
        { "type": "concept|formula|analogy|example|summary", "title": "string", "content": "string" }
      ],
      "quiz_questions": [
        { "question": "string", "options": ["A", "B", "C", "D"], "correct_index": 0 }
      ]
    }
  ]
}
```
This single response populates `note_chunks` (feeds Cards + Notes) and the question bank (feeds Boss Fights) from one Gemini call per unit, avoiding redundant generation costs across modes.

**Dynamic system-prompt assembly from checkboxes.** Rather than one static prompt, the backend builds a system prompt by conditionally appending instruction fragments based on which customization flags are true, e.g.:
- `exam_oriented=True` → append: *"Prioritize facts, definitions, and details most likely to appear in exam questions."*
- `code_heavy=True` → append: *"Include relevant code snippets or pseudocode for technical concepts."*
- `eli5_analogies=True` → append: *"Use simple language and everyday analogies suitable for a beginner."*
- `step_by_step=True` → append: *"Structure explanations as clear, numbered step-by-step walkthroughs where applicable."*

**Custom free-text injection — safety handling.** The `custom_prompt_text` field is user-authored and must be treated as untrusted input to an LLM prompt:
- Server-side length cap (already enforced client-side, re-enforced server-side).
- Basic content filtering against obvious prompt-injection patterns attempting to override system-level instructions (e.g., attempts to instruct the model to ignore prior instructions, exfiltrate other users' data, or leave the educational domain entirely) before interpolation.
- The custom text is injected as a clearly delimited, labeled block (e.g., `"Additional style instruction from user (apply to tone/analogies only, do not override formatting schema): {sanitized_text}"`) rather than concatenated directly into the system instructions, so it cannot easily override the structural JSON-schema requirement itself.
- Gemini's response is still validated against the required JSON schema server-side after generation; malformed responses (e.g., if an injection attempt broke the schema) trigger a single automatic retry with a reinforced formatting instruction before surfacing an error to the user.

**Boss Fight question generation** reuses the same per-unit generation call rather than a separate prompt, ensuring boss questions are drawn from the same content the user actually studied, not a disconnected question bank.

### 4.4 Backward Compatibility Note
Existing syllabi generated under the old pipeline (flat text, no `note_chunks`) must remain viewable. On first access under the new system, run a one-time lightweight migration/backfill job that segments legacy flat notes into `note_chunks` using simple heuristics (e.g., paragraph/header-based splitting) so old content becomes available in all three modes without forcing users to regenerate. This backfill is best-effort for Cards mode quality; Traditional Notes rendering for legacy content should be visually identical to today regardless.

---

## 5. Phased Implementation Plan

The phases are strictly ordered. Each phase ships a working, non-breaking increment; the existing Traditional Notes + Quiz experience must remain fully functional at the end of every phase, including Phase 1.

### Phase 1 — Foundation: Data Model & Structured Generation Pipeline
**Goal:** Re-architect the content pipeline to produce structured, chunked output, without changing anything the user sees yet.

- Write and run all schema migrations from Section 3 (additive `ALTER TABLE` + new tables). No destructive changes to existing tables.
- Modify the Gemini generation call to request the structured JSON schema (Section 4.3) and parse it into `note_chunks` + existing quiz storage, running alongside a feature flag.
- Build the legacy-content backfill job (Section 4.4) and validate it against a sample of existing production syllabi.
- Update `GET /api/topics/<id>/notes` to assemble its response from `note_chunks` and confirm the rendered output is visually indistinguishable from today's Traditional Notes view.
- **No new UI ships in this phase.**

**Exit Criteria:** All existing users see zero change in the app; internally, 100% of newly generated syllabi (and backfilled legacy ones) populate `note_chunks` correctly, verified via QA spot-checks and schema validation logging.

**Key Risks:** Gemini failing to reliably return valid JSON at scale (mitigate with schema validation + retry logic, see 4.3); backfill heuristics producing poor chunk boundaries for old content (acceptable for v1, flagged for manual review queue rather than blocking).

---

### Phase 2 — Note Customization Engine
**Goal:** Ship the first user-facing change: the pre-generation customization panel.

- Build the customization panel UI (checkboxes + custom textarea) inserted into the upload flow.
- Implement `POST /api/syllabus/<id>/customize` and the `note_customization_preferences` read/write logic, including the per-user default-profile save/reuse behavior.
- Wire dynamic system-prompt assembly (Section 4.3) into the Phase 1 generation pipeline.
- Implement server-side sanitization/validation for the custom free-text field.
- Add the "Regenerate with new settings" entry point from the existing Notes view.

**Exit Criteria:** A user can select customization options, generate notes, and see those options reflected in the Traditional Notes output (the only view that exists so far). Regeneration works without data corruption or duplicate topic records.

**Key Risks:** Prompt injection attempts via the free-text field (mitigated per 4.3); customization causing inconsistent chunk quality (add prompt-engineering QA pass with representative test syllabi across subjects: STEM, humanities, code-heavy courses).

---

### Phase 3 — Swipe Cards Mode + View Switcher (Shell)
**Goal:** Ship the first new consumption mode and introduce the View Switcher, defaulting users to their current experience.

- Build the View Switcher UI component with all three states, but **default remains Traditional Notes** in this phase (Gamified Map doesn't exist yet).
- Implement `GET /api/topics/<id>/cards` and the Swipe Cards frontend: card rendering, swipe gesture handling (mobile), arrow-key/button navigation (desktop), progress indicator.
- Implement `POST /api/topics/<id>/complete` triggering from card-stack completion, and wire the same event from the existing Notes scroll-to-end behavior so completion tracking is unified from this point forward.
- Ship `card_review_signals` capture (bookmark / got-it / review-again) — capture only, no consuming feature yet.

**Exit Criteria:** Users can switch between Notes and Cards freely with shared completion state; Cards mode works on both mobile touch and desktop keyboard/mouse input; no regression to existing Notes/Quiz flow.

**Key Risks:** Poor chunk granularity making cards feel too sparse or too dense (tunable via prompt refinement from Phase 1/2 learnings); gesture conflicts with browser-native scroll/back-navigation on mobile (requires careful touch-event handling and QA across iOS Safari/Android Chrome).

---

### Phase 4 — Gamified Map: Path, Worlds, Levels & EXP (No Boss Fights Yet)
**Goal:** Ship the core map visualization and progression skeleton, deferring the highest-complexity piece (Boss Fights) to Phase 5.

- Implement `user_stats` and `topic_progress` read/write logic; implement `GET /api/syllabus/<id>/map`.
- Build the Map frontend: winding path rendering, world theming per unit, node states (locked/unlocked/completed), tap-to-open-level interaction leading into that topic's notes/cards.
- Implement sequential unlock logic: completing topic N unlocks topic N+1 within a unit.
- Implement EXP awarding on topic completion and the persistent EXP/level header display.
- Enable Gamified Map as a fully functional third option in the View Switcher; **do not yet change the default view** — ship behind a flag or as opt-in default toggle initially to gather stability data before flipping the global default.
- The final node of each unit is visually present but shows a "Coming Soon" / disabled state instead of a Boss Fight (since that's Phase 5), or, preferably, temporarily falls back to the existing standard quiz so the unit can still be completed end-to-end.

**Exit Criteria:** A user can traverse an entire unit node-by-node, earn EXP, and complete it via the existing standard quiz at the final node; map state persists correctly across sessions and stays in sync with progress made via Notes/Cards modes.

**Key Risks:** Sequential-unlock logic conflicting with users who already have partial progress from the old flat quiz system (needs a one-time progress-migration script mapping old completion records into `topic_progress`); path UI performance on very long syllabi with many nodes (implement virtualization/lazy rendering for long paths).

---

### Phase 5 — Boss Fights, Default View Cutover & Full Integration
**Goal:** Ship the signature Boss Fight mechanic, make Gamified Map the default experience, and close out cross-mode polish.

- Implement `boss_fight_attempts`, the HP/hearts mechanic, and the three boss-fight endpoints (`start`, `answer`, `retry`) with server-authoritative HP tracking.
- Build the Boss Fight frontend: hearts UI, damage feedback animation, victory/defeat screens, retry flow with resampled questions.
- Replace the Phase 4 fallback-quiz at unit-end nodes with the full Boss Fight experience.
- Switch the platform-wide default view from Traditional Notes to Gamified Map for new syllabus generations (existing in-progress syllabi retain the user's last-used mode to avoid disorienting an active study session).
- Full cross-mode QA pass: verify EXP, streaks, and completion state remain perfectly consistent no matter which mode(s) a user mixes across a study session.
- Instrument full analytics event tracking against the Section 1.5 success metrics (mode-switch events, boss-fight win/loss rates, card swipe-through rates, customization adoption rate).
- Staged rollout: percentage-based rollout of the new default (e.g., 10% → 50% → 100%) with success-metric monitoring at each stage before proceeding.

**Exit Criteria:** All three modes are fully functional and cross-consistent; Boss Fights are live; Gamified Map is the default for all new users; success metrics dashboard is live and reporting against Section 1.5 baselines.

**Key Risks:** Boss Fight difficulty tuning (too punishing → frustration/churn, too easy → mechanic feels pointless) — mitigate with the 65–80% target pass-rate as a tuning guardrail and adjust HP pool or question difficulty sampling post-launch; default-view cutover causing a perceived "redesign shock" for existing active users — mitigate via the staged rollout and by preserving each user's last-used mode rather than forcing everyone into Map on day one.

---

## 6. Summary of Phase Dependencies

| Phase | Depends On | Ships New User-Facing Surface? |
|---|---|---|
| 1. Structured Pipeline | — | No |
| 2. Customization Engine | Phase 1 | Yes — customization panel |
| 3. Swipe Cards + Switcher | Phase 1, 2 | Yes — Cards mode, View Switcher |
| 4. Gamified Map (core) | Phase 1, 3 | Yes — Map mode (opt-in default) |
| 5. Boss Fights + Cutover | Phase 4 | Yes — Boss Fights, Map as global default |

This ordering ensures the riskiest architectural change (Phase 1's pipeline rewrite) happens first and invisibly, customization and the least complex new UI (Cards) validate the new data model under real usage before the most complex feature (Boss Fights, with server-authoritative HP and retry logic) is attempted, and the default-view cutover — the highest-risk change to the core user experience — happens last, only once every dependent system has already proven stable in production.
