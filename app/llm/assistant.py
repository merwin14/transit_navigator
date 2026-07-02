"""Generative trip assistant: Llama 3 via Ollama with tool-calling.

Graceful degradation (offline objective): if Ollama is unreachable, fall back
to a deterministic parser that still answers trip queries via the same tools.
"""
import json, re, os
import httpx
from app.llm.tools import TOOLS, execute_tool

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "llama3.1")

SYSTEM = (
    "You are the Kochi Transit Navigator assistant. You help commuters plan "
    "bus, KSRTC, Kochi Metro and Water Metro journeys. Always use the tools "
    "to get real routes, fares and crowd levels. Answer concisely with "
    "step-by-step directions, fares in INR, and crowd levels."
)

def _ollama_chat(messages: list[dict]) -> dict | None:
    try:
        r = httpx.post(f"{OLLAMA_URL}/api/chat", timeout=60.0, json={
            "model": MODEL, "messages": messages, "tools": TOOLS, "stream": False,
        })
        r.raise_for_status()
        return r.json()["message"]
    except Exception:
        return None

def _fallback(query: str) -> str:
    m = (re.search(r"from\s+(.+?)\s+to\s+(.+?)\s*(?:\?|$)", query, re.I)
         or re.search(r"^(.+?)\s+to\s+(.+?)\s*(?:\?|$)", query, re.I))
    if m:
        result = execute_tool("plan_trip", {"origin": m.group(1).strip(),
                                            "destination": m.group(2).strip()})
        data = json.loads(result)
        if "error" in data or not data:
            return "Could not resolve those stops. Try e.g. 'Aluva to Fort Kochi'."
        lines = ["(offline mode — Ollama not reachable)"]
        for label, r in data.items():
            steps = " → ".join(f"{l['mode']}:{l['from_stop']}→{l['to_stop']}"
                               for l in r["legs"])
            lines.append(f"{label.title()}: {r['total_min']} min, "
                         f"₹{r['total_fare_inr']}, crowd {r['crowd']} | {steps}")
        return "\n".join(lines)
    return "Ask a trip question like 'How do I get from Aluva to Fort Kochi?'"

def chat(query: str, history: list[dict] | None = None) -> str:
    messages = [{"role": "system", "content": SYSTEM}]
    messages += history or []
    messages.append({"role": "user", "content": query})

    msg = _ollama_chat(messages)
    if msg is None:
        return _fallback(query)

    for _ in range(4):  # tool-call loop
        calls = msg.get("tool_calls") or []
        if not calls:
            return msg.get("content", "")
        messages.append(msg)
        for call in calls:
            fn = call["function"]
            args = fn.get("arguments") or {}
            if isinstance(args, str):
                args = json.loads(args)
            messages.append({"role": "tool",
                             "content": execute_tool(fn["name"], args)})
        msg = _ollama_chat(messages)
        if msg is None:
            return _fallback(query)
    return msg.get("content", "")
