local wezterm = require("wezterm")
local act = wezterm.action

local triple = wezterm.target_triple
local is_windows = triple:find("windows") ~= nil

-- Show which key table is active in the status area
wezterm.on("update-right-status", function(window, pane)
  local name = window:active_key_table()
  -- Ctrl+数字 の2桁目待ちは一瞬で終わるので表示しない
  if name and name:find("^tab_second_digit_") then
    name = nil
  end
  if name then
    name = "TABLE: " .. name
  end
  window:set_right_status(name or "")
end)

-- タブ名の先頭の番号を返す（"2:bash" なら "2"）。tmux が先頭に付ける状態の目印は外す。
-- tmux の main セッションのタブ（"main:bash" など）は "main"、それ以外の番号で始まらないタブは nil
local function tab_number(tab)
  local title = tab:active_pane():get_title()
  local rest = title:match("^%[%a+%] (.*)$")
  if rest then
    title = rest
  end
  if title:match("^main:") then
    return "main"
  end
  return title:match("^(%d+):")
end

-- タブ名の先頭の番号が number のタブへ移動する。無ければ何もせず false を返す
local function activate_tab_number(window, number)
  for _, tab in ipairs(window:mux_window():tabs()) do
    if tab_number(tab) == number then
      tab:activate()
      return true
    end
  end
  return false
end

-- Ctrl+数字 を押したあと、続けて Ctrl+数字 を押すと2桁の番号になる。その待ち時間
local TAB_SECOND_DIGIT_MS = 500

