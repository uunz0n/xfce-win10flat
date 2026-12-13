#!/usr/bin/python3
# win10greet — Windows 10 風格的 greetd 登入器（GTK3，在 cage 裡跑）
# A Windows-10-style login screen for greetd (GTK3, runs inside cage).
# 設定 / config：/etc/win10greet/sessions（每行「名稱=指令」 / one "Name=command" per line）
# 圖片 / images：/usr/local/share/win10greet/{face,background}（沒有也能跑 / both optional）
# SPDX-License-Identifier: MIT
import json, os, pwd, socket, struct, subprocess, threading, math
import cairo  # 讓 PyGObject 能把 cairo.Context 交給 draw

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

SHARE = os.environ.get("WIN10GREET_SHARE", "/usr/local/share/win10greet")
SESSIONS_FILE = os.environ.get("WIN10GREET_SESSIONS", "/etc/win10greet/sessions")
CACHE = os.environ.get("WIN10GREET_CACHE", "/var/cache/win10greet/last-session")

CSS = b"""
* { font-family: "Noto Sans CJK TC", "Noto Sans", sans-serif; transition: none; }
window { background-color: #000000; }
#name { color: #ffffff; font-size: 30px; }
#msg  { color: #ffffff; font-size: 14px; }
#pw {
  background: #ffffff; color: #000000; border: 2px solid #ffffff; border-radius: 0;
  box-shadow: none; min-height: 30px; padding: 0 8px; font-size: 15px;
  caret-color: #000000;
}
#pw:focus { border-color: #ffffff; }
#go {
  background: #0078d7; background-image: none; border: 2px solid #0078d7; border-radius: 0;
  box-shadow: none; min-width: 30px; min-height: 30px; padding: 0; color: #ffffff;
}
#go:hover  { background: #1a88e0; border-color: #1a88e0; }
#go:active { background: #005a9e; border-color: #005a9e; }
.sess {
  background: transparent; background-image: none; border: none; border-radius: 0; box-shadow: none;
  padding: 6px 10px; min-width: 260px; color: #ffffff; font-size: 15px;
}
.sess:hover   { background: rgba(255,255,255,0.15); }
.sess.current { background: rgba(255,255,255,0.28); }
.letter {
  background: #5a5a5a; color: #ffffff; border-radius: 18px;
  min-width: 36px; min-height: 36px; font-size: 16px;
}
.current .letter { background: #0078d7; }
.icon {
  background: transparent; background-image: none; border: none; border-radius: 0; box-shadow: none;
  padding: 8px; color: #ffffff;
}
.icon:hover { background: rgba(255,255,255,0.15); }
menu, .menu { background: #2b2b2b; border: 1px solid #555; padding: 4px 0; border-radius: 0; }
menuitem { color: #ffffff; padding: 8px 24px; font-size: 14px; }
menuitem:hover { background: #4a4a4a; }
"""


