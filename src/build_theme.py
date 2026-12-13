#!/usr/bin/env python3
"""Win10Flat: 自製的 Windows 10 風格 GTK3/GTK4 + xfwm4 主題產生器。
用法: python3 build_theme.py [--config 設定檔] [輸出資料夾]
      預設輸出到 ~/.themes，產生 Win10Flat 與 Win10Flat-Dark。
      設定檔格式見 repo 根目錄的 config.ini；沒給 --config 時依序找
      $XDG_CONFIG_HOME/win10flat/config.ini、repo 的 config.ini。
SPDX-License-Identifier: MIT
"""
import configparser, os, re, sys

_args = sys.argv[1:]
CONFIG = None
if "--config" in _args:
    i = _args.index("--config")
    CONFIG = _args[i + 1]
    del _args[i:i + 2]
OUT = _args[0] if _args else os.path.expanduser("~/.themes")

VARIANTS = {
    "Win10Flat": dict(
        dark=False,
        bg="#f0f0f0", base="#ffffff", fg="#000000", muted="#6d6d6d", insens="#a0a0a0",
        border="#adadad", border_soft="#d9d9d9",
        btn="#e1e1e1", btn_hover="#e5f1fb", btn_hover_border="#0078d7",
        btn_active="#cce4f7", btn_active_border="#005499",
        entry_border="#7a7a7a", entry_hover="#171717", check_border="#333333",
        row_hover="#e5f3ff", row_sel="#cce8ff", icon_sel="#cce8ff", row_sel_border="#99d1ff", row_sel_fg="#000000",
        menu="#f2f2f2", menu_border="#cccccc", menu_hover="#91c9f7", menu_hover_border="#91c9f7",
        trough="#e6e6e6", sb_trough="#f0f0f0", sb_slider="#cdcdcd", sb_slider_hover="#a6a6a6", sb_slider_active="#606060",
        tooltip="#ffffff", tooltip_fg="#575757", tooltip_border="#767676",
        header="#ffffff", header_fg="#000000",
        # xfwm4
        wm_title="#ffffff", wm_title_inactive="#ffffff",
        wm_text="#000000", wm_text_inactive="#999999",
        wm_border="#0078d7", wm_border_inactive="#aaaaaa",
        wm_glyph="#000000", wm_glyph_inactive="#999999",
        wm_hover="#e5e5e5", wm_pressed="#cccccc",
    ),
    "Win10Flat-Dark": dict(
        dark=True,
        bg="#202020", base="#191919", fg="#ffffff", muted="#a0a0a0", insens="#6d6d6d",
        border="#5a5a5a", border_soft="#333333",
        btn="#333333", btn_hover="#3d3d3d", btn_hover_border="#7a7a7a",
        btn_active="#4a4a4a", btn_active_border="#9a9a9a",
        entry_border="#7a7a7a", entry_hover="#c8c8c8", check_border="#c8c8c8",
        row_hover="#2d2d2d", row_sel="#0f4d7a", icon_sel="#b3d7f7", row_sel_border="#1a6aa6", row_sel_fg="#ffffff",
        menu="#2b2b2b", menu_border="#3f3f3f", menu_hover="#414141", menu_hover_border="#414141",
        trough="#3a3a3a", sb_trough="#171717", sb_slider="#4d4d4d", sb_slider_hover="#7a7a7a", sb_slider_active="#a6a6a6",
        tooltip="#2b2b2b", tooltip_fg="#ffffff", tooltip_border="#767676",
        header="#202020", header_fg="#ffffff",
        wm_title="#202020", wm_title_inactive="#2b2b2b",
        wm_text="#ffffff", wm_text_inactive="#8a8a8a",
        wm_border="#0078d7", wm_border_inactive="#3f3f3f",
        wm_glyph="#ffffff", wm_glyph_inactive="#8a8a8a",
        wm_hover="#3d3d3d", wm_pressed="#555555",
    ),
}
ACCENT = "#0078d7"
ACCENT_DARK = "#005a9e"
PROGRESS = "#06b025"
CLOSE_HOVER = "#e81123"
CLOSE_PRESSED = "#f1707a"
PANEL = dict(panel_bg="#000000", panel_fg="#d8dbe2", panel_hover="#2b2b2b",
             panel_active="#333333", panel_running="#4a9be0", panel_focused="#76b9ed")
NAME = "Win10Flat"
BUILD = ("light", "dark")
RADIUS = 0
TITLE_PX = 30
BTN_W = 46


# ---------------- 使用者設定（config.ini） ----------------
def _hex(c):
    c = c.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", c):
        raise ValueError(f"不是顏色：{c!r}（要像 #0078d7）")
    return "#" + c.lower()