local M = {
  keys = {
    {
      -- workspaceの切り替え
      key = "w",
      mods = "LEADER",
      action = act.ShowLauncherArgs({ flags = "WORKSPACES", title = "Select workspace" }),
    },
    {
      --workspaceの名前変更
      key = "$",
      mods = "LEADER",
      action = act.PromptInputLine({
        description = "(wezterm) Set workspace title:",
        action = wezterm.action_callback(function(win, pane, line)
          if line then
            wezterm.mux.rename_workspace(wezterm.mux.get_active_workspace(), line)
          end
        end),
      }),
    },
    {
      key = "W",
      mods = "LEADER|SHIFT",
      action = act.PromptInputLine({
        description = "(wezterm) Create new workspace:",
        action = wezterm.action_callback(function(window, pane, line)
          if line then
            window:perform_action(
              act.SwitchToWorkspace({
                name = line,
              }),
              pane
            )
          end
        end),
      }),
    },
    -- コマンドパレット表示 (元: Cmd+P)
    { key = "p", mods = "CTRL", action = act.ActivateCommandPalette },
    -- Tab移動
    { key = "Tab", mods = "CTRL", action = act.ActivateTabRelative(1) },
    { key = "Tab", mods = "SHIFT|CTRL", action = act.ActivateTabRelative(-1) },
    -- Tab入れ替え
    { key = "{", mods = "LEADER", action = act({ MoveTabRelative = -1 }) },
    -- Tab新規作成 (元: Cmd+T)
    { key = "t", mods = "CTRL", action = act({ SpawnTab = "CurrentPaneDomain" }) },
    -- Tabを閉じる (元: Cmd+W)
    { key = "w", mods = "CTRL", action = act({ CloseCurrentTab = { confirm = true } }) },
    { key = "}", mods = "LEADER", action = act({ MoveTabRelative = 1 }) },

    -- claude を起動 leader + g（Windowsは WSL 経由、それ以外はネイティブ bash）
    -- 起動時にセッション選択メニューを出す（既存にattach or 新規作成）
    {
      key = "g",
      mods = "LEADER",
      action = is_windows
        and act.SpawnCommandInNewTab({
          args = { "wsl.exe", "~", "--", "bash", "-lc", "~/.local/bin/claude-pick" },
        })
        or act.SpawnCommandInNewTab({
          args = { "bash", "-lc", "~/.local/bin/claude-pick" },
        }),
    },

    -- 画面フルスクリーン切り替え
    { key = "Enter", mods = "ALT", action = act.ToggleFullScreen },
    -- Ctrl+Enter で改行 (ESC+CR を送る。Claude Code等がAlt+Enter相当の改行として解釈)
    { key = "Enter", mods = "CTRL", action = act.SendString("\x1b\r") },

    -- コピーモード
    { key = "[", mods = "LEADER", action = act.ActivateCopyMode },
    -- コピー (元: Cmd+C) / 選択がなければ Ctrl+C(SIGINT) を送る
    {
      key = "c",
      mods = "CTRL",
      action = wezterm.action_callback(function(window, pane)
        local sel = window:get_selection_text_for_pane(pane)
        if sel and sel ~= "" then
          window:perform_action(act.CopyTo("Clipboard"), pane)
          window:perform_action(act.ClearSelection, pane)
        else
          window:perform_action(act.SendKey({ key = "c", mods = "CTRL" }), pane)
        end
      end),
    },
    -- 貼り付け (元: Cmd+V) / Windows向けに複数キーで対応
    { key = "v", mods = "CTRL", action = act.PasteFrom("Clipboard") },
    { key = "v", mods = "CTRL|SHIFT", action = act.PasteFrom("Clipboard") },
    { key = "Insert", mods = "SHIFT", action = act.PasteFrom("Clipboard") },

    -- Pane作成（JIS配列では記号キーがズレるので英字キーを使う）
    -- leader + r : 左右に分割（縦線で割る ＝ いわゆる縦分割）
    { key = "r", mods = "LEADER", action = act.SplitHorizontal({ domain = "CurrentPaneDomain" }) },
    -- leader + d : 上下に分割（横線で割る ＝ いわゆる横分割）
    { key = "d", mods = "LEADER", action = act.SplitVertical({ domain = "CurrentPaneDomain" }) },
    -- Paneを閉じる leader + x
    { key = "x", mods = "LEADER", action = act({ CloseCurrentPane = { confirm = true } }) },
    -- Pane移動 leader + hlkj
    { key = "h", mods = "LEADER", action = act.ActivatePaneDirection("Left") },
    { key = "l", mods = "LEADER", action = act.ActivatePaneDirection("Right") },
    { key = "k", mods = "LEADER", action = act.ActivatePaneDirection("Up") },
    { key = "j", mods = "LEADER", action = act.ActivatePaneDirection("Down") },
    -- Pane選択
    { key = "[", mods = "CTRL|SHIFT", action = act.PaneSelect },
    -- 選択中のPaneのみ表示
    { key = "z", mods = "LEADER", action = act.TogglePaneZoomState },

    -- フォントサイズ切替
    { key = "+", mods = "CTRL", action = act.IncreaseFontSize },
    { key = "-", mods = "CTRL", action = act.DecreaseFontSize },

    -- タブ切替 Ctrl + 数字 は、ファイルの末尾でまとめて足す（タブ名の先頭の番号で移動。0 は main）

    -- 設定再読み込み
    { key = "r", mods = "SHIFT|CTRL", action = act.ReloadConfiguration },
    -- Ctrl+A を2回押すと本来の Ctrl+A(行頭移動) を送る
    { key = "a", mods = "LEADER|CTRL", action = act.SendKey({ key = "a", mods = "CTRL" }) },
    -- キーテーブル用
    { key = "s", mods = "LEADER", action = act.ActivateKeyTable({ name = "resize_pane", one_shot = false }) },
    {
      key = "a",
      mods = "LEADER",
      action = act.ActivateKeyTable({ name = "activate_pane", timeout_milliseconds = 1000 }),
    },
  },
  -- キーテーブル
  key_tables = {
    -- Paneサイズ調整 leader + s
    resize_pane = {
      { key = "h", action = act.AdjustPaneSize({ "Left", 1 }) },
      { key = "l", action = act.AdjustPaneSize({ "Right", 1 }) },
      { key = "k", action = act.AdjustPaneSize({ "Up", 1 }) },
      { key = "j", action = act.AdjustPaneSize({ "Down", 1 }) },

      -- Cancel the mode by pressing escape
      { key = "Enter", action = "PopKeyTable" },
    },
    activate_pane = {
      { key = "h", action = act.ActivatePaneDirection("Left") },
      { key = "l", action = act.ActivatePaneDirection("Right") },
      { key = "k", action = act.ActivatePaneDirection("Up") },
      { key = "j", action = act.ActivatePaneDirection("Down") },
    },
    -- copyモード leader + [
    copy_mode = {
      -- 移動
      { key = "h", mods = "NONE", action = act.CopyMode("MoveLeft") },
      { key = "j", mods = "NONE", action = act.CopyMode("MoveDown") },
      { key = "k", mods = "NONE", action = act.CopyMode("MoveUp") },
      { key = "l", mods = "NONE", action = act.CopyMode("MoveRight") },
      -- 最初と最後に移動
      { key = "^", mods = "NONE", action = act.CopyMode("MoveToStartOfLineContent") },
      { key = "$", mods = "NONE", action = act.CopyMode("MoveToEndOfLineContent") },
      -- 左端に移動
      { key = "0", mods = "NONE", action = act.CopyMode("MoveToStartOfLine") },
      { key = "o", mods = "NONE", action = act.CopyMode("MoveToSelectionOtherEnd") },
      { key = "O", mods = "NONE", action = act.CopyMode("MoveToSelectionOtherEndHoriz") },
      --
      { key = ";", mods = "NONE", action = act.CopyMode("JumpAgain") },
      -- 単語ごと移動
      { key = "w", mods = "NONE", action = act.CopyMode("MoveForwardWord") },
      { key = "b", mods = "NONE", action = act.CopyMode("MoveBackwardWord") },
      { key = "e", mods = "NONE", action = act.CopyMode("MoveForwardWordEnd") },
      -- ジャンプ機能 t f
      { key = "t", mods = "NONE", action = act.CopyMode({ JumpForward = { prev_char = true } }) },
      { key = "f", mods = "NONE", action = act.CopyMode({ JumpForward = { prev_char = false } }) },
      { key = "T", mods = "NONE", action = act.CopyMode({ JumpBackward = { prev_char = true } }) },
      { key = "F", mods = "NONE", action = act.CopyMode({ JumpBackward = { prev_char = false } }) },
      -- 一番下へ
      { key = "G", mods = "NONE", action = act.CopyMode("MoveToScrollbackBottom") },
      -- 一番上へ
      { key = "g", mods = "NONE", action = act.CopyMode("MoveToScrollbackTop") },
      -- viweport
      { key = "H", mods = "NONE", action = act.CopyMode("MoveToViewportTop") },
      { key = "L", mods = "NONE", action = act.CopyMode("MoveToViewportBottom") },
      { key = "M", mods = "NONE", action = act.CopyMode("MoveToViewportMiddle") },
      -- スクロール
      { key = "b", mods = "CTRL", action = act.CopyMode("PageUp") },
      { key = "f", mods = "CTRL", action = act.CopyMode("PageDown") },
      { key = "d", mods = "CTRL", action = act.CopyMode({ MoveByPage = 0.5 }) },
      { key = "u", mods = "CTRL", action = act.CopyMode({ MoveByPage = -0.5 }) },
      -- 範囲選択モード
      { key = "v", mods = "NONE", action = act.CopyMode({ SetSelectionMode = "Cell" }) },
      { key = "v", mods = "CTRL", action = act.CopyMode({ SetSelectionMode = "Block" }) },
      { key = "V", mods = "NONE", action = act.CopyMode({ SetSelectionMode = "Line" }) },
      -- コピー
      { key = "y", mods = "NONE", action = act.CopyTo("Clipboard") },

      -- コピーモードを終了
      {
        key = "Enter",
        mods = "NONE",
        action = act.Multiple({ { CopyTo = "ClipboardAndPrimarySelection" }, { CopyMode = "Close" } }),
      },
      { key = "Escape", mods = "NONE", action = act.CopyMode("Close") },
      { key = "c", mods = "CTRL", action = act.CopyMode("Close") },
      { key = "q", mods = "NONE", action = act.CopyMode("Close") },
    },
  },
}

-- タブ切替 Ctrl + 数字: タブに書いてある番号（タブ名の先頭）のタブへ移動する。
-- 左から数えた順番ではない。2桁の番号は、Ctrl+数字 を押してから TAB_SECOND_DIGIT_MS の間に
-- 続けて Ctrl+数字 を押す（Ctrl+1 → Ctrl+0 で 10）。1桁目を押した時点でその番号のタブへ移動し、
-- 2桁の番号のタブが無ければ、2回目に押した数字のタブへ移動する。Ctrl+0 は main のタブへ移動する
local function wait_second_digit(window, pane, first)
  window:perform_action(
    act.ActivateKeyTable({
      name = "tab_second_digit_" .. first,
      one_shot = true,
      timeout_milliseconds = TAB_SECOND_DIGIT_MS,
    }),
    pane
  )
end

table.insert(M.keys, {
  key = "0",
  mods = "CTRL",
  action = wezterm.action_callback(function(window, _)
    activate_tab_number(window, "main")
  end),
})

for first = 1, 9 do
  local first_str = tostring(first)
  table.insert(M.keys, {
    key = first_str,
    mods = "CTRL",
    action = wezterm.action_callback(function(window, pane)
      activate_tab_number(window, first_str)
      wait_second_digit(window, pane, first_str)
    end),
  })

  local second_keys = {}
  for second = 0, 9 do
    local second_str = tostring(second)
    table.insert(second_keys, {
      key = second_str,
      mods = "CTRL",
      action = wezterm.action_callback(function(window, pane)
        if activate_tab_number(window, first_str .. second_str) then
          return
        end
        if second == 0 then
          activate_tab_number(window, "main")
          return
        end
        activate_tab_number(window, second_str)
        wait_second_digit(window, pane, second_str)
      end),
    })
  end
  M.key_tables["tab_second_digit_" .. first_str] = second_keys
end

return M
