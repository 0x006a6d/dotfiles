#!/usr/bin/env python3
"""agy の settings.json に、ステータス行を statusline.py で出す statusLine を無ければ足す。

settings.json は trustedWorkspaces など端末ごとの内容を含むのでファイルごとは管理しない。
statusLine が既にあれば書き換えない。
"""
import json
import os
import sys

path = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.gemini/antigravity-cli/settings.json")

conf = {}
if os.path.exists(path):
    with open(path, encoding="utf-8") as f:
        conf = json.load(f)

if "statusLine" in conf:
    print(f"skip:   {path} は statusLine 設定済み")
    sys.exit(0)

conf["statusLine"] = {"type": "command", "command": "python3 ~/.gemini/antigravity-cli/statusline.py"}
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    json.dump(conf, f, ensure_ascii=False, indent=2)
    f.write("\n")
print(f"add:    {path} に statusLine")