def _mix(a, b, t):
    """a 往 b 混合 t（0~1）"""
    a, b = _hex(a), _hex(b)
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def _find_config():
    if CONFIG:
        return CONFIG
    xdg = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    for p in (os.path.join(xdg, "win10flat", "config.ini"),
              os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.ini")):
        if os.path.isfile(p):
            return p
    return None


def load_config():
    global ACCENT, ACCENT_DARK, PROGRESS, CLOSE_HOVER, CLOSE_PRESSED, NAME, BUILD, RADIUS, TITLE_PX, BTN_W
    path = _find_config()
    if not path:
        return
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(path, encoding="utf-8")
    t = cp["theme"] if cp.has_section("theme") else {}

    def get(sec, key):
        v = sec.get(key, "") if sec else ""
        return v.strip() if v else ""

    NAME = get(t, "name") or NAME
    v = get(t, "variants")
    if v:
        BUILD = tuple(x.strip() for x in v.replace(",", " ").split() if x.strip() in ("light", "dark")) or BUILD
    if get(t, "radius"):
        RADIUS = max(0, int(get(t, "radius")))
    if get(t, "titlebar_height"):
        TITLE_PX = max(16, int(get(t, "titlebar_height")))
    if get(t, "button_width"):
        BTN_W = max(20, int(get(t, "button_width")))
    if get(t, "close_hover"):
        CLOSE_HOVER = _hex(get(t, "close_hover"))
        CLOSE_PRESSED = _mix(CLOSE_HOVER, "#ffffff", 0.4)
    if get(t, "progress"):
        PROGRESS = _hex(get(t, "progress"))
    if get(t, "accent"):
        a = _hex(get(t, "accent"))
        if a != ACCENT:
            # 重點色改了：所有用到藍色的地方一起換，淺色系用重點色加白調出
            ACCENT, ACCENT_DARK = a, _mix(a, "#000000", 0.25)
            L, D = VARIANTS["Win10Flat"], VARIANTS["Win10Flat-Dark"]
            L.update(btn_hover=_mix(a, "#ffffff", 0.90), btn_hover_border=a,
                     btn_active=_mix(a, "#ffffff", 0.80), btn_active_border=_mix(a, "#000000", 0.30),
                     row_hover=_mix(a, "#ffffff", 0.90), row_sel=_mix(a, "#ffffff", 0.80),
                     icon_sel=_mix(a, "#ffffff", 0.80), row_sel_border=_mix(a, "#ffffff", 0.60),
                     menu_hover=_mix(a, "#ffffff", 0.45), menu_hover_border=_mix(a, "#ffffff", 0.45),
                     wm_border=a)
            D.update(row_sel=_mix(a, "#000000", 0.45), row_sel_border=_mix(a, "#000000", 0.20),
                     icon_sel=_mix(a, "#ffffff", 0.70), wm_border=a)
            PANEL.update(panel_running=_mix(a, "#ffffff", 0.25), panel_focused=_mix(a, "#ffffff", 0.45))
    # 個別顏色覆寫：[light]、[dark]、[panel] 區段，鍵名同 VARIANTS / PANEL
    for sec, target in (("light", VARIANTS["Win10Flat"]), ("dark", VARIANTS["Win10Flat-Dark"]), ("panel", PANEL)):
        if cp.has_section(sec):
            for k, val in cp[sec].items():
                if k not in target or k == "dark":
                    print(f"警告：[{sec}] 沒有 {k} 這個設定，略過", file=sys.stderr)
                    continue
                if val.strip():
                    target[k] = _hex(val)
    print("使用設定檔：", os.path.abspath(path))


def define_colors(c):
    keys = [k for k in c if not k.startswith("wm_") and k != "dark"]
    lines = [f"@define-color w10_{k} {c[k]};" for k in keys]
    lines += [f"@define-color w10_accent {ACCENT};", f"@define-color w10_accent_dark {ACCENT_DARK};",
              f"@define-color w10_progress {PROGRESS};", f"@define-color w10_close {CLOSE_HOVER};",
              f"@define-color w10_close_pressed {CLOSE_PRESSED};"]
    lines += [f"@define-color w10_{k} {v};" for k, v in PANEL.items()]
    # 讓沿用 Adwaita 命名色的應用程式也拿到同一組顏色
    lines += [
        "@define-color theme_bg_color @w10_bg;", "@define-color theme_fg_color @w10_fg;",
        "@define-color theme_base_color @w10_base;", "@define-color theme_text_color @w10_fg;",
        "@define-color theme_selected_bg_color @w10_accent;", "@define-color theme_selected_fg_color #ffffff;",
        "@define-color insensitive_fg_color @w10_insens;", "@define-color borders @w10_border;",
        "@define-color accent_color @w10_accent;", "@define-color accent_bg_color @w10_accent;",
        "@define-color accent_fg_color #ffffff;",
        "@define-color theme_unfocused_selected_bg_color @w10_border_soft;", "@define-color theme_unfocused_selected_fg_color @w10_fg;",
        "@define-color theme_unfocused_fg_color @w10_fg;", "@define-color theme_unfocused_text_color @w10_fg;",
        "@define-color theme_unfocused_bg_color @w10_bg;", "@define-color theme_unfocused_base_color @w10_base;",
        "@define-color window_bg_color @w10_bg;", "@define-color window_fg_color @w10_fg;",
        "@define-color view_bg_color @w10_base;", "@define-color view_fg_color @w10_fg;",
        "@define-color headerbar_bg_color @w10_header;", "@define-color headerbar_fg_color @w10_header_fg;",
        "@define-color popover_bg_color @w10_menu;", "@define-color popover_fg_color @w10_fg;",
        "@define-color card_bg_color @w10_base;", "@define-color dialog_bg_color @w10_bg;",
    ]
    return "\n".join(lines)


# GTK3 與 GTK4 共用的元件樣式（兩邊都認得的選擇器）
COMMON_CSS = r"""
/* 不要過場動畫：滑過、點選都瞬間切換（Windows 10 的控制項就是這樣） */
* { transition: none; }

/* ---------- 全域：方角、無陰影、扁平 ---------- */
* {
  border-radius: 0;
  box-shadow: none;
  text-shadow: none;
  -gtk-icon-shadow: none;
  transition-duration: 60ms;
}

window, .background { background-color: @w10_bg; color: @w10_fg; }
.view, textview text, iconview, treeview.view, list, listview, columnview, gridview,
placessidebar list, .sidebar { background-color: @w10_base; color: @w10_fg; }
*:disabled, label:disabled { color: @w10_insens; }

selection, *:selected, .view:selected, text selection {
  background-color: @w10_accent; color: #ffffff;
}

/* ---------- 按鈕（Win32 經典扁平按鈕） ---------- */
button {
  min-height: 22px;
  min-width: 16px;
  padding: 2px 10px;
  background-image: none;
  background-color: @w10_btn;
  border: 1px solid @w10_border;
  color: @w10_fg;
}
button:hover { background-color: @w10_btn_hover; border-color: @w10_btn_hover_border; }
button:active, button:checked { background-color: @w10_btn_active; border-color: @w10_btn_active_border; }
button:not(#w):hover, button:not(#w):active, button:not(#w):checked, button:not(#w):disabled, button:not(#w):focus { background-image: none; box-shadow: none; text-shadow: none; }
button:disabled { background-color: alpha(@w10_btn, 0.6); border-color: @w10_border_soft; color: @w10_insens; }
button:focus:focus-visible, button:focus { border-color: @w10_accent; }
button.suggested-action, button.default { border: 2px solid @w10_accent; padding: 1px 9px; }
button.destructive-action { background-color: @w10_close; border-color: @w10_close; color: #ffffff; }
button.flat, .linked > button.flat, button.image-button.flat, toolbar button, .toolbar button,
.inline-toolbar button { background-color: transparent; border-color: transparent; }
button.flat:hover, toolbar button:hover, .toolbar button:hover { background-color: @w10_row_hover; border-color: @w10_row_sel_border; }
button.flat:active, button.flat:checked, toolbar button:checked, .toolbar button:checked { background-color: @w10_row_sel; border-color: @w10_row_sel_border; }
.linked > button { border-right-width: 0; }
.linked > button:last-child { border-right-width: 1px; }

/* ---------- 輸入框 ---------- */
entry, spinbutton:not(.vertical), .entry {
  min-height: 22px;
  padding: 0 6px;
  background-color: @w10_base;
  color: @w10_fg;
  border: 1px solid @w10_entry_border;
  background-image: none;
}
entry:hover, spinbutton:hover { border-color: @w10_entry_hover; }
entry:focus, entry:focus-within, spinbutton:focus, spinbutton:focus-within { border-color: @w10_accent; }
entry:disabled { background-color: @w10_bg; border-color: @w10_border_soft; }
spinbutton entry, spinbutton text { border: none; }
spinbutton button { border-width: 0 0 0 1px; min-width: 18px; padding: 0 2px; }

/* ---------- 核取方塊 / 選項按鈕 ---------- */
check:not(#w), radio:not(#w) {
  min-width: 11px; min-height: 11px; border-radius: 0;
  margin: 0 6px 0 0;
  background-image: none;
  background-color: @w10_base;
  border: 1px solid @w10_check_border;
  color: transparent;
  -gtk-icon-source: none;
}
check:not(#w):hover, radio:not(#w):hover { border-color: @w10_accent; }
check:not(#w):checked, check:not(#w):indeterminate { color: @w10_fg;
  -gtk-icon-source: -gtk-icontheme("object-select-symbolic"); }
check:not(#w):checked:hover, check:not(#w):indeterminate:hover { color: @w10_accent; }
check:not(#w):indeterminate { -gtk-icon-source: none;
  background-image: linear-gradient(@w10_fg, @w10_fg); background-size: 7px 7px; background-position: center; background-repeat: no-repeat; }
radio:not(#w) { border-radius: 50%; }
radio:not(#w):checked {
  background-image: radial-gradient(circle, @w10_fg 0px, @w10_fg 3px, @w10_base 4px); }
radio:not(#w):checked:hover { border-color: @w10_accent;
  background-image: radial-gradient(circle, @w10_accent 0px, @w10_accent 3px, @w10_base 4px); }
check:not(#w):disabled, radio:not(#w):disabled { border-color: @w10_insens; background-color: @w10_bg; }

/* ---------- 進度條（Win10 綠色） ---------- */
progressbar trough { min-height: 14px; background-color: @w10_trough; border: 1px solid @w10_border; }
progressbar progress { min-height: 12px; background-color: @w10_progress; border: none; background-image: none; }
progressbar.osd trough, progressbar.osd progress { min-height: 3px; border: none; }
progressbar.osd progress { background-color: @w10_accent; }
levelbar block.filled { background-color: @w10_accent; }
levelbar trough, levelbar block.empty { background-color: @w10_trough; border-color: @w10_border; }

/* ---------- 滑桿 ---------- */
scale trough { min-height: 4px; min-width: 4px; background-color: @w10_trough; border: 1px solid @w10_border_soft; }
scale highlight { background-color: @w10_accent; border: none; }
scale slider:not(#w) {
  min-width: 11px; min-height: 21px; margin: -10px 0;
  background-color: @w10_accent; border: none; border-radius: 0; background-image: none; -gtk-icon-source: none;
}
scale slider:not(#w):disabled { background-color: @w10_insens; }
scale.vertical slider:not(#w) { min-width: 21px; min-height: 11px; margin: 0 -10px; }
scale slider:not(#w):hover { background-color: @w10_fg; }

/* ---------- 捲軸（有箭頭、不浮動） ---------- */
scrollbar { background-color: @w10_sb_trough; border: none; }
scrollbar.vertical { border-left: 1px solid @w10_border_soft; }
scrollbar.horizontal { border-top: 1px solid @w10_border_soft; }
scrollbar slider {
  min-width: 15px; min-height: 15px; margin: 0;
  border: 1px solid @w10_sb_trough; background-color: @w10_sb_slider;
}
scrollbar slider:hover { background-color: @w10_sb_slider_hover; }
scrollbar slider:active { background-color: @w10_sb_slider_active; }
scrollbar button { min-width: 15px; min-height: 15px; padding: 0; border: none; background-color: transparent; color: @w10_muted; }
scrollbar button:hover { background-color: @w10_btn; color: @w10_fg; }

/* ---------- 選單 ---------- */
menu, .menu, .context-menu, popover.menu contents, popover.menu > contents {
  background-color: @w10_menu; color: @w10_fg; border: 1px solid @w10_menu_border; padding: 2px;
}
menuitem, modelbutton, popover.menu modelbutton { min-height: 22px; padding: 2px 24px 2px 10px; border: 1px solid transparent; }
menuitem:hover, modelbutton:hover, popover.menu modelbutton:hover { background-color: @w10_menu_hover; color: @w10_fg; }
menubar { background-color: @w10_base; border-bottom: 1px solid @w10_border_soft; padding: 0; }
menubar > menuitem, menubar > item { padding: 3px 8px; }
menubar > menuitem:hover, menubar > item:hover, menubar > item:selected { background-color: @w10_row_hover; border: 1px solid @w10_row_sel_border; color: @w10_fg; }
separator { background-color: @w10_border_soft; min-width: 1px; min-height: 1px; }
popover, popover contents, popover > contents { background-color: @w10_menu; border: 1px solid @w10_menu_border; }
popover arrow { background-color: @w10_menu; border-color: @w10_menu_border; }

/* ---------- 下拉選單 ---------- */
combobox button, dropdown > button { padding: 2px 6px; }

/* ---------- 清單 / 樹狀檢視（檔案總管風格選取） ---------- */
treeview.view:hover, list > row:hover, listview > row:hover, columnview row:hover, iconview:hover {
  background-color: @w10_row_hover;
}
treeview.view:selected, list > row:selected, listview > row:selected, columnview row:selected, iconview:selected,
placessidebar row:selected, .sidebar row:selected {
  background-color: @w10_row_sel; color: @w10_row_sel_fg;
}
/* Thunar 會用這個顏色去「染」被選取的圖示，深色版用淺藍以免圖示變黑 */
iconview:not(#w):selected, iconview:not(#w):selected:focus, .view.thunar:not(#w):selected { background-color: @w10_icon_sel; }
treeview.view:selected:focus, list > row:selected:focus { background-color: @w10_row_sel; color: @w10_row_sel_fg; }
treeview.view header button, columnview > header > button {
  background-color: @w10_base; border-width: 0 1px 1px 0; border-color: @w10_border_soft; color: @w10_muted; padding: 2px 8px;
}
treeview.view header button:hover { background-color: @w10_row_hover; }
row { min-height: 22px; }

/* ---------- 分頁 ---------- */
notebook { background-color: @w10_base; }
notebook > header { background-color: @w10_bg; border-color: @w10_border_soft; padding: 0; }
notebook > header tab {
  min-height: 22px; padding: 2px 10px; margin: 0;
  background-color: @w10_bg; border: 1px solid @w10_border_soft; color: @w10_fg;
}
notebook > header tab:hover { background-color: @w10_row_hover; }
notebook > header.top tab { margin-top: 2px; }
notebook > header.top tab:checked { background-color: @w10_base; border-bottom-color: @w10_base; margin-top: 0; padding-bottom: 4px; }
notebook:not(#w) > header tab, notebook:not(#w) > header tab:checked, notebook:not(#w) > header tab:hover { box-shadow: none; outline: none; }
notebook > header:not(.top) tab:checked { background-color: @w10_base; }
notebook > stack:not(:only-child) { border: 1px solid @w10_border_soft; border-top: none; }
/* Win32 屬性頁式分頁：緊貼、共用框線、選中的那頁白底並和內容接起來 */
notebook:not(#w) > header { padding: 0; margin: 0; box-shadow: none; background-image: none; }
notebook:not(#w) > header.top { border-bottom: 1px solid @w10_border_soft; padding: 4px 4px 0 4px; }
notebook:not(#w) > header > tabs { margin: 0; padding: 0; }
notebook:not(#w) > header.top > tabs > tab, notebook:not(#w) > header.top > tab {
  margin: 2px 0 -1px -1px; padding: 2px 10px; min-height: 20px; min-width: 0;
  border: 1px solid @w10_border_soft; border-bottom: none; border-radius: 0;
  background-color: @w10_bg; background-image: none; box-shadow: none; outline: none; color: @w10_fg;
}
notebook:not(#w) > header.top > tabs > tab:first-child, notebook:not(#w) > header.top > tab:first-child { margin-left: 0; }
notebook:not(#w) > header.top > tabs > tab:first-child:checked, notebook:not(#w) > header.top > tab:first-child:checked { margin-left: -2px; }
notebook:not(#w) > header.top > tabs > tab:hover, notebook:not(#w) > header.top > tab:hover {
  background-color: @w10_row_hover; border-color: @w10_row_sel_border; box-shadow: none;
}
notebook:not(#w) > header.top > tabs > tab:checked, notebook:not(#w) > header.top > tab:checked {
  margin: 0 -2px -1px -3px; padding: 4px 12px 2px 12px; background-color: @w10_base;
  border-color: @w10_border_soft; border-bottom: 1px solid @w10_base; box-shadow: none;
}
notebook:not(#w) > header tab label { font-weight: normal; }
notebook:not(#w) > stack:not(:only-child) { border: 1px solid @w10_border_soft; border-top: none; }

/* ---------- 標題列（CSD 應用程式，例如 GNOME 系列） ---------- */
headerbar, .titlebar:not(headerbar) {
  min-height: 30px; padding: 0 0 0 8px;
  background-color: @w10_header; background-image: none; color: @w10_header_fg;
  border: none; border-bottom: 1px solid @w10_border_soft;
}
headerbar:backdrop { color: @w10_insens; }
headerbar .title { font-weight: normal; }
headerbar button { background-color: transparent; border-color: transparent; min-height: 30px; padding: 0 10px; }
headerbar button:hover { background-color: @w10_row_hover; border-color: transparent; }
headerbar windowcontrols button, headerbar button.titlebutton, .titlebar button.titlebutton {
  min-width: 46px; min-height: 30px; padding: 0; margin: 0;
  background-color: transparent; border: none; color: @w10_header_fg;
}
headerbar windowcontrols button:hover, headerbar button.titlebutton:hover { background-color: alpha(@w10_fg, 0.1); }
headerbar windowcontrols button.close:hover, headerbar button.titlebutton.close:hover { background-color: @w10_close; color: #ffffff; }
headerbar windowcontrols button.close:active, headerbar button.titlebutton.close:active { background-color: @w10_close_pressed; }
headerbar windowcontrols button image, headerbar button.titlebutton image { background: none; padding: 0; }
decoration { box-shadow: 0 0 0 1px @w10_accent; border-radius: 0; margin: 0; }
decoration:backdrop { box-shadow: 0 0 0 1px @w10_wm_border_inactive_placeholder; }

/* ---------- 工具提示 ---------- */
tooltip, tooltip.background {
  background-color: @w10_tooltip; color: @w10_tooltip_fg; border: 1px solid @w10_tooltip_border; padding: 2px 4px;
}
tooltip * { color: @w10_tooltip_fg; }


/* ---------- 強制方角（蓋過 Adwaita 較具體的選擇器） ---------- */
button:not(#w), entry:not(#w), spinbutton:not(#w), combobox:not(#w) > box > button:not(#w),
.linked > button:not(#w), .linked > entry:not(#w), notebook:not(#w) > header tab, menu:not(#w), .menu:not(#w),
popover:not(#w), popover:not(#w) > contents, popover:not(#w) contents, tooltip:not(#w), tooltip:not(#w).background,
progressbar:not(#w) trough, progressbar:not(#w) progress, scale:not(#w) trough, scale:not(#w) highlight, scale:not(#w) fill,
scrollbar:not(#w) slider, headerbar:not(#w), .titlebar:not(#w), decoration:not(#w), window:not(#w), frame:not(#w) > border,
infobar:not(#w), .app-notification:not(#w), menuitem:not(#w), modelbutton:not(#w), row:not(#w), list:not(#w),
levelbar:not(#w) block, levelbar:not(#w) trough, calendar:not(#w), dialog:not(#w), messagedialog:not(#w),
.osd:not(#w), toolbar:not(#w), .view:not(#w), textview:not(#w), searchbar:not(#w) > revealer > box {
  border-radius: 0;
}

/* 強制無陰影、無漸層（Adwaita 的按鈕有白色內光和外陰影） */
button:not(#w), entry:not(#w), spinbutton:not(#w), combobox:not(#w) button, notebook:not(#w) > header tab,
menu:not(#w), popover:not(#w) > contents, tooltip:not(#w), progressbar:not(#w) trough, scale:not(#w) slider,
check:not(#w), radio:not(#w), toolbar:not(#w), headerbar:not(#w), switch:not(#w) {
  box-shadow: none; text-shadow: none; -gtk-icon-shadow: none;
}
button:not(#w) { background-image: none; }

/* 進度條 */
progressbar.horizontal:not(#w) trough { min-height: 14px; background-color: @w10_trough; border: 1px solid @w10_border; background-image: none; }
progressbar.horizontal:not(#w) progress { min-height: 14px; margin: 0; background-color: @w10_progress; border: none; background-image: none; }

/* Win10 開關：外框 + 小圓點 */
switch:not(#w) {
  min-width: 40px; min-height: 16px; padding: 0;
  border: 2px solid @w10_fg; border-radius: 10px; box-shadow: none;
  background-color: @w10_base; background-image: none; color: transparent;
}
switch:not(#w):checked { background-color: @w10_accent; border-color: @w10_accent; }
switch:not(#w) slider {
  min-width: 10px; min-height: 10px; margin: 3px 5px; box-shadow: none; outline: none;
  border-radius: 50%; border: none; background-color: @w10_fg; background-image: none;
}
switch:not(#w):checked slider { background-color: #ffffff; }
switch:not(#w):disabled { border-color: @w10_insens; }
switch:not(#w):disabled slider { background-color: @w10_insens; }

/* 預設按鈕：灰底 + 藍框（不是整顆藍） */
button.suggested-action:not(#w), button.default:not(#w) {
  background-color: @w10_btn; background-image: none; color: @w10_fg;
  border: 2px solid @w10_accent; padding: 1px 9px;
}
button.suggested-action:not(#w):hover { background-color: @w10_btn_hover; }
button.suggested-action:not(#w):active { background-color: @w10_btn_active; border-color: @w10_btn_active_border; }

/* 清單選取：蓋過 Adwaita 的白字藍底 */
treeview.view:not(#w):selected, treeview.view:not(#w):selected:focus, iconview:not(#w):selected,
iconview:not(#w):selected:focus, .view:not(#w):selected:focus, list:not(#w) > row:selected,
list:not(#w) > row:selected label, placessidebar:not(#w) row:selected, placessidebar:not(#w) row:selected label,
.sidebar:not(#w):selected, .sidebar:not(#w) row:selected label {
  background-color: @w10_row_sel; color: @w10_row_sel_fg;
}

/* 選單項目滑過：淺藍底黑字（蓋過 Adwaita 的藍底白字） */
menu:not(#w) menuitem:hover, .menu:not(#w) menuitem:hover, .context-menu:not(#w) menuitem:hover,
popover.menu:not(#w) modelbutton:hover {
  background-color: @w10_menu_hover; color: @w10_fg; box-shadow: inset 0 0 0 1px @w10_menu_hover_border;
}
menu:not(#w) menuitem:hover label, menu:not(#w) menuitem:hover accelerator, menu:not(#w) menuitem:hover arrow { color: @w10_fg; }
menu:not(#w) menuitem accelerator { color: @w10_muted; }

/* Nemo：狀態列不要多一層框 */
.nemo-window statusbar frame > border, .nemo-window .nemo-window-pane frame > border { border: none; }
.nemo-window statusbar { padding: 0 6px; }
.nemo-canvas-item:not(#w):selected, .nemo-canvas-item:not(#w):selected:backdrop { background-color: @w10_border_soft; background-image: none; color: @w10_fg; }
.nemo-canvas-item:not(#w):selected:focus, .nemo-canvas-item:not(#w):selected:focus:backdrop { background-color: @w10_icon_sel; color: @w10_fg; }

/* ---------- 其他 ---------- */
frame > border, .frame { border: 1px solid @w10_border_soft; }
toolbar, .toolbar, .primary-toolbar { background-color: @w10_bg; background-image: none; padding: 2px; border: none; }
statusbar { background-color: @w10_bg; border-top: 1px solid @w10_border_soft; padding: 2px 6px; }
infobar, .app-notification { background-color: @w10_row_sel; color: @w10_fg; border: 1px solid @w10_row_sel_border; }
paned > separator { background-color: @w10_border_soft; min-width: 1px; min-height: 1px; background-image: none; }
calendar { background-color: @w10_base; border: 1px solid @w10_border_soft; }
calendar:selected { background-color: @w10_accent; color: #ffffff; }
link, *:link { color: @w10_accent; }
"""

GTK3_ONLY = r"""
/* ---------- 對話框按鈕列：Windows 式灰底、按鈕不貼邊 ---------- */
messagedialog:not(#w) { background-color: @w10_bg; background-image: linear-gradient(to top, @w10_bg 45px, @w10_border_soft 45px, @w10_border_soft 46px, @w10_base 46px); }
buttonbox.dialog-action-area:not(#w), dialog:not(#w) > box > buttonbox.horizontal { margin: 0; padding: 0; }
buttonbox.dialog-action-area:not(#w) > button, dialog:not(#w) > box > buttonbox.horizontal > button, buttonbox.dialog-action-area:not(#w) > button:first-child, dialog:not(#w) > box > buttonbox.horizontal > button:first-child,
buttonbox.dialog-action-area:not(#w) > button:last-child, dialog:not(#w) > box > buttonbox.horizontal > button:last-child {
  min-width: 75px; min-height: 21px; padding: 1px 12px; margin: 10px 0 10px 8px; color: @w10_fg;
  border: 1px solid @w10_border; border-radius: 0; background-color: @w10_btn; background-image: none; box-shadow: none;
}
buttonbox.dialog-action-area:not(#w) > button:first-child, dialog:not(#w) > box > buttonbox.horizontal > button:first-child { margin-left: 11px; }
buttonbox.dialog-action-area:not(#w) > button:last-child, dialog:not(#w) > box > buttonbox.horizontal > button:last-child { margin-right: 11px; }
buttonbox.dialog-action-area:not(#w) > button:hover, dialog:not(#w) > box > buttonbox.horizontal > button:hover { background-color: @w10_btn_hover; border-color: @w10_btn_hover_border; }
buttonbox.dialog-action-area:not(#w) > button:active, dialog:not(#w) > box > buttonbox.horizontal > button:active { background-color: @w10_btn_active; border-color: @w10_btn_active_border; }
buttonbox.dialog-action-area:not(#w) > button:disabled, dialog:not(#w) > box > buttonbox.horizontal > button:disabled { background-color: @w10_bg; border-color: @w10_border_soft; color: @w10_insens; }
buttonbox.dialog-action-area:not(#w) > button.default, dialog:not(#w) > box > buttonbox.horizontal > button.default, buttonbox.dialog-action-area:not(#w) > button:focus, dialog:not(#w) > box > buttonbox.horizontal > button:focus { border: 1px solid @w10_accent; box-shadow: inset 0 0 0 1px @w10_accent; }

/* 下拉選單用 Windows 式清單：點開後清單出現在下方，可按住拖曳、放開即選 */
combobox { -GtkComboBox-appears-as-list: 1; }
combobox window.popup, combobox .popup { border: 1px solid @w10_accent; background-color: @w10_base; }
combobox treeview.view { padding: 0; }
window.popup treeview.view:not(#w):hover, window.popup treeview.view:not(#w):selected, window.popup treeview.view:not(#w):selected:focus { background-color: @w10_accent; color: #ffffff; }
window.popup:not(#w) { border: 1px solid #646464; }
* { outline-color: alpha(@w10_fg, 0.6); outline-style: dotted; outline-width: 1px; outline-offset: -3px; }
/* GTK3：捲軸顯示上下箭頭、不用浮動式 */
* {
  -GtkScrollbar-has-backward-stepper: true;
  -GtkScrollbar-has-forward-stepper: true;
  -GtkScrolledWindow-scrollbar-spacing: 0;
}
scrollbar button.down { -gtk-icon-source: -gtk-icontheme("pan-down-symbolic"); }
scrollbar button.up { -gtk-icon-source: -gtk-icontheme("pan-up-symbolic"); }
scrollbar.horizontal button.down { -gtk-icon-source: -gtk-icontheme("pan-end-symbolic"); }
scrollbar.horizontal button.up { -gtk-icon-source: -gtk-icontheme("pan-start-symbolic"); }
scrollbar.overlay-indicator:not(.dragging):not(.hovering) slider { min-width: 4px; min-height: 4px; }
menuitem check, menuitem radio { margin: 0 6px 0 -18px; }
/* Xfce 面板（頂部細狀態欄由 xfce4-panel 設定成純黑） */
.xfce4-panel, .xfce4-panel.background { background-color: @w10_panel_bg; color: @w10_panel_fg; }
.xfce4-panel button { background-color: transparent; background-image: none; border: none; border-radius: 0;
  color: @w10_panel_fg; padding: 0 8px; min-height: 0; box-shadow: none; }
.xfce4-panel button:hover { background-color: @w10_panel_hover; }
.xfce4-panel label { color: @w10_panel_fg; }
/* 工作列按鈕（正在執行的程式）：Windows 10 樣式，執行中有藍色底線、作用中的再亮一點 */
.xfce4-panel .tasklist button:not(#w), .xfce4-panel #tasklist-button:not(#w), XfceTasklist button:not(#w) {
  min-width: 36px; padding: 0 6px; margin: 0 1px;
  box-shadow: inset 0 -2px @w10_panel_running;
}
.xfce4-panel .tasklist button:not(#w):hover, XfceTasklist button:not(#w):hover { background-color: @w10_panel_hover; }
.xfce4-panel .tasklist button:not(#w):checked, XfceTasklist button:not(#w):checked {
  background-color: @w10_panel_active; box-shadow: inset 0 -2px @w10_panel_focused;
}
.xfce4-panel .tasklist button:not(#w).minimized, XfceTasklist button:not(#w).minimized { box-shadow: inset 0 -2px @w10_panel_running; background-color: transparent; }
/* 桌面圖示 */
XfdesktopIconView.view { background-color: transparent; color: #ffffff; }
XfdesktopIconView.view:selected { background-color: alpha(@w10_accent, 0.4); }
"""

GTK4_ONLY = r"""
*:focus-visible { outline: 1px dotted alpha(@w10_fg, 0.6); outline-offset: -3px; }
entry > text, spinbutton > text, combobox entry, dropdown entry { border: none; }
/* GTK4：一律顯示捲軸，不用浮動式 */
scrollbar.overlay-indicator { background-color: transparent; }
scrollbar.overlay-indicator slider { min-width: 8px; min-height: 8px; }
"""


def strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def backdrop_copy(css):
    """把每條規則複製一份 :backdrop 版本，讓視窗失去焦點時樣子不變（避免切換視窗時整個畫面閃動）。"""
    out = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", strip_comments(css)):
        sels = [x.strip() for x in sel.split(",") if x.strip()]
        sels = [x for x in sels if not x.startswith("*") and ":backdrop" not in x and "@" not in x]
        if not sels or "transition" in body:
            continue
        out.append(",\n".join(x + ":backdrop" if not x.endswith(")") or True else x for x in sels) + " {" + body + "}")
    return "\n/* ---------- :backdrop（自動產生） ---------- */\n" + "\n".join(out) + "\n"


BACKDROP_EXTRA = r"""
window:backdrop, label:backdrop, menubar > menuitem:backdrop, menubar > menuitem:backdrop label,
.view:backdrop, treeview.view:backdrop, iconview:backdrop, entry:backdrop, button:backdrop, button:backdrop label,
notebook > header tab:backdrop label, statusbar:backdrop, toolbar:backdrop, placessidebar:backdrop row label,
.sidebar:backdrop, headerbar:backdrop .title { color: @w10_fg; }
label:disabled:backdrop, button:disabled:backdrop label, entry:disabled:backdrop { color: @w10_insens; }
check:not(#w):backdrop, radio:not(#w):backdrop { background-color: @w10_base; border-color: @w10_check_border; }
check:not(#w):checked:backdrop { color: @w10_fg; }
selection:backdrop, *:selected:backdrop, .view:selected:backdrop, text selection:backdrop { background-color: @w10_accent; color: #ffffff; }
treeview.view:not(#w):selected:backdrop, iconview:not(#w):selected:backdrop, list:not(#w) > row:selected:backdrop,
placessidebar:not(#w) row:selected:backdrop { background-color: @w10_row_sel; color: @w10_row_sel_fg; }
"""


# ---------- 從系統的 GTK 取出 Adwaita 基底樣式，拿掉所有 :backdrop（失焦）規則 ----------
LIBS = {False: ["/usr/lib/x86_64-linux-gnu/libgtk-3.so.0", "/usr/lib/aarch64-linux-gnu/libgtk-3.so.0"],
        True: ["/usr/lib/x86_64-linux-gnu/libgtk-4.so.1", "/usr/lib/aarch64-linux-gnu/libgtk-4.so.1"]}
RES = {(False, False): ("/org/gtk/libgtk/theme/Adwaita/gtk-contained.css", "resource:///org/gtk/libgtk/theme/Adwaita/"),
       (False, True): ("/org/gtk/libgtk/theme/Adwaita/gtk-contained-dark.css", "resource:///org/gtk/libgtk/theme/Adwaita/"),
       (True, False): ("/org/gtk/libgtk/theme/Default/Default-light.css", "resource:///org/gtk/libgtk/theme/Default/"),
       (True, True): ("/org/gtk/libgtk/theme/Default/Default-dark.css", "resource:///org/gtk/libgtk/theme/Default/")}


def split_rules(css):
    """把 CSS 拆成頂層區塊；@keyframes 這種巢狀區塊整塊保留。"""
    out, i, n = [], 0, len(css)
    while i < n:
        j = css.find("{", i); k = css.find(";", i)
        if j == -1:
            break
        head = css[i:j]
        if k != -1 and k < j and head.strip().startswith("@"):
            out.append(("stmt", css[i:k + 1])); i = k + 1; continue
        depth, m = 0, j
        while m < n:
            if css[m] == "{": depth += 1
            elif css[m] == "}":
                depth -= 1
                if depth == 0: break
            m += 1
        out.append(("block", head, css[j:m + 1])); i = m + 1
    return out


def strip_backdrop(css):
    css = strip_comments(css)
    res = []
    for r in split_rules(css):
        if r[0] == "stmt":
            res.append(r[1].strip()); continue
        head, body = r[1].strip(), r[2]
        if head.startswith("@"):
            res.append(head + " " + body); continue
        sels = [x.strip() for x in head.split(",") if ":backdrop" not in x]
        if sels:
            res.append(",\n".join(sels) + " " + body)
    return "\n".join(res) + "\n"


def system_base(gtk4, dark):
    import shutil, subprocess
    if not shutil.which("gresource"):
        return None
    path, prefix = RES[(gtk4, dark)]
    for lib in LIBS[gtk4]:
        if os.path.exists(lib):
            try:
                css = subprocess.run(["gresource", "extract", lib, path], check=True,
                                     capture_output=True, text=True).stdout
            except Exception:
                continue
            css = re.sub(r'url\("(?!resource:|file:|data:)', 'url("' + prefix, css)
            return "/* 由系統 GTK 內建 Adwaita 取出，已移除所有 :backdrop 規則（LGPL，GTK 專案） */\n" + strip_backdrop(css)
    return None


def css_for(c, gtk4):
    base_import = ('@import url("resource:///org/gtk/libgtk/theme/Default/Default-{v}.css");'
                   if gtk4 else
                   '@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained{v}.css");')
    v = ("dark" if c["dark"] else "light") if gtk4 else ("-dark" if c["dark"] else "")
    body = COMMON_CSS.replace("@w10_wm_border_inactive_placeholder", c["wm_border_inactive"])
    imp = ('@import url("base-%s.css");' % ("dark" if c["dark"] else "light")) if BASES.get((gtk4, c["dark"])) else base_import.format(v=v)
    head = ("/* Win10Flat — 自製的 Windows 10 風格主題，以 GTK 內建 Adwaita 為基底覆寫 */\n"
            + imp + "\n\n" + define_colors(c) + "\n")
    extra = GTK4_ONLY if gtk4 else GTK3_ONLY
    if RADIUS:
        # 想要圓角：把強制方角的規則換成指定的半徑（面板、分頁維持方角）
        body = re.sub(r"(?<![-\w])border-radius: 0;", f"border-radius: {RADIUS}px;", body)
    if BASES.get((gtk4, c["dark"])):
        # 基底已經沒有 :backdrop 規則，失焦時自然沿用同一套樣式；不要再複製（複製會提高權重、改變尺寸）
        return head + body + extra
    return head + body + extra + backdrop_copy(body) + BACKDROP_EXTRA


# ---------------- xfwm4 ----------------
MENU_W = 30            # 標題列高度 TITLE_PX、按鈕寬 BTN_W 可在 config.ini 調整


def xpm(name, w, h, px):
    """px(x, y) -> '#rrggbb'"""
    rows = [[px(x, y) for x in range(w)] for y in range(h)]
    colors = sorted({p for r in rows for p in r})
    chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    assert len(colors) <= len(chars)
    cmap = {col: chars[i] for i, col in enumerate(colors)}
    out = ["/* XPM */", f"static char * {name.replace('-', '_')}_xpm[] = {{", f'"{w} {h} {len(colors)} 1",']
    out += [f'"{cmap[col]} c {col}",' for col in colors]
    out += ['"' + "".join(cmap[p] for p in r) + '",' for r in rows]
    out[-1] = out[-1].rstrip(",")
    out.append("};")
    return "\n".join(out) + "\n"


def glyph(kind):
    """回傳 10x10 的點集合（Windows 10 風格線條圖示，自繪）。"""
    s = set()
    if kind == "hide":
        s |= {(x, 5) for x in range(10)}
    elif kind == "maximize":
        for i in range(10):
            s |= {(i, 0), (i, 9), (0, i), (9, i)}
    elif kind == "maximize-toggled":
        for i in range(8):                      # 前方的方框 (0,2)-(7,9)
            s |= {(i, 2), (i, 9), (0, 2 + i), (7, 2 + i)}
        s |= {(x, 0) for x in range(2, 10)}     # 後方的方框露出的上緣與右緣
        s |= {(9, y) for y in range(0, 8)}
        s |= {(2, 1)}
        s |= {(8, 7)}
    elif kind == "close":
        for i in range(10):
            s |= {(i, i), (9 - i, i)}
    elif kind in ("shade", "shade-toggled"):
        pts = [(4, 2), (3, 3), (5, 3), (2, 4), (6, 4), (1, 5), (7, 5)]
        if kind == "shade-toggled":
            pts = [(x, 8 - y) for x, y in pts]
        s |= {(x + 1, y) for x, y in pts}
    elif kind in ("stick", "stick-toggled"):
        for i in range(3, 7):
            s |= {(i, 3), (i, 6), (3, i), (6, i)}
        if kind == "stick-toggled":
            s |= {(4, 4), (5, 4), (4, 5), (5, 5)}
    return s


def write_xfwm4(dirpath, c):
    TITLE_H = TITLE_PX + 1   # 第 0 列 = 1px 視窗邊框
    os.makedirs(dirpath, exist_ok=True)

    def save(name, w, h, px):
        with open(os.path.join(dirpath, name + ".xpm"), "w") as f:
            f.write(xpm(name, w, h, px))

    for state in ("active", "inactive"):
        a = state == "active"
        border = c["wm_border"] if a else c["wm_border_inactive"]
        title = c["wm_title"] if a else c["wm_title_inactive"]
        tpx = lambda x, y, b=border, t=title: b if y == 0 else t
        for i in range(1, 6):
            save(f"title-{i}-{state}", 4, TITLE_H, tpx)
        save(f"top-left-{state}", 1, TITLE_H, lambda x, y, b=border: b)
        save(f"top-right-{state}", 1, TITLE_H, lambda x, y, b=border: b)
        for side in ("left", "right", "bottom", "bottom-left", "bottom-right"):
            save(f"{side}-{state}", 1, 1, lambda x, y, b=border: b)

        # 按鈕：active/inactive/prelight/pressed，外加 toggled 版本
        for kind in ("hide", "maximize", "close", "shade", "stick", "menu"):
            toggles = [""] if kind in ("hide", "close", "menu") else ["", "-toggled"]
            for tg in toggles:
                g = glyph(kind + tg) if kind != "menu" else set()
                w = MENU_W if kind == "menu" else BTN_W
                ox, oy = (w - 10) // 2, 1 + (TITLE_H - 1 - 10) // 2
                for bstate in ("active", "inactive", "prelight", "pressed"):
                    if state == "inactive" and bstate != "inactive":
                        continue
                    if bstate == "inactive":
                        bg, fg, bd = c["wm_title_inactive"], c["wm_glyph_inactive"], c["wm_border_inactive"]
                    else:
                        bg, fg, bd = c["wm_title"], c["wm_glyph"], c["wm_border"]
                    if kind != "menu":
                        if bstate == "prelight":
                            bg = CLOSE_HOVER if kind == "close" else c["wm_hover"]
                            fg = "#ffffff" if kind == "close" else fg
                        elif bstate == "pressed":
                            bg = CLOSE_PRESSED if kind == "close" else c["wm_pressed"]
                            fg = "#ffffff" if kind == "close" else fg

                    def px(x, y, bg=bg, fg=fg, bd=bd, g=g, ox=ox, oy=oy):
                        if y == 0:
                            return bd
                        return fg if (x - ox, y - oy) in g else bg
                    save(f"{kind}{tg}-{bstate}", w, TITLE_H, px)
            # xfwm4 也會找 inactive 狀態的 active 檔名；上面 active 迴圈已全部產生

    themerc = f"""# Win10Flat xfwm4 — 自製，仿 Windows 10 標題列
button_offset=0
button_spacing=0
full_width_title=true
maximized_offset=0
title_alignment=left
title_horizontal_offset=4
title_vertical_offset_active=1
title_vertical_offset_inactive=1
title_shadow_active=false
title_shadow_inactive=false
active_text_color={c['wm_text']}
inactive_text_color={c['wm_text_inactive']}
active_text_shadow_color={c['wm_title']}
inactive_text_shadow_color={c['wm_title_inactive']}
show_app_icon=true
shadow_delta_height=0
shadow_delta_width=0
shadow_delta_x=0
shadow_delta_y=1
shadow_opacity=35
"""
    with open(os.path.join(dirpath, "themerc"), "w") as f:
        f.write(themerc)


BASES = {}


def main():
    load_config()
    want = {"Win10Flat": "light" in BUILD, "Win10Flat-Dark": "dark" in BUILD}
    for g4 in (False, True):
        for dk in (False, True):
            BASES[(g4, dk)] = system_base(g4, dk)
    for key, c in VARIANTS.items():
        if not want[key]:
            continue
        name = NAME + key[len("Win10Flat"):]
        root = os.path.join(OUT, name)
        for sub, gtk4 in (("gtk-3.0", False), ("gtk-4.0", True)):
            os.makedirs(os.path.join(root, sub), exist_ok=True)
            with open(os.path.join(root, sub, "gtk.css"), "w") as f:
                f.write(css_for(c, gtk4))
        # gtk-dark.css：應用程式要求深色時（例如影像檢視器）
        dark = VARIANTS["Win10Flat-Dark"]
        for sub, gtk4 in (("gtk-3.0", False), ("gtk-4.0", True)):
            with open(os.path.join(root, sub, "gtk-dark.css"), "w") as f:
                f.write(css_for(dark, gtk4))
        for sub, g4 in (("gtk-3.0", False), ("gtk-4.0", True)):
            for dk in (False, True):
                if BASES[(g4, dk)]:
                    with open(os.path.join(root, sub, "base-%s.css" % ("dark" if dk else "light")), "w") as f:
                        f.write(BASES[(g4, dk)])
        write_xfwm4(os.path.join(root, "xfwm4"), c)
        with open(os.path.join(root, "index.theme"), "w") as f:
            f.write(f"""[Desktop Entry]
Type=X-GNOME-Metatheme
Name={name}
Comment=自製 Windows 10 風格主題（扁平、方角）
Encoding=UTF-8

[X-GNOME-Metatheme]
GtkTheme={name}
MetacityTheme={name}
IconTheme=Win10Flat-Icons
CursorTheme=Adwaita
ButtonLayout=menu:minimize,maximize,close
""")
    print("built into", OUT)


if __name__ == "__main__":
    main()
