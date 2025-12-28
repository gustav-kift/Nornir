# Nornir – TODO

This document tracks the planned work for Nornir, from the current deterministic scheduler to advanced optimisation and intelligence layers.

---

## ✅ Completed

### Architecture & Foundations
- [x] Define end-to-end smart scheduling architecture
- [x] Separate deterministic logic from LLM-based reasoning
- [x] Establish chunk-based calendar abstraction
- [x] Implement task time estimation via LLM
- [x] Implement chunk fit filter (deterministic + LLM fallback)
- [x] Persist enriched tasks with estimated minutes

### Scheduler v0 (Deterministic)
- [x] Parse calendar chunks into free time intervals
- [x] Apply burnout buffers (5 min before and after tasks)
- [x] Place tasks into first fitting interval
- [x] Compute and emit Fluidity metadata
- [x] Persist schedule output to `schedule.json`

---

## 🚧 In Progress / Next Up

### Move-Task Infrastructure (Critical Path)
- [ ] Extend calendar ingestion to extract event descriptions
- [ ] Parse YAML-style metadata from calendar event descriptions
  - `Fluidity`
  - `ScheduledBy`
  - `OriginalStart` / `OriginalEnd`
- [ ] Build deterministic move-task filter
  - Check only when task fails to fit
  - Prefer `Fluidity: high`
  - Fallback to `Fluidity: medium`
  - Never move `Fluidity: none`
- [ ] Implement conflict-safe relocation logic
  - Respect sleep / immovable blocks
  - Prefer minimal displacement
- [ ] Re-run scheduler after each move attempt

---

## 🧠 Scheduler v1 (Intelligent Placement)

### LLM-Assisted Scheduling
- [ ] Use LLM for ambiguous placement decisions only
- [ ] Group related tasks by project / context
- [ ] Encourage batching of similar cognitive work
- [ ] Introduce intentional breaks and recovery periods
- [ ] Add confidence and strain scoring to LLM outputs
- [ ] Harden prompts to avoid hallucination
- [ ] Enforce strict JSON-only outputs

### Genetic Algorithms (Exploration Phase)
- [ ] Learn fundamentals of genetic algorithms
- [ ] Define chromosome representation (schedule state)
- [ ] Define fitness function:
  - Deadline adherence
  - Burnout minimisation
  - Context switching penalties
  - Task fragmentation penalties
- [ ] Implement mutation operators
  - Task swaps
  - Task shifts
  - Chunk reassignment
- [ ] Compare GA output vs deterministic + LLM hybrid

---

## 🗂 Obsidian Integration

- [ ] Define Obsidian task metadata schema
- [ ] Sync scheduled tasks back to Obsidian notes
- [ ] Surface Fluidity and schedule info in YAML frontmatter
- [ ] Allow manual overrides from Obsidian
- [ ] Detect manual edits and respect user intent

---

## 🔁 Feedback & Learning Loop

- [ ] Track completed vs skipped tasks
- [ ] Track manual reschedules
- [ ] Use history to adjust:
  - EstimatedMinutes
  - Fluidity thresholds
  - Burnout buffers
- [ ] Prepare dataset for future fine-tuning

---

## 🧪 Hardening & Quality

- [ ] Add unit tests for:
  - Free interval extraction
  - Fluidity calculation
  - Move-task logic
- [ ] Add dry-run mode
- [ ] Add verbose debug mode
- [ ] Improve logging structure
- [ ] Error handling for malformed calendar data

---

## 🧭 Long-Term Ideas (Parked)

- Multi-day task splitting
- Energy-aware scheduling (circadian rhythms)
- Cross-calendar scheduling
- Team scheduling support
- Mobile companion / notifications

---

## Guiding Principles

- Deterministic first, intelligent second
- Never let LLMs violate hard constraints
- All intelligence must be overridable
- Scheduling decisions must be explainable