# ---------- greetd IPC ----------
class Greetd:
    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.connect(os.environ["GREETD_SOCK"])

    def req(self, obj):
        data = json.dumps(obj).encode()
        self.s.sendall(struct.pack("=I", len(data)) + data)
        n = struct.unpack("=I", self._read(4))[0]
        return json.loads(self._read(n))

    def _read(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.s.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("greetd 斷線")
            buf += chunk
        return buf

    def close(self):
        try:
            self.s.close()
        except OSError:
            pass


def login(username, password, cmd):
    """回傳 None 表示成功（session 已交給 greetd），否則回傳錯誤訊息。"""
    g = Greetd()
    try:
        r = g.req({"type": "create_session", "username": username})
        answered = False
        while r["type"] == "auth_message":
            kind = r["auth_message_type"]
            if kind == "secret":
                resp = password if not answered else ""
                answered = True
            elif kind == "visible":
                resp = username
            else:  # info / error：只是告知
                resp = None
            r = g.req({"type": "post_auth_message_response", "response": resp})
        if r["type"] == "error":
            g.req({"type": "cancel_session"})
            if r.get("error_type") == "auth_error":
                return "密碼不正確。請再試一次。"
            return r.get("description") or "登入失敗"
        r = g.req({"type": "start_session", "cmd": ["/bin/sh", "-c", cmd], "env": []})
        if r["type"] != "success":
            g.req({"type": "cancel_session"})
            return r.get("description") or "無法啟動工作階段"
        return None
    except Exception as e:  # noqa: BLE001
        try:
            g.req({"type": "cancel_session"})
        except Exception:  # noqa: BLE001
            pass
        return f"錯誤：{e}"
    finally:
        g.close()


# ---------- 資料 ----------
def pick_user():
    want = os.environ.get("WIN10GREET_USER")
    for p in pwd.getpwall():
        if want and p.pw_name != want:
            continue
        if want or (1000 <= p.pw_uid < 60000 and not p.pw_shell.endswith(("nologin", "false"))):
            name = p.pw_gecos.split(",")[0] or p.pw_name
            return p.pw_name, name
    return os.environ.get("USER", "user"), os.environ.get("USER", "user")


def load_sessions():
    out = []
    try:
        with open(SESSIONS_FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    out.append((k.strip(), v.strip()))
    except OSError:
        pass
    return out or [("Sway", "sway")]


def last_session():
    try:
        with open(CACHE, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def save_session(name):
    try:
        with open(CACHE, "w", encoding="utf-8") as f:
            f.write(name + "\n")
    except OSError:
        pass


# ---------- 畫圖 ----------
def blurred_bg(w, h):
    path = os.path.join(SHARE, "background")
    try:
        pb = GdkPixbuf.Pixbuf.new_from_file(path)
    except GLib.Error:
        pb = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 16, 9)
        pb.fill(0x1F3A5FFF)
    # 先裁成螢幕比例（cover），再縮很小、放大回來 = 模糊
    sw, sh = pb.get_width(), pb.get_height()
    scale = max(w / sw, h / sh)
    cw, ch = int(w / scale), int(h / scale)
    pb = pb.new_subpixbuf((sw - cw) // 2, (sh - ch) // 2, cw, ch)
    small = pb.scale_simple(max(1, w // 40), max(1, h // 40), GdkPixbuf.InterpType.HYPER)
    small = small.scale_simple(max(1, w // 10), max(1, h // 10), GdkPixbuf.InterpType.BILINEAR)
    big = small.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR)
    # 壓暗：把模糊圖以 70% 不透明度疊到黑底上
    out = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, w, h)
    out.fill(0x000000FF)
    big.composite(out, 0, 0, w, h, 0, 0, 1, 1, GdkPixbuf.InterpType.NEAREST, 178)
    return out


class Avatar(Gtk.DrawingArea):
    SIZE = 190

    def __init__(self):
        super().__init__()
        self.set_size_request(self.SIZE, self.SIZE)
        self.set_halign(Gtk.Align.CENTER)
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(os.path.join(SHARE, "face"))
            self.pb = pb.scale_simple(self.SIZE, self.SIZE, GdkPixbuf.InterpType.HYPER)
        except GLib.Error:
            self.pb = None
        self.connect("draw", self.on_draw)

    def on_draw(self, _w, cr):
        r = self.SIZE / 2
        cr.arc(r, r, r, 0, 2 * math.pi)
        cr.clip()
        if self.pb:
            Gdk.cairo_set_source_pixbuf(cr, self.pb, 0, 0)
            cr.paint()
            return False
        # 沒有頭像：灰底白色人形 / no face image: generic person silhouette
        s = self.SIZE
        cr.set_source_rgb(0.55, 0.55, 0.55)
        cr.paint()
        cr.set_source_rgb(0.92, 0.92, 0.92)
        cr.arc(s * 0.5, s * 0.38, s * 0.17, 0, 2 * math.pi)
        cr.fill()
        cr.save()
        cr.translate(s * 0.5, s * 1.0)
        cr.scale(s * 0.36, s * 0.34)
        cr.arc(0, 0, 1, math.pi, 2 * math.pi)
        cr.restore()
        cr.fill()
        return False


def power_icon():
    da = Gtk.DrawingArea()
    da.set_size_request(24, 24)

    def draw(_w, cr):
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(2)
        cr.arc(12, 13, 9, math.radians(-60), math.radians(240))
        cr.stroke()
        cr.move_to(12, 2)
        cr.line_to(12, 12)
        cr.stroke()
        return False

    da.connect("draw", draw)
    return da


def arrow_icon():
    da = Gtk.DrawingArea()
    da.set_size_request(30, 30)

    def draw(_w, cr):
        cr.set_source_rgb(1, 1, 1)
        cr.set_line_width(2)
        cr.move_to(8, 15); cr.line_to(22, 15); cr.stroke()
        cr.move_to(16, 9); cr.line_to(22, 15); cr.line_to(16, 21); cr.stroke()
        return False

    da.connect("draw", draw)
    return da


# ---------- 視窗 ----------
class Greeter(Gtk.Window):
    def __init__(self):
        super().__init__()
        self.username, display = pick_user()
        self.sessions = load_sessions()
        names = [n for n, _ in self.sessions]
        last = last_session()
        self.current = names.index(last) if last in names else 0
        self.busy = False

        mon = Gdk.Display.get_default().get_monitor(0).get_geometry()
        w, h = mon.width, mon.height

        overlay = Gtk.Overlay()
        self.add(overlay)
        overlay.add(Gtk.Image.new_from_pixbuf(blurred_bg(w, h)))

        # 中間：頭像、名字、密碼
        center = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        center.set_halign(Gtk.Align.CENTER)
        center.set_valign(Gtk.Align.START)
        center.set_margin_top(int(h * 0.28))
        center.pack_start(Avatar(), False, False, 0)
        name = Gtk.Label(label=display, name="name")
        name.set_margin_top(24)
        center.pack_start(name, False, False, 0)

        row = Gtk.Box(spacing=0)
        row.set_halign(Gtk.Align.CENTER)
        row.set_margin_top(26)
        self.pw = Gtk.Entry(name="pw")
        self.pw.set_visibility(False)
        self.pw.set_placeholder_text("密碼")
        self.pw.set_width_chars(24)
        self.pw.connect("activate", self.submit)
        self.go = Gtk.Button(name="go")
        self.go.add(arrow_icon())
        self.go.connect("clicked", self.submit)
        row.pack_start(self.pw, False, False, 0)
        row.pack_start(self.go, False, False, 0)
        center.pack_start(row, False, False, 0)

        self.msg = Gtk.Label(label="", name="msg")
        self.msg.set_margin_top(14)
        center.pack_start(self.msg, False, False, 0)
        overlay.add_overlay(center)

        # 左下：工作階段
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        left.set_halign(Gtk.Align.START)
        left.set_valign(Gtk.Align.END)
        left.set_margin_start(20)
        left.set_margin_bottom(30)
        self.sess_buttons = []
        for i, (n, _cmd) in enumerate(self.sessions):
            b = Gtk.Button()
            b.get_style_context().add_class("sess")
            box = Gtk.Box(spacing=12)
            letter = Gtk.Label(label=n[:1].upper())
            letter.get_style_context().add_class("letter")
            box.pack_start(letter, False, False, 0)
            lab = Gtk.Label(label=n)
            lab.set_xalign(0)
            box.pack_start(lab, True, True, 0)
            b.add(box)
            b.connect("clicked", self.pick, i)
            b.set_can_focus(False)
            left.pack_start(b, False, False, 0)
            self.sess_buttons.append(b)
        overlay.add_overlay(left)
        self.refresh_sessions()

        # 右下：電源
        right = Gtk.Box()
        right.set_halign(Gtk.Align.END)
        right.set_valign(Gtk.Align.END)
        right.set_margin_end(20)
        right.set_margin_bottom(20)
        pbtn = Gtk.Button()
        pbtn.get_style_context().add_class("icon")
        pbtn.add(power_icon())
        pbtn.set_can_focus(False)
        menu = Gtk.Menu()
        for label, cmd in (("睡眠", "suspend"), ("關機", "poweroff"), ("重新啟動", "reboot")):
            it = Gtk.MenuItem(label=label)
            it.connect("activate", lambda _i, c=cmd: subprocess.Popen(["systemctl", c]))
            menu.append(it)
        menu.show_all()
        pbtn.connect("clicked", lambda b: menu.popup_at_widget(b, Gdk.Gravity.NORTH_EAST,
                                                               Gdk.Gravity.SOUTH_EAST, None))
        right.pack_start(pbtn, False, False, 0)
        overlay.add_overlay(right)

        self.connect("destroy", Gtk.main_quit)
        self.fullscreen()
        self.show_all()
        self.pw.grab_focus()

    def refresh_sessions(self):
        for i, b in enumerate(self.sess_buttons):
            ctx = b.get_style_context()
            (ctx.add_class if i == self.current else ctx.remove_class)("current")

    def pick(self, _b, i):
        self.current = i
        self.refresh_sessions()
        self.pw.grab_focus()

    def submit(self, *_a):
        if self.busy:
            return
        self.busy = True
        self.pw.set_sensitive(False)
        self.go.set_sensitive(False)
        self.msg.set_text("歡迎")
        name, cmd = self.sessions[self.current]
        pw = self.pw.get_text()

        def work():
            err = login(self.username, pw, cmd)
            GLib.idle_add(self.done, err, name)

        threading.Thread(target=work, daemon=True).start()

    def done(self, err, name):
        if err is None:
            save_session(name)
            Gtk.main_quit()
            return False
        self.busy = False
        self.msg.set_text(err)
        self.pw.set_text("")
        self.pw.set_sensitive(True)
        self.go.set_sensitive(True)
        self.pw.grab_focus()
        return False


def main():
    prov = Gtk.CssProvider()
    prov.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    Greeter()
    Gtk.main()


if __name__ == "__main__":
    main()
