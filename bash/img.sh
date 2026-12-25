# shellcheck shell=bash
# tmux の中で画像を表示する（WezTerm 用。tmux の allow-passthrough on が要る）。
# 使い方: img ファイル [高さの行数]
# tmux は画像があることを知らないので、スクロールや再描画で消えることがある。

# カーソルの行（ペインの中で数えて 1 から）を出す。応答は「ESC [ 行 ; 桁 R」。
# 先に打たれたキーが混ざったら、取り分けて入力へ戻す。中断されても端末の設定は元に戻す
_img_row() (
  keys="" row="" ask=$'\e[6n' old=$(stty -g < /dev/tty)
  trap 'stty "$old" < /dev/tty' EXIT
  trap 'exit 130' INT
  stty -echo -icanon < /dev/tty
  while :; do
    part=""
    IFS= read -rs -d R -t 2 -p "$ask" part < /dev/tty 2> /dev/tty
    got=$? ask="" keys+=$part
    ((got == 0)) || break
    if [[ "$keys" =~ ^(.*)$'\e['([0-9]+)\;[0-9]+$ ]]; then
      keys=${BASH_REMATCH[1]} row=${BASH_REMATCH[2]}
      break
    fi
    keys+=R
  done
  [[ "$keys" != *\; ]] || keys="${keys%;}\\;"   # tmux は末尾の ; をコマンドの区切りとみなす
  [[ -z "$keys" ]] || tmux send-keys -t "$TMUX_PANE" -l -- "$keys"
  echo "$row"
)

img() {
  local file=${1:-} h=${2:-20} top=0 left=0 rows=${LINES:-24} cols=${COLUMNS:-80} fit data seq row i
  if [[ ! -r "$file" || ! -f "$file" || ! "$h" =~ ^[1-9][0-9]*$ ]]; then
    echo "使い方: img ファイル [高さの行数]" >&2
    return 1
  fi
  if [[ -n "${TMUX:-}" ]]; then
    read -r top left rows cols < <(tmux display -p -t "$TMUX_PANE" '#{pane_top} #{pane_left} #{pane_height} #{pane_width}')
  fi
  if ((rows < 2 || cols < 2)); then
    echo "img: ペインが小さすぎる" >&2
    return 1
  fi
  ((h < rows)) || h=$((rows - 1))
  # 大きさの指定と中身（大きすぎる画像は縮め、写真の向きも直したもの）を受け取る
  data=$("$HOME/dotfiles/bin/img-pane" --encode "$file" "$((cols - 1))" "$h") || return 1
  fit=${data%% *} data=${data#* }
  # 先に行を空けてから、その先頭に戻って描く
  for ((i = 0; i < h; i++)); do echo; done
  printf '\e[%dA' "$h"
  seq=$'\e]1337;'"File=inline=1;$fit;preserveAspectRatio=1;doNotMoveCursor=1:$data"$'\a'
  if [[ -n "${TMUX:-}" ]]; then
    # パススルーの中身は、tmux がカーソル移動を外側の端末へ伝える前に届く。
    # ペイン内の行を問い合わせ、外側の端末での絶対位置へ動かしてから描き、元の位置へ戻す。
    row=$(_img_row)
    if [[ -z "$row" ]]; then
      echo "img: カーソルの位置が分からず、描けなかった。もう一度実行する" >&2
      return 1
    fi
    # shellcheck disable=SC1003  # 末尾は ESC と \ （パススルーの終わり）
    printf '\ePtmux;\e\e7\e\e[%d;%dH\e%s\e\e8\e\\' "$((top + row))" "$((left + 1))" "$seq"
  else
    printf '%s' "$seq"
  fi
  printf '\e[%dB' "$h"
}
