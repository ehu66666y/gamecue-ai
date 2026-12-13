"""Small native-client example. Pass only cues already validated during authoring."""
import argparse
import asyncio
import http.client
import json
import os
from pathlib import Path


def _request(cue, port, token, timeout):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        conn.request("POST", "/v1/run", json.dumps(cue).encode("utf-8"), headers)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("Bridge returned an error.")
        body = response.read(8193)
        if len(body) > 8192:
            raise ValueError("Response too large.")
        return json.loads(body)
    finally:
        conn.close()


async def run_cue(cue, port=19771, token=None, timeout=3.0):
    choice = cue["kind"] in ("choice", "intent")
    fallback = dict(id=cue["id"], text=None if choice else cue["fallback"],
                    choiceId=cue["fallback"] if choice else None,
                    source="fallback", reason="unavailable", tier="offline", elapsedMs=0)
    try:
        reply = await asyncio.wait_for(
            asyncio.to_thread(_request, cue, port, token, timeout), timeout
        )
    except (OSError, ValueError, http.client.HTTPException, asyncio.TimeoutError):
        return fallback
    if isinstance(reply, dict) and reply.get("id") == cue["id"]:
        if choice and any(o["id"] == reply.get("choiceId") for o in cue["options"]):
            return reply
        if not choice and isinstance(reply.get("text"), str) and 0 < len(reply["text"]) <= 384:
            return reply
    return {**fallback, "reason": "invalidOutput"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=19771)
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[2] / "packages/com.lsm.gameai/Samples~/Harbor/harbor.json"
    first = json.loads(path.read_text(encoding="utf-8"))["cues"][0]
    result = asyncio.run(run_cue(first, args.port, os.getenv("GAMEAI_TOKEN")))
    print(json.dumps(result, ensure_ascii=False))
