from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import now_iso, run_model_tool_loop, safe_slug, trim_history, write_transcript
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version


ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
RUNS_DIR = ROOT / "runs"
TRANSCRIPTS_DIR = ROOT / "transcripts"

st.set_page_config(page_title="Personal Research Agent", page_icon="🔎", layout="wide")


def load_runs() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(RUNS_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        summary = payload.get("summary", {})
        rows.append({
            "version": payload.get("version"),
            "suite": payload.get("suite"),
            "accuracy": summary.get("case_accuracy"),
            "passed": f"{summary.get('passed_cases')}/{summary.get('total_cases')}",
            "provider_errors": summary.get("provider_error_cases"),
            "file": path.name,
        })
    return rows


with st.sidebar:
    st.header("Cấu hình agent")
    provider_name = st.selectbox("LLM provider", ["openrouter", "openai", "anthropic", "gemini"])
    version = st.text_input("Artifact version", "v3")
    history_window = st.slider("History window", 0, 10, 5)
    max_tool_rounds = st.slider("Max tool rounds", 1, 8, 4)
    prompt_path = ARTIFACTS_DIR / "system_prompt.md"
    tools_path = ARTIFACTS_DIR / "tools.yaml"
    artifact = build_artifact_version(version, prompt_path, tools_path)
    st.caption("Artifact hash")
    st.code(artifact.artifact_version)

st.title("🔎 Personal Research Agent")
st.caption("Agent nghiên cứu có tool-calling, trace thực thi và evidence log.")

tab_chat, tab_evidence, tab_tools = st.tabs(["💬 Chat", "📊 Evidence", "🧰 Tools"])

if "history" not in st.session_state:
    st.session_state.history = []
if "turns" not in st.session_state:
    st.session_state.turns = []
if "transcript_id" not in st.session_state:
    st.session_state.transcript_id = "_".join([
        safe_slug(version),
        safe_slug(provider_name),
        datetime.now().strftime("%Y%m%dT%H%M%S%f"),
    ])


def render_trace(turn: dict[str, Any]) -> None:
    for round_record in turn.get("rounds", []):
        for event in round_record.get("tool_results", []):
            result = event.get("result", {})
            label = f"round {round_record.get('round')} — {event.get('tool')}"
            with st.expander(f"🔧 {label}"):
                st.json({"args": event.get("args", {}), "result": result}, expanded=False)


with tab_chat:
    for turn in st.session_state.turns:
        with st.chat_message("user"):
            st.write(turn.get("user", ""))
        with st.chat_message("assistant"):
            if turn.get("status") == "provider_error":
                st.error(turn.get("error", "Provider error"))
            else:
                st.write(turn.get("assistant_text", ""))
                render_trace(turn)

    user_text = st.chat_input("Nhập yêu cầu research...")
    if user_text:
        system_prompt = prompt_path.read_text(encoding="utf-8")
        declarations = load_tool_declarations(tools_path)
        provider = make_provider(provider_name)
        messages = [
            {"role": "system", "content": system_prompt},
            *trim_history(st.session_state.history, history_window),
            {"role": "user", "content": user_text},
        ]
        turn: dict[str, Any] = {
            "turn_index": len(st.session_state.turns) + 1,
            "started_at": now_iso(),
            "user": user_text,
        }
        try:
            result = run_model_tool_loop(
                provider=provider,
                messages=messages,
                tools=to_openai_tools(declarations),
                model=None,
                max_tool_rounds=max_tool_rounds,
            )
            turn.update(result)
            st.session_state.history.extend([
                {"role": "user", "content": user_text},
                {"role": "assistant", "content": result.get("assistant_text", "")},
            ])
        except Exception as exc:
            turn.update({
                "status": "provider_error",
                "error": f"{type(exc).__name__}: {exc}",
                "assistant_text": "",
            })
        turn["ended_at"] = now_iso()
        st.session_state.turns.append(turn)
        transcript = {
            "transcript_id": st.session_state.transcript_id,
            **artifact_version_dict(artifact),
            "provider": provider_name,
            "system_prompt": str(prompt_path),
            "tools": str(tools_path),
            "turns": st.session_state.turns,
            "ui": "streamlit",
        }
        write_transcript(TRANSCRIPTS_DIR / f"{st.session_state.transcript_id}.transcript.json", transcript)
        st.rerun()

with tab_evidence:
    rows = load_runs()
    if not rows:
        st.info("Chưa có run JSON trong runs/.")
    else:
        st.dataframe(rows, use_container_width=True)
        latest: dict[str, dict[str, Any]] = {}
        for row in rows:
            if row["suite"] == "base":
                latest[row["version"]] = row
        if latest:
            st.bar_chart({version_name: row["accuracy"] for version_name, row in sorted(latest.items())})

with tab_tools:
    declarations = load_tool_declarations(tools_path)
    st.write(f"Đang khai báo {len(declarations)} tool trong `{tools_path.name}`.")
    for declaration in declarations:
        with st.expander(f"`{declaration['name']}`"):
            st.write(declaration.get("description", ""))
            st.json(declaration.get("parameters", {}), expanded=False)
