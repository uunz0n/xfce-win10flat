#!/bin/bash
# Win10Flat 安裝 / Install
#   bash install.sh              安裝主題、圖示、rofi 主題到家目錄，並在 Xfce 裡套用
#   bash install.sh --no-apply   只複製檔案，不改 Xfce 設定
#   bash install.sh --system     裝到 /usr/share（所有使用者可用，需要 sudo）
#   bash install.sh --uninstall  移除
#   bash install.sh --config 檔案  用指定的設定檔（預設 ~/.config/win10flat/config.ini）
# 想改顏色、圓角、標題列高度：編輯 ~/.config/win10flat/config.ini 再重跑這個腳本
set -eu
cd "$(dirname "$0")"
APPLY=1; SYSTEM=0; UNINSTALL=0
CFG="${XDG_CONFIG_HOME:-$HOME/.config}/win10flat/config.ini"
while [ $# -gt 0 ]; do
  case "$1" in
    --no-apply) APPLY=0;;
    --system) SYSTEM=1;;
    --uninstall) UNINSTALL=1;;
    --config) CFG="$2"; shift;;
    -h|--help) sed -n '2,8p' "$0"; exit 0;;
    *) echo "未知參數：$1"; exit 1;;
  esac
  shift
done

# 第一次安裝：把預設設定檔放到 ~/.config/win10flat/，之後改那一份
if [ ! -f "$CFG" ]; then
  mkdir -p "$(dirname "$CFG")"; cp config.ini "$CFG"
  echo "已建立設定檔 $CFG（想調顏色、圓角、標題列高度就改這個檔，再重跑 install.sh）"
fi
# 從設定檔讀出幾個安裝時要用的值
cfg() { python3 - "$CFG" "$1" "$2" <<'PY'
import configparser, sys
cp = configparser.ConfigParser(interpolation=None); cp.read(sys.argv[1], encoding="utf-8")
print((cp.get(sys.argv[2], sys.argv[3], fallback="") or "").strip())
PY
}
NAME=$(cfg theme name); NAME=${NAME:-Win10Flat}
ACCENT=$(cfg theme accent | tr 'A-F' 'a-f')
FONT=$(cfg xfce font); TFONT=$(cfg xfce title_font)

if [ "$SYSTEM" = 1 ]; then
  THEMES=/usr/share/themes; ICONS=/usr/share/icons; ROFI=/usr/share/rofi/themes; SUDO=sudo
else
  THEMES="$HOME/.themes"; ICONS="$HOME/.local/share/icons"; ROFI="$HOME/.local/share/rofi/themes"; SUDO=
fi

if [ "$UNINSTALL" = 1 ]; then
  $SUDO rm -rf "$THEMES/$NAME" "$THEMES/$NAME-Dark" "$ICONS/Win10Flat-Icons" "$ROFI/win10flat.rasi"
  echo "已移除。記得在「外觀」與「視窗管理員」設定裡換回其他主題。"
  exit 0
fi

command -v python3 >/dev/null || { echo "需要 python3"; exit 1; }
command -v gresource >/dev/null || echo "提示：建議先裝 libglib2.0-bin（提供 gresource），彈出對話框時背後視窗才不會變色、按鈕不會跳動。"

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
python3 src/build_theme.py --config "$CFG" "$TMP/themes"

# 圖示與 rofi 主題裡的藍色換成設定的重點色
cp -r icons/Win10Flat-Icons rofi/win10flat.rasi "$TMP/"
if [ -n "$ACCENT" ] && [ "$ACCENT" != "#0078d7" ]; then
  grep -rlis '#0078d7' "$TMP/Win10Flat-Icons" "$TMP/win10flat.rasi" | xargs -r sed -i "s/#0078[dD]7/$ACCENT/g"
fi

$SUDO mkdir -p "$THEMES" "$ICONS" "$ROFI"
$SUDO rm -rf "$THEMES/$NAME" "$THEMES/$NAME-Dark" "$ICONS/Win10Flat-Icons"
for d in "$TMP/themes"/*; do $SUDO cp -r "$d" "$THEMES/"; done
$SUDO cp -r "$TMP/Win10Flat-Icons" "$ICONS/"
$SUDO cp "$TMP/win10flat.rasi" "$ROFI/"
command -v gtk-update-icon-cache >/dev/null && $SUDO gtk-update-icon-cache -q -f "$ICONS/Win10Flat-Icons" || true
echo "已安裝：$(cd "$TMP/themes" && ls | sed "s|^|$THEMES/|" | tr "\n" " ")，$ICONS/Win10Flat-Icons，$ROFI/win10flat.rasi"

if [ "$APPLY" = 1 ]; then
  if command -v xfconf-query >/dev/null && xfconf-query -c xsettings -p /Net/ThemeName -n -t string -s "$NAME" 2>/dev/null; then
    xfconf-query -c xsettings -p /Net/IconThemeName -n -t string -s Win10Flat-Icons
    xfconf-query -c xfwm4 -p /general/theme -n -t string -s "$NAME"
    [ -n "$FONT" ] && xfconf-query -c xsettings -p /Gtk/FontName -n -t string -s "$FONT"
    [ -n "$TFONT" ] && xfconf-query -c xfwm4 -p /general/title_font -n -t string -s "$TFONT"
    xfconf-query -c xsettings -p /Gtk/ButtonImages -n -t bool -s false
    echo "已在 Xfce 套用（GTK 主題、圖示、視窗邊框）。"
  else
    echo "現在沒有在 Xfce 裡（或連不到 xfconf），請進 Xfce 後到「外觀」選 $NAME、「視窗管理員」選 $NAME。"
  fi
fi
