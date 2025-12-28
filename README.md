# Nornir – A Deterministic, AI-Augmented Scheduler

Nornir is a **local-first, deterministic task scheduling engine** that integrates with Google Calendar and uses AI **only as an accelerator**, never as an unquestioned decision-maker.

Its core principle is simple:

> **AI augments human reasoning – it does not replace it.**

Nornir treats scheduling as a constrained optimisation problem that must obey reality first, and only then accept intelligent assistance.

---

## Why Nornir Exists

Most “AI schedulers” fail for the same reason:

* they hallucinate
* they hide uncertainty
* they silently override constraints
* they remove human agency

Nornir takes the opposite approach.

* Deterministic logic enforces hard constraints
* AI is used where uncertainty is unavoidable (estimation, context)
* Every decision is inspectable
* Failure is explicit, not hidden

This makes Nornir **trustworthy**, extensible, and safe to iterate on.

---

## High-Level Architecture

Nornir is built as a **multi-stage pipeline**, not a monolithic AI prompt.

Each stage produces artifacts that can be inspected, logged, and verified.

### Core Flow

1. **Calendar Context Extraction**

   * Pulls future events from Google Calendar
   * Compresses them into a human-readable agenda
   * Stored in `calendar_events.txt`

2. **Task Estimation (AI-assisted)**

   * Uses an LLM to estimate task duration
   * Outputs enriched tasks to `tasks_with_estimates.json`
   * Estimates are advisory, not authoritative

3. **Time Chunking**

   * Calendar is divided into rolling, time-anchored chunks
   * First chunk starts *now*, not at midnight
   * Enables forward-looking scheduling

4. **Deterministic Scheduling**

   * Tasks are sorted by priority
   * First valid time slot wins
   * Hard constraints are always respected
   * Outputs `schedule.json`

5. **Calendar Write-Back**

   * Scheduled tasks are pushed to Google Calendar
   * All events include explicit start/end times and metadata

6. **(Future) Task Movement**

   * Uses fluidity scores to decide what *can* move
   * Never moves hard commitments
   * Human approval remains central

---

## Scheduling Philosophy

### Deterministic First

* No task is scheduled without passing hard constraints
* No overlaps
* No missing timezones
* No silent failures

### AI as an Assistant

AI is used for:

* time estimation
* contextual grouping (future)
* explaining decisions (future)
* suggesting alternatives (future)

AI is **not** used for:

* final scheduling decisions
* constraint enforcement
* silent optimisation

---

## Fluidity

Each scheduled task receives a **fluidity score**, which describes how movable it is later.

Fluidity is derived from:

* priority
* deadline proximity
* chunk placement

Example:

* High priority + deadline in chunk → `none`
* Medium priority + loose deadline → `low`
* Low priority + distant deadline → `high`

Fluidity exists to support **future task movement**, not v0 scheduling.

---

## File Structure

```text
Magnesium/Nornir/
├── .env
├── README.md
├── backend
│   ├── config
│   │   ├── config.ini
│   │   └── vault
│   │       ├── OAuth Creds.json
│   │       └── token.json
│   ├── modules
│   │   ├── smart_scheduling
│   │   │   ├── chunk_calendar.py
│   │   │   ├── estimate_time.py
│   │   │   ├── filter_chunk.py
│   │   │   ├── schedule.py
│   │   │   └── write_calendar.py
│   │   └── utils
│   │       ├── config.py
│   │       ├── grab_context.py
│   │       └── utils.py
│   ├── prompts
│   │   ├── chunks_filter.md
│   │   └── time_estimator.md
│   └── stores
│       ├── calendar_events.txt
│       ├── schedule.json
│       ├── tasks.json
│       └── tasks_with_estimates.json
├── logs
│   └── app.log
├── main.py
├── pyproject.toml
├── todo.md
└── uv.lock
```

---

## Setup

### 1. Clone the Repository

```bash
git clone <repo-url>
cd Nornir
```

### 2. Install Dependencies

Nornir uses `uv` for dependency management.

```bash
uv sync
```

### 3. Configure Google Calendar Access

* Place OAuth credentials in:

  ```
  backend/config/vault/OAuth Creds.json
  ```
* Tokens will be generated automatically on first run

### 4. Configure Settings

Edit:

```
backend/config/config.ini
```

This will later control:

* buffer sizes
* working hours
* chunk length
* AI enablement

---

## Running Nornir

```bash
python main.py
```

This will:

1. Fetch calendar context
2. Estimate task durations
3. Generate rolling chunks
4. Schedule tasks by priority
5. Write results to:

   * `backend/stores/schedule.json`
6. Push scheduled tasks to Google Calendar

---

## Outputs

### `tasks_with_estimates.json`

Tasks enriched with estimated duration.

### `schedule.json`

Final scheduling decisions, including:

* start/end times
* chunk placement
* fluidity
* explicit failure reasons

Nothing is hidden.

---

## Roadmap (from `todo.md`)

* Task movement engine (fluidity-aware)
* Obsidian integration (YAML metadata)
* AI-assisted explanations
* AI-supervised schedule alternatives
* Genetic algorithm exploration (with deterministic validation)
* Human-in-the-loop approvals

---

## Design Philosophy

> Nornir is not an AI scheduler.
> It is a **scheduler that can think faster with help**.

AI accelerates.
Determinism protects.
Humans decide.
However this README was infact made by ChatGPT, which coincidentally also helped me write most of this code. I did infact design the architecture, with a flowchart that is so unholy that it will not be shown until nicely polished.