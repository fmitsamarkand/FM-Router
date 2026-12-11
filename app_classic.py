"""FM Router — простая программа для управления роутером TP-Link XC220-G3v в рабочей сети."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk

import customtkinter as ctk

from router_api import FMRouter, Snapshot

try:
    import keyring
except ImportError:  # программа работает и без него
    keyring = None

APP = "FM Router"
VERSION = "1.1"
LIME = "#B6FF3B"
LIME_HOVER = "#9be01f"
BG = "#0F1115"
CARD = "#181B22"
MUTED = "#9aa0aa"
RED = "#ff6b6b"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")


def run_bg(widget, work, done, fail):
    """Запускает работу с роутером в фоне, чтобы окно не зависало."""
    def worker():
        try:
            result = work()
        except Exception as e:  # noqa: BLE001
            widget.after(0, fail, e)
        else:
            widget.after(0, done, result)
    threading.Thread(target=worker, daemon=True).start()


def lime_button(master, **kw):
    return ctk.CTkButton(master, fg_color=LIME, text_color="black", hover_color=LIME_HOVER, **kw)


class LoginWindow(ctk.CTkFrame):
    def __init__(self, master, on_ok):
        super().__init__(master, fg_color=BG)
        self.on_ok = on_ok
        box = ctk.CTkFrame(self, fg_color=CARD, corner_radius=16)
        box.place(relx=.5, rely=.5, anchor="center")

        ctk.CTkLabel(box, text="FM Router", font=("Segoe UI", 30, "bold"), text_color=LIME).pack(padx=40, pady=(30, 4))
        ctk.CTkLabel(box, text="Вход в роутер", text_color=MUTED).pack(pady=(0, 18))

        self.host = ctk.CTkEntry(box, width=280, placeholder_text="Адрес роутера")
        self.user = ctk.CTkEntry(box, width=280, placeholder_text="Логин")
        self.pwd = ctk.CTkEntry(box, width=280, placeholder_text="Пароль администратора", show="•")
        for e in (self.host, self.user, self.pwd):
            e.pack(padx=40, pady=6)
        self.host.insert(0, "192.168.1.1")
        self.user.insert(0, "admin")

        self.remember = ctk.CTkCheckBox(box, text="Запомнить пароль (защищённое хранилище Windows)")
        self.remember.pack(padx=40, pady=(8, 4), anchor="w")

        self.btn = lime_button(box, text="Войти", width=280, height=38, command=self.login)
        self.btn.pack(padx=40, pady=(14, 8))
        self.status = ctk.CTkLabel(box, text="", text_color=RED, wraplength=280)
        self.status.pack(padx=40, pady=(0, 24))
        self.pwd.bind("<Return>", lambda _e: self.login())

        if keyring:
            try:
                saved_user = keyring.get_password(APP, "user@192.168.1.1")
                saved_pwd = keyring.get_password(APP, "pwd@192.168.1.1")
                if saved_pwd:
                    self.pwd.insert(0, saved_pwd)
                    self.remember.select()
                if saved_user:
                    self.user.delete(0, "end")
                    self.user.insert(0, saved_user)
            except Exception:  # noqa: BLE001
                pass

    def login(self):
        host, user, pwd = self.host.get().strip(), self.user.get().strip(), self.pwd.get()
        if not pwd:
            self.status.configure(text="Введите пароль администратора.")
            return
        self.btn.configure(state="disabled", text="Подключаюсь…")
        self.status.configure(text="")
        r = FMRouter(host, user, pwd)

        def ok(used_name):
            if keyring:
                try:
                    if self.remember.get():
                        keyring.set_password(APP, f"user@{host}", used_name)
                        keyring.set_password(APP, f"pwd@{host}", pwd)
                    else:
                        for k in (f"user@{host}", f"pwd@{host}"):
                            try:
                                keyring.delete_password(APP, k)
                            except Exception:  # noqa: BLE001
                                pass
                except Exception:  # noqa: BLE001
                    pass
            self.on_ok(r)

        def fail(e):
            self.btn.configure(state="normal", text="Войти")
            self.status.configure(text=str(e))

        run_bg(self, r.login, ok, fail)


class MainWindow(ctk.CTkFrame):
    def __init__(self, master, router: FMRouter):
        super().__init__(master, fg_color=BG)
        self.r = router
        self.devices = []
        self.nets = []
        self.rules = []
        self.busy = False

        top = ctk.CTkFrame(self, fg_color=BG)
        top.pack(fill="x", padx=20, pady=(16, 6))
        ctk.CTkLabel(top, text="FM Router", font=("Segoe UI", 24, "bold"), text_color=LIME).pack(side="left")
        self.info = ctk.CTkLabel(top, text="", text_color=MUTED)
        self.info.pack(side="left", padx=16)
        self.refresh_btn = ctk.CTkButton(top, text="⟳ Обновить", width=120, command=self.refresh)
        self.refresh_btn.pack(side="right")

        tabs = ctk.CTkTabview(self, fg_color=CARD, segmented_button_selected_color="#4a7a12",
                              segmented_button_selected_hover_color="#5c9417")
        tabs.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self._build_devices(tabs.add("Устройства"))
        self._build_wifi(tabs.add("Wi‑Fi"))
        self._build_blocked(tabs.add("Заблокированные"))
        self.refresh()

    # ---------- вкладка «Устройства» ----------
    def _build_devices(self, tab):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("FM.Treeview", background=CARD, fieldbackground=CARD, foreground="white",
                        rowheight=30, font=("Segoe UI", 11), borderwidth=0)
        style.configure("FM.Treeview.Heading", background="#232733", foreground=LIME, font=("Segoe UI", 11, "bold"))
        style.map("FM.Treeview", background=[("selected", "#2d3a1a")])

        wrap = ctk.CTkFrame(tab, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=8, pady=8)
        cols = ("name", "ip", "mac", "conn", "state")
        self.tree = ttk.Treeview(wrap, columns=cols, show="headings", style="FM.Treeview")
        for c, t, w in zip(cols, ("Имя", "IP", "MAC", "Подключение", "Статус"), (240, 130, 170, 110, 150)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="w")
        self.tree.tag_configure("off", foreground="#6b7280")
        self.tree.tag_configure("blocked", foreground=RED)
        self.tree.tag_configure("me", foreground=LIME)
        sb = ctk.CTkScrollbar(wrap, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(fill="x", padx=8, pady=(0, 8))
        ctk.CTkButton(bar, text="⛔ Заблокировать", fg_color="#c0392b", hover_color="#a93226",
                      command=self.block_selected).pack(side="left")
        ctk.CTkButton(bar, text="✅ Разблокировать", command=self.unblock_selected).pack(side="left", padx=8)
        ctk.CTkLabel(bar, text="Заблокированное устройство остаётся без интернета, пока вы его не разблокируете.",
                     text_color=MUTED).pack(side="left", padx=8)

    def _selected_device(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo(APP, "Сначала выберите устройство в списке.")
            return None
        mac = self.tree.item(sel[0], "values")[2]
        return next((d for d in self.devices if d.mac == mac), None)

    def block_selected(self):
        d = self._selected_device()
        if not d:
            return
        if d.is_me:
            messagebox.showwarning(APP, "Это ваш компьютер — его блокировать нельзя.")
            return
        if not messagebox.askyesno(APP, f"Заблокировать «{d.name}» ({d.ip}, {d.mac})?\nУ него пропадёт интернет."):
            return
        self._do(lambda: self.r.block(d), None)

    def unblock_selected(self):
        d = self._selected_device()
        if not d:
            return
        if not d.blocked:
            messagebox.showinfo(APP, f"«{d.name}» не заблокирован.")
            return
        self._do(lambda: self.r.unblock(d.mac), f"«{d.name}» разблокирован.")

    # ---------- вкладка «Wi‑Fi» ----------
    def _build_wifi(self, tab):
        self.wifi_box = ctk.CTkFrame(tab, fg_color="transparent")
        self.wifi_box.pack(fill="both", expand=True, padx=12, pady=12)

    def _render_wifi(self):
        for w in self.wifi_box.winfo_children():
            w.destroy()
        if not self.nets:
            ctk.CTkLabel(self.wifi_box, text="Роутер не отдал список сетей Wi‑Fi.", text_color=MUTED).pack(anchor="w")
        for net in self.nets:
            card = ctk.CTkFrame(self.wifi_box, fg_color="#20242e", corner_radius=12)
            card.pack(fill="x", pady=8)
            state = "включена" if net.enabled else "выключена"
            ctk.CTkLabel(card, text=f"{net.band}  •  {net.ssid or '—'}  •  {state}",
                         font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=16, pady=(12, 6))
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=(0, 12))
            e = ctk.CTkEntry(row, width=260, placeholder_text="Новый пароль", show="•")
            e.pack(side="left")
            show = ctk.CTkCheckBox(row, text="показать", width=90)
            show.configure(command=lambda e=e, s=show: e.configure(show="" if s.get() else "•"))
            show.pack(side="left", padx=10)
            lime_button(row, text="Сменить пароль",
                        command=lambda n=net, e=e: self.change_pwd(n, e.get())).pack(side="left")
        ctk.CTkLabel(self.wifi_box, text="После смены пароля все устройства этой сети отключатся "
                                         "и подключатся заново уже с новым паролем.",
                     text_color=MUTED).pack(anchor="w", pady=8)

    def change_pwd(self, net, pwd):
        err = self.r.check_password(pwd)
        if err:
            messagebox.showwarning(APP, err)
            return
        if not messagebox.askyesno(APP, f"Сменить пароль сети «{net.ssid}» ({net.band})?\n"
                                        "Все устройства этой сети отключатся.\n"
                                        "Если этот компьютер подключён по Wi‑Fi, он тоже отключится."):
            return
        self._do(lambda: self.r.set_wifi_password(net, pwd), f"Пароль сети «{net.ssid}» изменён.")

    # ---------- вкладка «Заблокированные» ----------
    def _build_blocked(self, tab):
        self.acl_label = ctk.CTkLabel(tab, text="", text_color=MUTED, wraplength=820, justify="left")
        self.acl_label.pack(anchor="w", padx=12, pady=(10, 0))
        self.blk = tk.Listbox(tab, bg=CARD, fg="white", font=("Segoe UI", 12), borderwidth=0,
                              selectbackground="#2d3a1a", highlightthickness=0)
        self.blk.pack(fill="both", expand=True, padx=8, pady=8)
        ctk.CTkButton(tab, text="✅ Разблокировать выбранное", command=self.unblock_from_list).pack(pady=(0, 8))

    def unblock_from_list(self):
        sel = self.blk.curselection()
        if not sel or sel[0] >= len(self.rules):
            messagebox.showinfo(APP, "Выберите устройство в списке.")
            return
        rule = self.rules[sel[0]]
        self._do(lambda: self.r.unblock(rule.mac), f"{rule.name or rule.mac} разблокирован.")

    # ---------- общее ----------
    def _set_busy(self, busy: bool, text: str = ""):
        self.busy = busy
        self.refresh_btn.configure(state="disabled" if busy else "normal")
        self.info.configure(text=text)

    def _do(self, work, ok_text):
        if self.busy:
            return
        self._set_busy(True, "Выполняю…")

        def done(result):
            self._set_busy(False)
            messagebox.showinfo(APP, ok_text or str(result))
            self.refresh()

        def fail(e):
            self._set_busy(False)
            messagebox.showerror(APP, str(e))

        run_bg(self, work, done, fail)

    def refresh(self):
        if self.busy:
            return
        self._set_busy(True, "Загружаю…")

        def done(s: Snapshot):
            self.devices, self.nets, self.rules = s.devices, s.wifi, s.rules or []
            self.tree.delete(*self.tree.get_children())
            for d in self.devices:
                state = "⛔ заблокирован" if d.blocked else ("в сети" if d.active else "не в сети")
                name = d.name + ("  (этот компьютер)" if d.is_me else "")
                tag = "me" if d.is_me else "blocked" if d.blocked else "" if d.active else "off"
                self.tree.insert("", "end", values=(name, d.ip, d.mac, d.conn, state), tags=(tag,))
            online = sum(d.active for d in self.devices)
            self._set_busy(False, f"В сети: {online}   •   Всего известно: {len(self.devices)}")
            self._render_wifi()

            self.blk.delete(0, "end")
            for r in self.rules:
                self.blk.insert("end", f"  {r.name}   —   {r.mac}")
            if s.rules is None:
                self.acl_label.configure(text=f"Чёрный список прочитать не удалось: {s.rules_error}", text_color=RED)
            elif s.acl_enabled is False:
                self.acl_label.configure(
                    text="Контроль доступа в роутере выключен — блокировка не действует. Включите его один раз "
                         "в админке роутера: Безопасность → Контроль доступа → режим «Чёрный список».",
                    text_color=RED)
            else:
                self.acl_label.configure(text=f"В чёрном списке: {len(self.rules)}", text_color=MUTED)

        def fail(e):
            self._set_busy(False)
            messagebox.showerror(APP, str(e))

        run_bg(self, self.r.snapshot, done, fail)


class App(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.title(f"{APP} {VERSION}")
        self.geometry("1000x660")
        self.minsize(840, 540)
        self.router = None
        self.page = LoginWindow(self, self.open_main)
        self.page.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def open_main(self, router):
        self.router = router
        self.page.destroy()
        self.page = MainWindow(self, router)
        self.page.pack(fill="both", expand=True)

    def on_close(self):
        # Выходим из админки, иначе роутер какое-то время не пустит в неё с другого устройства
        if self.router is not None:
            threading.Thread(target=self.router.logout, daemon=True).start()
            self.after(800, self.destroy)
        else:
            self.destroy()


if __name__ == "__main__":
    App().mainloop()
