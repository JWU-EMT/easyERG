# ERG Field Search Tool — Project Foundation

## What it is
An offline search tool for the PHMSA 2024 Emergency Response Guidebook (ERG), built for trained first responders. It is a **reference finder, not a decision-making or care-guidance tool** — the user is already trained and verifies everything against the real source text. The tool locates and surfaces official information fast; it does not advise on treatment or response.

## Source / corpus
- **PHMSA 2024 ERG** — a US government work, free to index and distribute.
- Obtained by **manually downloading** the free PDF from PHMSA's site and placing it in the project folder. The tool **reads the local PDF file** already present; it does NOT auto-download (the government site disallows automated downloading, and reading a local file is simpler and more reliable anyway).
- The ERG is a **lookup system**, not prose: material name OR 4-digit ID/UN number → guide number → numbered guide. 392 pages.
- Extraction confirmed clean and structured (ID lookup table, alphabetical name index, numbered guides all came through readable).

## Legal guardrails
- Only distribute content from **free / government sources** (ERG now; later possibly NHTSA National EMS Education Standards & Scope of Practice, state EMS protocols, CDC/NIH).
- **Do NOT bundle copyrighted textbooks** into anything shared or distributed.
- Personal-use indexing of a textbook the user owns stays **strictly personal and local** — never redistributed.
- For any shareable version, use a **"user uploads their own documents"** architecture so each user supplies materials they legally own. The tool ships with the free corpus only.

## Build sequence
1. ✅ **Extract clean text from the ERG** — DONE (392 pages, clean/structured).
2. **Build offline search over the ERG** (no AI synthesis): query → relevant passage / guide with source reference. Respect the ERG's lookup structure (ID number + name index → guide number → guide).
3. **Make search genuinely good and fast** — the real intellectual work; identical whether the final home is desktop or phone.
4. **Phone-accessible form** — likely an offline-capable web app (PWA) before any native iOS app. Target: works on a phone, offline, in the field.
5. **(Optional, advanced) AI synthesis** ("what does the book say?") — needs an on-device model for true offline use. Deferred.

## Key principles
- **Offline-first.**
- **Zero hallucination** — show real source text, not generated summaries (until/unless a later synthesis layer is added carefully).
- **Reference, not advice.**
- Build **desktop → web → phone**; nothing wasted between stages.
- **High-stakes use** (real emergencies) means reliability comes before features. The boring, solid search core must be excellent before anything fancy.

## Environment / setup
- Windows PC. Python 3.14.6, VS Code, `anthropic` library installed.
- Building via **Claude Code** on the Claude Pro plan (no separate API key needed for Claude Code to build/run).
- Project folder: `D:\Projects\erg-tool`.
- Remote Control (`/rc`) available to send tasks from phone while PC is awake.

## Current status
Extraction confirmed working (392 pages, clean text, from a manually-placed local PDF). **Next: build offline search (step 2)** — material-name and ID-number lookup that returns the correct guide with its source reference.
