#!/usr/bin/env python3
"""Codex の config.toml に、ステータス行を statusline_provider.py で出すための設定を無ければ足す。

config.toml は信頼済みフォルダ一覧など端末ごとの内容を含み、Codex 自身も書き換えるので
ファイルごとは管理しない。足すのは次の4つだけで、既にある値は書き換えない。
  [mcp_servers.claude-like-statusline]   provider を動かす MCP サーバー
  [tui] status_line                       provider が動かないときの組み込み表示
  [tui] status_line_provider              provider の指定
  [features] tui_extensions_statusline    provider を使うための実験機能
"""
import os
import sys
import tomllib

path = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.codex/config.toml")
provider = os.path.expanduser("~/.codex/statusline_provider.py")

text = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
conf = tomllib.loads(text)
lines = text.splitlines()
added = []


def set_key(table, key, value):
    """table に key が無ければ足す。table の見出しが無ければ末尾に見出しごと足す。"""
    global lines
    if key in conf.get(table, {}):
        return
    header = f"[{table}]"
    entry = f"{key} = {value}"
    if header in (l.strip() for l in lines):
        i = next(n for n, l in enumerate(lines) if l.strip() == header)
        lines.insert(i + 1, entry)
    else:
        if lines and lines[-1].strip():
            lines.append("")
        lines += [header, entry]
    added.append(f"{table}.{key}")


set_key("tui", "status_line",
        '["model", "context-used", "five-hour-limit", "weekly-limit", "current-dir", "git-branch"]')
set_key("tui", "status_line_provider", '{ server = "claude-like-statusline", tool = "statusline" }')
set_key("features", "tui_extensions_statusline", "true")
if "claude-like-statusline" not in conf.get("mcp_servers", {}):
    if lines and lines[-1].strip():
        lines.append("")
    lines += ["[mcp_servers.claude-like-statusline]",
              'command = "python3"',
              f'args = ["-u", "{provider}"]']
    added.append("mcp_servers.claude-like-statusline")

if not added:
    print(f"skip:   {path} は statusline の設定済み")
    sys.exit(0)

new = "\n".join(lines) + "\n"
tomllib.loads(new)  # 壊れた toml は書かない
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    f.write(new)
print(f"add:    {path} に {', '.join(added)}")
