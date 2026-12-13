#!/bin/bash
# win10greet 安裝：greetd + Windows 10 風格登入器（在 cage 裡跑）
# Install win10greet as the greetd greeter.
#   bash install.sh [--background 圖片路徑] [--face 頭像路徑]
# 預設頭像用 ~/.face，沒有就顯示灰色人形；沒有背景圖就是深藍色。
set -u
cd "$(dirname "$0")"
say() { printf '\n==> %s\n' "$*"; }
FACE="$HOME/.face"; BG=""
while [ $# -gt 0 ]; do
  case "$1" in
    --face) FACE="$2"; shift 2;;
    --background) BG="$2"; shift 2;;
    *) echo "未知參數：$1"; exit 1;;
  esac
done
[ -f /etc/greetd/config.toml ] || { echo "沒有 /etc/greetd/config.toml，請先安裝 greetd（sudo apt install greetd）"; exit 1; }

say "安裝需要的套件"
sudo apt-get install -y --no-install-recommends python3-gi python3-gi-cairo gir1.2-gtk-3.0 cage fonts-noto-cjk || exit 1

say "安裝 /usr/local/bin/win10greet 與 xfce-run"
sudo install -m 755 win10greet.py /usr/local/bin/win10greet
sudo install -m 755 xfce-run /usr/local/bin/xfce-run

if [ ! -f /etc/win10greet/sessions ]; then
  say "工作階段清單 /etc/win10greet/sessions（可自行編輯）"
  sudo mkdir -p /etc/win10greet
  sudo install -m 644 sessions.example /etc/win10greet/sessions
fi

say "頭像與背景 /usr/local/share/win10greet"
sudo mkdir -p /usr/local/share/win10greet
[ -f "$FACE" ] && sudo install -m 644 "$FACE" /usr/local/share/win10greet/face && echo "  頭像：$FACE"
[ -n "$BG" ] && [ -f "$BG" ] && sudo install -m 644 "$BG" /usr/local/share/win10greet/background && echo "  背景：$BG"

say "記住上次工作階段用的資料夾"
GU=$(sed -n 's/^[[:space:]]*user[[:space:]]*=[[:space:]]*"\(.*\)"/\1/p' /etc/greetd/config.toml | head -1)
GU=${GU:-_greetd}
sudo mkdir -p /var/cache/win10greet
sudo chown "$GU" /var/cache/win10greet

say "改 /etc/greetd/config.toml（原檔備份為 config.toml.bak-win10greet）"
[ -f /etc/greetd/config.toml.bak-win10greet ] || sudo cp /etc/greetd/config.toml /etc/greetd/config.toml.bak-win10greet
NEW='command = "cage -s -- /usr/local/bin/win10greet"'
# 只改 [default_session] 區段裡的 command
sudo sed -i "/^\[default_session\]/,/^\[/{s#^[[:space:]]*command[[:space:]]*=.*#$NEW#}" /etc/greetd/config.toml
grep -n 'command' /etc/greetd/config.toml

/usr/bin/python3 -m py_compile /usr/local/bin/win10greet && echo "  語法 OK"
echo
echo "完成。登出桌面後執行：sudo systemctl restart greetd"
echo "還原：sudo cp /etc/greetd/config.toml.bak-win10greet /etc/greetd/config.toml && sudo systemctl restart greetd"
