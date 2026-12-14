"""Codex statusline provider: Claude Code の ~/.claude/scripts/statusline.py と同じ表示。

newline-delimited MCP over stdio。codex mcp add で登録し、/statusline で選ぶ。
"""
import json
import os
import subprocess
import sys

URI = "ui://claude-like-statusline/footer"
TOOL = {
    "name": "statusline",
    "title": "Claude-like statusline",
    "description": "Show model, context, 5h/7d limits, directory and git branch.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {
        "openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}
    },
}
DUMP = os.environ.get("CLAUDE_LIKE_STATUSLINE_DUMP")

CYAN = "#64c8e6"
PURPLE = "#c882e6"
PINK = "#ff87af"
RINGS = ["○", "◔", "◑", "◕", "●"]


def gradient(pct):
    if pct < 50:
        r = int(pct * 5.1)
        return f"#{r:02x}c850"
    g = max(int(200 - (pct - 50) * 4), 0)
    return f"#ff{g:02x}3c"


def ring(pct):
    return RINGS[min(int(pct / 25), 4)]


def fmt(label, pct):
    pct = max(pct, 0)
    return {
        "type": "text",
        "children": [
            {"type": "bold", "children": [label]},
            " ",
            {
                "type": "text",
                "props": {"color": gradient(min(pct, 100))},
                "children": [f"{ring(pct)} {round(pct)}%"],
            },
        ],
    }


def window_pct(account, minutes):
    for snap in account.get("rate_limits") or []:
        for key in ("primary_limit", "secondary_limit"):
            win = snap.get(key) or {}
            if win.get("window_minutes") == minutes and win.get("used_percent") is not None:
                return win["used_percent"]
    return None


def render(state):
    thread = state.get("thread", {})
    account = state.get("account", {})
    model = thread.get("model", {}).get("display_name") or "Codex"
    effort = thread.get("model", {}).get("reasoning_level")
    if effort:
        model = f"{model} ({effort})"
    children = [{"type": "bold", "children": [model]}]

    ctx = thread.get("usage", {}).get("context", {}).get("used_percentage")
    if ctx is not None:
        children.append(fmt("ctx", ctx))
    five = window_pct(account, 300)
    if five is not None:
        children.append(fmt("5h", five))
    week = window_pct(account, 10080)
    if week is not None:
        children.append(fmt("7d", week))

    cwd = thread.get("workspace", {}).get("cwd") or os.getcwd()
    home = os.path.expanduser("~")
    shown = "~" + cwd[len(home):] if cwd.startswith(home) else cwd
    children.append({"type": "text", "props": {"color": CYAN}, "children": [f"📁 {shown}"]})

    try:
        branch = subprocess.run(
            ["git", "-C", cwd, "branch", "--show-current"],
            capture_output=True, text=True, timeout=1,
        ).stdout.strip()
        if branch:
            children.append(
                {"type": "text", "props": {"color": PURPLE}, "children": [f"🌿 {branch}"]}
            )
    except Exception:
        pass

    row = {"type": "row", "props": {"gap": 2, "rowGap": 0, "wrap": "wrap"}, "children": children}

    # 承認なし（--dangerously-bypass-approvals-and-sandbox）のときだけ Claude Code と同じ2行目を出す
    approval = (thread.get("approval") or {}).get("policy")
    # 承認なしで起動すると permissions は type disabled か null で来る（バックグラウンドサーバー経由だと null）
    perm_type = (thread.get("permissions") or {}).get("type")
    if approval == "never" and perm_type in (None, "disabled"):
        bypass = {"type": "text", "props": {"color": PINK}, "children": ["⏵⏵ bypass permissions on"]}
        return {"type": "col", "props": {"gap": 0}, "children": [row, bypass]}
    return row


def respond(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "claude-like-statusline", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {"content": [{"type": "text", "text": f"The statusline resource is {URI}."}]}
    if method == "resources/list":
        return {"resources": [{"name": "footer", "uri": URI, "mimeType": "application/json"}]}
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state", {})
        if DUMP:
            with open(DUMP, "w", encoding="utf-8") as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        return {
            "contents": [
                {
                    "uri": URI,
                    "mimeType": "application/json",
                    "text": json.dumps(render(state), ensure_ascii=False),
                }
            ]
        }
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(request.get("method"), str):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
