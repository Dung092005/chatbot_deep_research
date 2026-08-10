# Research Agent Documentation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Integrate the Wikipedia research tool, restore parseable project files, and replace the root README with polished technical documentation suitable for a lecturer.

**Architecture:** Preserve the provider-neutral agent loop and tool registry. Document the interaction, orchestration, live/local tool, and evidence layers, while distinguishing the four required credentials from optional integrations.

**Tech Stack:** Python 3.10+, OpenRouter/OpenAI-compatible chat completions, Streamlit, PyYAML, Requests, Tavily, Firecrawl, RapidAPI Twitter API45, Wikipedia REST API, arXiv Atom API, pypdf.

## Global Constraints

- The four default required credentials are OpenRouter, Tavily, Firecrawl, and RapidAPI Twitter API45.
- Wikipedia must not require an API key.
- Tool declarations, registry names, prompt routing rules, and implementations must stay synchronized.
- Do not include `.env`, API keys, or secrets in the repository.
- Historical JSON run evidence should remain unchanged.
- Use `apply_patch` for file edits and verify before claiming completion.

### Task 1: Resolve committed merge-conflict artifacts

**Files:**
- Modify: `starter_v0/app.py`
- Modify: `starter_v0/artifacts/system_prompt.md`
- Modify: `starter_v0/artifacts/tools.yaml`
- Modify: `starter_v0/artifacts/version_log.csv`
- Modify: `starter_v0/data/eval_group.json`
- Modify: `starter_v0/requirements.txt`
- Modify: `starter_v0/tools/__init__.py`
- Modify: `starter_v0/artifacts/REPORT.md`

- [ ] Remove conflict markers and retain a coherent merged version.
- [ ] Keep both `wiki` and `crypto_price` registered/declarable where their implementations exist.
- [ ] Keep the requirements and report internally consistent.
- [ ] Validate Python, JSON, and YAML parsing.

### Task 2: Verify the Wikipedia tool contract

**Files:**
- Inspect: `starter_v0/tools/wiki/tool.py`
- Inspect: `starter_v0/tools/wiki/TOOL.md`
- Modify if needed: `starter_v0/tools/wiki/tool.py`, `starter_v0/tools/wiki/TOOL.md`, `starter_v0/artifacts/system_prompt.md`, `starter_v0/artifacts/tools.yaml`

- [ ] Confirm `wiki(topic, lang)` is callable from `TOOL_FUNCTIONS`.
- [ ] Confirm language fallback and empty-topic/error behavior are documented.
- [ ] Confirm prompt routing distinguishes background definitions from current news and social posts.
- [ ] Run a no-key smoke test with a real public endpoint if network access permits.

### Task 3: Write the academic README

**Files:**
- Modify: `README.md`

- [ ] Explain project purpose and research/evaluation methodology.
- [ ] Explain the four required APIs and optional integrations.
- [ ] Describe all tools with inputs, outputs, provider, side effects, and routing boundaries.
- [ ] Describe end-to-end request flow, data collection, normalization, error handling, safety, and evidence logging.
- [ ] Include architecture diagram, setup, commands, examples, limitations, and security notes.
- [ ] Clearly state that Wikipedia uses a public REST API and does not scrape arbitrary pages or require a key.

### Task 4: Verify and publish

**Files:**
- Inspect: all modified files

- [ ] Parse every Python, JSON, and YAML file.
- [ ] Run focused Wikipedia/registry smoke checks and existing tests if available.
- [ ] Review `git diff --check` and inspect the final diff.
- [ ] Commit with a descriptive message.
- [ ] Push the commit to `origin/main`.
