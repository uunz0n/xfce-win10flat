# Win10Flat

Windows 10 風格的 Xfce 主題：扁平、方角、藍色重點色。包含 GTK3 / GTK4 主題、xfwm4 視窗邊框、一套簡約圖示、rofi 搜尋列主題，以及一個給 greetd 用的登入畫面。

A flat, square-cornered, Windows-10-style theme for Xfce: GTK3/GTK4 + xfwm4, a minimal icon set, a rofi theme and a greetd login screen. English notes at the bottom.

![Xfce](screenshots/xfce.png)

| 外觀設定 | 搜尋列（rofi） | 登入畫面（win10greet） |
|---|---|---|
| ![settings](screenshots/xfce-settings.png) | ![rofi](screenshots/rofi.png) | ![greeter](screenshots/greeter.png) |

## 內容

| 資料夾 | 內容 |
|---|---|
| `src/build_theme.py` | 主題產生器，產生 `Win10Flat`（淺色）與 `Win10Flat-Dark`（深色） |
| `icons/Win10Flat-Icons` | 圖示主題：彩色圖示為自繪，單色（symbolic）圖示改自 [Lucide](https://lucide.dev) |
| `rofi/win10flat.rasi` | rofi 主題（搜尋框 + 清單） |
| `greeter/` | win10greet：greetd 的登入畫面（Python + GTK3，在 cage 裡跑） |
| `extras/xfconf/` | 截圖裡的面板、xsettings、xfwm4 設定（選用） |

## 安裝主題

需要 `python3`；建議裝 `libglib2.0-bin`（提供 `gresource`）。

```sh
sudo apt install --no-install-recommends python3 libglib2.0-bin
git clone https://github.com/uunz0n/xfce-win10flat
cd xfce-win10flat
bash install.sh
```

`install.sh` 會：

1. 用系統 GTK 內建的 Adwaita 當基底產生主題，裝到 `~/.themes`
2. 圖示裝到 `~/.local/share/icons`，rofi 主題裝到 `~/.local/share/rofi/themes`
3. 如果正在 Xfce 裡，直接套用 GTK 主題、圖示和視窗邊框（其他設定不動）

其他選項：`--config 檔案`、`--no-apply`（只複製檔案）、`--system`（裝到 `/usr/share`，所有使用者可用）、`--uninstall`（移除）。

主題是在你的電腦上產生的，所以會配合你系統的 GTK 版本。GTK 升級後如果看起來怪怪的，重跑一次 `bash install.sh` 即可。

## 自訂顏色與尺寸

第一次執行 `install.sh` 會建立 `~/.config/win10flat/config.ini`。改完重跑 `bash install.sh` 就會用新設定重新產生主題（更新 repo 不會蓋掉你的設定）。

| 設定 | 說明 | 預設 |
|---|---|---|
| `accent` | 重點色：選取、按鈕框、視窗邊框、開關、滑桿、圖示和 rofi 裡的藍色一起換 | `#0078d7` |
| `radius` | 圓角半徑（px），0 是 Windows 10 的方角 | `0` |
| `titlebar_height` | 視窗標題列高度（px） | `30` |
| `button_width` | 標題列右邊按鈕寬度（px） | `46` |
| `close_hover` | 關閉按鈕滑過的紅色 | `#e81123` |
| `progress` | 進度條顏色 | `#06b025` |
| `variants` | 產生 `light`、`dark` 或兩個都要 | 兩個 |
| `name` | 主題名稱（也會產生「名稱-Dark」） | `Win10Flat` |
| `[light]` `[dark]` | 個別覆寫任何顏色，鍵名見 `src/build_theme.py` 的 `VARIANTS` | |
| `[panel]` | Xfce 面板顏色：`panel_bg`、`panel_fg`、`panel_running`、`panel_focused` | 黑底 |
| `[xfce] font` `title_font` | 套用時順便設定介面字型、標題列字型 | 不改 |

例如紫色重點色、4px 圓角、矮一點的標題列：

```ini
[theme]
accent = #8e44ad
radius = 4
titlebar_height = 24
```

![自訂](screenshots/customize.png)
左：預設　中：上面的設定　右：同一組設定的深色版

### rofi

```sh
rofi -show drun -theme win10flat
```

### 截圖裡的面板（選用）

`extras/xfconf/` 是截圖用的設定：頂部 22px 黑色細面板（左邊工作列、右邊時鐘和選單）、視窗按鈕在右邊。**會覆蓋你目前的面板設定**，要用的話先登出 Xfce，在 tty 裡：

```sh
X=~/.config/xfce4/xfconf/xfce-perchannel-xml
mkdir -p $X && for f in xfce4-panel xsettings xfwm4; do [ -f $X/$f.xml ] && cp $X/$f.xml $X/$f.xml.bak; cp extras/xfconf/$f.xml $X/; done
```

## 登入畫面 win10greet

頭像在中間、密碼框加藍色箭頭、左下選工作階段（會記住上次選的）、右下電源選單（睡眠／關機／重新啟動）。

需要 greetd。

```sh
sudo apt install greetd
bash greeter/install.sh --background ~/Pictures/wallpaper.png
sudo systemctl restart greetd    # 先登出桌面
```

- 頭像：預設用 `~/.face`，沒有就顯示灰色人形；也可以 `--face 圖片`
- 背景：模糊並壓暗後顯示；沒給就是深藍色
- 工作階段清單：`/etc/win10greet/sessions`，每行 `名稱=指令`，例如 `Sway=sway`、`Xfce=/usr/local/bin/xfce-run`
- 還原：`sudo cp /etc/greetd/config.toml.bak-win10greet /etc/greetd/config.toml`

## 已知問題

- Xfce 的預設工作階段會啟動 Thunar。如果你沒裝 Thunar（例如改用 Nemo），xfce4-session 可能在登入約 10 秒後崩潰。解法是裝 Thunar，或在「工作階段和啟動」裡把它拿掉。
- 字型沒有包含在主題裡；截圖用的是 JetBrains Mono 和 Noto Sans CJK TC。

## 授權

- 本專案：MIT（見 [LICENSE](LICENSE)）
- 單色圖示改自 Lucide，ISC 授權（部分圖示源自 Feather，MIT），授權全文在 [`icons/Win10Flat-Icons/LICENSE-lucide`](icons/Win10Flat-Icons/LICENSE-lucide)
- 產生器在安裝時會從系統的 GTK 取出 Adwaita 樣式當基底，那部分屬於 GTK 專案（LGPL-2.1-or-later），不包含在這個 repo 裡

Windows 是 Microsoft Corporation 的商標。本專案與 Microsoft 沒有任何關係，也不包含任何 Microsoft 的圖示、標誌或素材，只是外觀風格類似。

---

## English

Win10Flat is a Windows-10-inspired theme for Xfce.

```sh
sudo apt install --no-install-recommends python3 libglib2.0-bin
bash install.sh            # build & install to ~/.themes, ~/.local/share/icons; apply in Xfce
bash install.sh --system   # install to /usr/share instead
bash install.sh --uninstall
```

Colors and sizes are configurable: edit `~/.config/win10flat/config.ini` (accent color, corner radius, title bar height, button width, per-color overrides, panel colors) and re-run `install.sh`.

The GTK theme is generated at install time on top of your system's built-in Adwaita (extracted with `gresource`), so it matches your GTK version. Re-run the installer after a major GTK upgrade.

`greeter/` contains **win10greet**, a greetd greeter (Python + GTK3 inside cage): `bash greeter/install.sh [--face img] [--background img]`.

License: MIT. Symbolic icons are adapted from Lucide (ISC; see `icons/Win10Flat-Icons/LICENSE-lucide`). Not affiliated with Microsoft; Windows is a trademark of Microsoft Corporation.
