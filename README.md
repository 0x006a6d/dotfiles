# dotfiles

WSL / macOS / 素のLinux に対応した個人用 dotfiles。

## 構成

```
~/dotfiles/
├── install.sh          # OS判定して配置を自動化（mac/wsl/linux）
├── .gitignore
├── tmux/
│   └── .tmux.conf
├── gnome/
│   └── win-like.sh     # GNOME のキーバインドを Windows 風に揃える（linux のみ）
├── starship/
│   └── starship.toml   # プロンプト設定（starship 本体は install.sh が導入）
└── wezterm/
    ├── wezterm.lua     # target_triple でOSごとに分岐
    └── keybinds.lua
```

## セットアップ

```bash
git clone <this-repo> ~/dotfiles
cd ~/dotfiles
./install.sh
```

## 配置方法（環境ごと）

| 対象 | mac / linux | WSL |
|------|-------------|-----|
| tmux | symlink | symlink |
| starship | symlink (`~/.config/starship.toml`) | symlink |
| claude | symlink (`~/.claude/settings.json`, `scripts/`, `keybindings.json`) | symlink |
| wezterm | symlink (`~/.config/wezterm/`) | **コピー** (`/mnt/c/Users/<user>/.config/wezterm/`) |
| gnome | linux のみ `gsettings` を直接書き換え | 対象外 |
| HackGen | `~/.local/share/fonts` / mac は `~/Library/Fonts` | **Windows側** + レジストリ登録 |

- **tmux** はsymlinkなので、`~/dotfiles/` の中を編集すれば即反映。
- **WSLのwezterm** はWindowsアプリでWSLのsymlinkを辿れないため `install.sh` でコピー配置。
  リポジトリ側 (`wezterm/wezterm.lua`) を編集 → `./install.sh` を再実行してWindowsへ反映。
  `automatically_reload_config = true` なので反映自体は自動。
- 既存ファイルは install 実行時に `*.bak` へ退避するので安全。

## gnome/win-like.sh（Windows 風キーバインド）

素の Linux + GNOME で、mac 側の `karabiner/karabiner.json` と同じ操作感にする。
`install.sh` が `OS=linux` のときだけ実行する（WSL は Windows 側が本体なので対象外）。

Linux は修飾キーの物理配置が元から Windows と同じ（Ctrl が左下、Alt+F4 で終了、
Home/End が行頭行末）なので、karabiner の Command↔Control 入替や Home/End 補正に
相当する処理は要らない。keyd/xremap のような再マップ層は使わず `gsettings` だけで足りる。

karabiner のルールとの対応:

| karabiner (mac) | GNOME での扱い |
|---|---|
| Swap Command ↔ Control | 不要（Ctrl が既に Windows 位置） |
| Cmd+Tab でアプリ切替 | Alt+Tab を `switch-windows` に移し、ウィンドウ単位で巡回させる |
| Cmd+` で IME 切替 | `switch-input-source` を Alt+` に |
| Alt+F4 で終了 | GNOME 既定のまま |
| Win+L でロック | GNOME 既定のまま |
| Win+E で Finder | `media-keys home` を Super+E に |
| Win 単独で Raycast | `overlay-key` が Super_L → Activities |
| Win+Shift+S で範囲SS | `show-screenshot-ui` に Super+Shift+S を追加 |
| Home/End, Ctrl+Home/End | 不要（Linux ネイティブで同挙動） |
| Win+矢印 スナップ | tiling-assistant 拡張が既定で割当済み |
| F5 リロード | 不要（ブラウザネイティブ） |

karabiner に無いが Windows にある分として、Win+Tab（タスクビュー）と Win+D
（デスクトップ表示）も足している。Windows には「アプリ単位の切替」自体が無いので
`switch-applications` は空にして Super+Tab をタスクビューへ渡す。

冪等なので何度実行してもよい。変更した値は `set:`、既に一致していれば `ok:` を出す。

## bin/bwsx（Bitwarden Secrets Manager）

API キー類を `.env` や `~/.zshenv` に常駐させず、必要なコマンドの実行時だけ環境変数として注入する。

```bash
bwsx run -- 'コマンド'   # マシンアカウントが読めるシークレットを注入して実行
bwsx project list        # 素の bws サブコマンドも通る
```

