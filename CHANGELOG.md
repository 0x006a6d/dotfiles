## [v0.4.2] - 2026-12-28

### 右の画像ペイン

別のセッションの tmux set や popup などで tmux が画面全体を描き直すと、画像が消えたままになるのを直した。端末への書き出し量で描き直しを見分け、画像を描き直す (O-352)。

## [v0.4.1] - 2026-12-27

### claude-pick の新規セッション

選択肢に「hermes（この端末）」を足した。その端末の Basalt のモデルで hermes を起動する。Basalt と hermes の両方の設定に muse-wsl がある端末でだけ出る (d-64)。

### 右の画像ペイン

別のペインを開け閉めすると画像が消えたままになるのを直した (O-342)。

## [v0.4.0] - 2026-12-26

### 右の画像ペイン

複数の画像を貼ると、最後の 1 枚だけでなく全部を縦に並べて出す。ペインの上でホイールを回しても、tmux の履歴表示に入って画像が消えることが無い。Ctrl+q で閉じる。画像ペインが無いときや、ほかのペインを拡大しているときは、Ctrl+q はそのままアプリに渡る (O-330)。

### タブの色

Claude の Bash が裏に残っている間は、CPU を使っていなくてもタブを緑にする。新しい版の Claude Code が起動した裏の処理を見つけられず、灰色のままになっていたのも直した (O-329)。

### Claude Code のフック

claude-config の wait_gate.py を PreToolUse に登録した。ファイルが無い端末では何もしない (O-328)。

## [v0.3.0] - 2026-12-25

### tmux の中で画像を表示する

bin/img-pane が tmux の右のペインに画像を出す。Claude Code に貼った画像は、フックから自動で出る。q で閉じる (O-319)。
bash/img.sh の img は、いまのペインに画像を出す。どちらも WezTerm 用で、tmux の allow-passthrough を有効にした (O-318)。
縮める処理と PNG・JPEG・GIF 以外の形式には、python3 の Pillow が要る。

## [v0.2.4] - 2026-12-23

### hermes のタブ名

claude-pick から開いた hermes のタブ名が python3 と出ていたのを、hermes と出るようにした。

## [v0.2.3] - 2026-12-23

### claude-pick の新規セッション

起動するエージェントの選択肢に hermes を足した。hermes は PC の画面の操作もできるので、確認を外すフラグを付けずに起動する。確認の有無は Hermes の承認の設定に従う。

## [v0.2.2] - 2026-12-17

### Claude Code の既定のモデル

既定のモデルを fable から opus に変えた。

## [v0.2.1] - 2026-12-17

### bash-guard の認証の確認

timeout コマンドの無い Mac で、認証が引けるのに push を止めていた不具合を直した。timeout が無い端末では python3 で 5 秒の打ち切りをする。

## [v0.2.0] - 2026-12-17

### Mac の claude-pick と tmux の自動 attach

Mac で claude-pick の新規セッションが起動せずに止まる不具合を直し、新規セッションを ~/dev で開くようにした。Mac の zsh でも、WezTerm で開いたタブが自動で tmux に入る。install.sh が ~/.zshrc に読み込みの行を足す。

### WezTerm の Ctrl+0

Ctrl+0 で main のタブへ移動する。これまでの Ctrl+0（文字の大きさを元に戻す）は無くした。

## [v0.1.0] - 2026-12-16

### Windows 版のステータス行

Claude Code、agy、Codex の Windows 向け設定手順を追加した。agy と Codex は権限モードを2行目に表示し、Claude Code は Orca への通知と表示を並行して行う。
