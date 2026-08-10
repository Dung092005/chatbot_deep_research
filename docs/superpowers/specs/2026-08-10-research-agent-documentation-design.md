# Research Agent Documentation and Wikipedia Tool Design

## Goal

Make the repository understandable and runnable for an academic reviewer by documenting the complete research-agent architecture, its four required external API credentials, every available tool, the data-collection pipeline, and the Wikipedia capability; remove the committed merge-conflict artifacts that currently prevent parsing.

## Scope

- Keep the existing Python architecture and provider abstraction.
- Treat OpenRouter, Tavily, Firecrawl, and RapidAPI Twitter API45 as the four required credentials for the default setup.
- Keep Wikipedia as a no-key public REST API tool.
- Keep the optional arXiv, Telegram, policy, and crypto capabilities documented separately from the four required APIs.
- Make `tools/wiki/tool.py`, `tools/__init__.py`, `artifacts/tools.yaml`, and `artifacts/system_prompt.md` agree on the `wiki` tool.
- Rewrite the root README in polished Vietnamese for an academic email/hand-off.
- Resolve the committed conflict markers in source/config/evaluation/report files without changing historical run JSON evidence.

## Architecture

The system has four layers:

1. **Interaction layer**: Streamlit UI (`app.py`) and CLI chat (`chat.py`) receive the user request and display/log the response.
2. **Reasoning/orchestration layer**: the selected provider returns normalized text and tool calls; the agent registry dispatches only declared local tools.
3. **Tool layer**: live tools call Tavily, Firecrawl, RapidAPI, arXiv, Telegram, or Wikipedia; local tools format results or search the internal policy folder.
4. **Evidence layer**: `run_eval.py` records tool calls, arguments, tool results, artifact hashes, and metrics in JSON runs and transcripts.

Each tool has one responsibility, explicit inputs/outputs, a declared side-effect boundary, and an implementation in `tools/<name>/tool.py`. Wikipedia accepts a topic and language, requests the public summary endpoint, tries the requested language first, falls back to English on 404, and returns title/URL/source/summary metadata.

## Success criteria

- README explains setup, four required APIs, provider alternatives, tool routing, data collection, architecture, privacy/safety, limitations, and example flows.
- All Python files parse.
- JSON and YAML configuration files parse.
- `wiki` is registered, declared, routed by the system prompt, and smoke-testable without an API key.
- `app.py` can be imported/started after dependencies are installed.
- Changes are committed and pushed to the configured GitHub remote.