- 注入されたシークレットは子プロセスの環境変数になる。信頼できるコマンドにだけ渡す。シークレット名をそのまま変数名にしたくない場合は `bws run --uuids-as-keynames` で UUID 由来の名前にできる。
- `bws` 本体は同梱していない。<https://github.com/bitwarden/sdk-sm/releases> から各アーキテクチャ用を `~/.local/bin/bws` に置く。
- アクセストークンの置き場所は OS ごとに変わる。未登録なら `bwsx` が登録コマンドを表示する。

| 環境 | 保管先 | 登録方法 |
|------|--------|----------|
| mac | login keychain | `security add-generic-password -a "$USER" -s bws_token -U -w` |
| WSL | Windows 資格情報マネージャー (PasswordVault) | `bin/bws-store.ps1` を powershell.exe で実行 |
| linux | `~/.config/bws/token` (600) | ファイルに書く（平文なので端末の性質を見て判断） |

- トークンは端末ごとに別々に発行する。端末を手放したらその1本だけ revoke すればよい。
- 有効期限切れで `bwsx` が失敗したら、Web で再発行して同じ手順で上書きする。

## 依存ツール（install.sh が自動導入）

- **starship**: プロンプト。mac は brew、linux/WSL は公式インストーラで導入し、
  zsh は `~/.zshrc` に init を追記、bash は `bash/starship.sh` 経由で有効化。
- **git-delta**: git の差分ビューア。
- **HackGen Console NF**: starship / wezterm の設定がグリフ（  󰌾 など）を使うため必須。
  公式リリース（yuru7/HackGen）から版を固定して取得する。リポジトリには実体を置かない
  （OFL 1.1 なので同梱再配布もできるが、LICENSE 同梱の義務が生じるうえ 4本で 50MB を超えるため）。
  配置先は OS ごとに違い、WSL では WezTerm が Windows アプリなので Windows 側へ入れる。
  Windows はファイルを置くだけでは認識しないので `reg.exe` で
  `HKCU\Software\Microsoft\Windows NT\CurrentVersion\Fonts` にも登録する。
  linux は `fc-cache -f`、mac は追加処理なし。4本とも揃っていれば何もしない。

## 注意

- WSLでは `cmd.exe /c 'echo %USERNAME%'` でWindowsユーザー名を動的取得（ベタ書きしない）。

### Windows 版のステータス行

Windows 側の PowerShell でリポジトリのルートから次を実行する。Python 3.12 を使う。既存の同名スクリプトは上書きされる。

```powershell
New-Item -ItemType Directory -Force "$HOME/.claude/scripts", "$HOME/.gemini/antigravity-cli", "$HOME/.codex"
Copy-Item claude/scripts/statusline.py, claude/scripts/claude-display.py "$HOME/.claude/scripts/"
Copy-Item agy/statusline.py "$HOME/.gemini/antigravity-cli/"
Copy-Item codex/statusline_provider.py "$HOME/.codex/"
```

各設定ファイルの該当項目だけを編集する。既存のセクションにはキーを追記する。
Claude Code の `~/.claude/settings.json` では次の設定で Orca への通知も維持する。

```json
{"statusLine":{"type":"command","command":"python -X utf8 ~/.claude/scripts/claude-display.py"}}
```

agy の `~/.gemini/antigravity-cli/settings.json` では次を使う。

```json
{"statusLine":{"type":"command","command":"python -X utf8 ~/.gemini/antigravity-cli/statusline.py"}}
```

Codex の `~/.codex/config.toml` では次を使う。

```toml
[features]
tui_extensions_statusline = true

[tui]
status_line_provider = { server = "claude-like-statusline", tool = "statusline" }
status_line = ["model", "context-used", "five-hour-limit", "weekly-limit", "current-dir", "git-branch"]

[mcp_servers.claude-like-statusline]
command = "python"
args = ["-X", "utf8", "-u", "~/.codex/statusline_provider.py"]
```

設定例の `~/` は Windows のホームの絶対パスに置き換える。区切りにはスラッシュを使う。
空白を含むパスは JSON の command 内で二重引用符をエスケープして囲む。
