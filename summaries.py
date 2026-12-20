"""Optional local generation from the fixed synthetic message only."""
import json
import re
from http.client import HTTPException
from urllib.request import Request, urlopen


def draft_summary(model, facts):
    instructions = ("Copy the Route and Review fields into a single sentence. "
                    "Example input: Route: demo_routine. Review: simulation_only. "
                    "Example output: The route is demo_routine and the status is simulation_only. "
                    "Use the next input instead. No advice. Input:")
    if model.startswith("llama:"):
        endpoint = "http://127.0.0.1:18089/v1/chat/completions"
        payload = {
            "model": model.removeprefix("llama:"),
            "messages": [{"role": "user", "content": instructions + " " + facts}],
            "temperature": 0, "max_tokens": 80, "stream": False,
        }
    else:
        endpoint = "http://127.0.0.1:11434/api/generate"
        payload = {"model": model, "prompt": instructions + " " + facts, "stream": False,
                   "options": {"temperature": 0, "num_predict": 80}}
    request = Request(endpoint, data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if model.startswith("llama:"):
        try:
            choice = result["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError("Incomplete local model response")
            text = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ValueError("Malformed local model response") from error
    else:
        if not isinstance(result, dict) or result.get("done") is not True:
            raise ValueError("Incomplete model response")
        text = result.get("response")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty model response")
    return text.strip()


def attach_summary(assessment, model, route, review):
    """Add a separate draft without changing the deterministic facts."""
    assessment["summary_status"] = "disabled"
    if not model:
        return
    assessment["model"] = model
    try:
        draft = draft_summary(model, assessment["message"])
        assessment["unreviewed_draft"] = draft
        words = set(re.findall(r"\w+", draft))
        assessment["labels_present"] = {route, review}.issubset(words)
        assessment["summary_status"] = "generated"
    except (OSError, ValueError, HTTPException):
        assessment["summary_status"] = "unavailable"
