# tmux 自動attach（Mac の zsh 用）: WezTerm で普通のタブを開いたら tmux に入る。
# 動きは bash/tmux-autoattach.sh と同じ（変えるときは両方直す）。
# - main が無ければ作る / main を誰かが見ていれば空き番号の新しいセッション / 見ていなければ main に戻る
# - WezTerm の対話シェルのみ。tmux の中・SSH・VS Code 等の埋め込み端末では何もしない
# - zsh -ic '...' のようにコマンドを渡された zsh（エージェント等が裏で動かすもの）と、
#   端末につながっていない zsh では何もしない
if [[ -o interactive && -t 0 && -t 1 ]] \
   && [[ -z "${ZSH_EXECUTION_STRING:-}" && -z "${TMUX:-}" && -z "${SSH_CONNECTION:-}" ]] \
   && [[ "${TERM_PROGRAM:-}" == "WezTerm" ]] \
   && command -v tmux >/dev/null 2>&1; then
  () {
    if ! tmux has-session -t "=main" 2>/dev/null; then
      tmux new -s main
    elif [[ -n "$(tmux list-clients -t "=main" 2>/dev/null)" ]]; then
      local n=1
      while tmux has-session -t "=$n" 2>/dev/null; do (( n++ )); done
      tmux new -s "$n"
    else
      tmux attach -t "=main"
    fi
  }
fi
