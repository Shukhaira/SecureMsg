import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import time
import json

import auth
import encryption
import messages as msg_store
import attacks
from logger import log_event, read_logs


# ── Design Tokens ──────────────────────────────────────────────────────────────
BG        = "#080C14"          
BG2       = "#0D1220"          
PANEL     = "#111827"         
PANEL2    = "#1A2235"          
BORDER    = "#1E2D45"        
ACCENT    = "#6366F1"         
ACCENT_HV = "#818CF8"          
ACCENT2   = "#10B981"          
DANGER    = "#EF4444"         
WARN      = "#F59E0B"         
INFO      = "#38BDF8"         
FG        = "#F1F5F9"         
FG_MID    = "#94A3B8"          
FG_DIM    = "#475569"          
ENTRY_BG  = "#0F172A"          

# Typography
FONT_H1   = ("Segoe UI Semibold", 20, "bold")
FONT_H2   = ("Segoe UI", 13, "bold")
FONT_B    = ("Segoe UI", 10)
FONT_SM   = ("Segoe UI", 9)
FONT_XS   = ("Segoe UI", 8)
MONO      = ("Cascadia Code", 9)
MONO_ALT  = ("Consolas", 9)

RADIUS    = 8    # conceptual corner radius (used in tag configs)


session = {"username": None, "token": None, "peer": None}


# ── Utility widgets ────────────────────────────────────────────────────────────

def _card(parent, **kw):
    return tk.Frame(parent, bg=PANEL, **kw)

def _label(parent, text, font=FONT_B, fg=FG, bg=PANEL, **kw):
    return tk.Label(parent, text=text, font=font, bg=bg, fg=fg, **kw)

def _entry(parent, show=None, width=30, bg=ENTRY_BG):
    e = tk.Entry(parent, font=FONT_B, bg=bg, fg=FG, insertbackground=ACCENT,
                 relief="flat", width=width, show=show,
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=ACCENT)
    return e

def _btn(parent, text, cmd, color=ACCENT, fg="white", width=16, pad=7):
    b = tk.Button(parent, text=text, command=cmd,
                  font=("Segoe UI", 10, "bold"),
                  bg=color, fg=fg,
                  activebackground=ACCENT_HV, activeforeground="white",
                  relief="flat", cursor="hand2", width=width, pady=pad,
                  bd=0)
    return b

def _ghost_btn(parent, text, cmd, fg=FG_MID, width=18):
    return tk.Button(parent, text=text, command=cmd,
                     font=FONT_SM, bg=PANEL, fg=fg,
                     activebackground=PANEL2, activeforeground=FG,
                     relief="flat", cursor="hand2", width=width, pady=5,
                     highlightthickness=0, bd=0)

def _divider(parent, bg=BG):
    tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=10)

def _tag(parent, text, color=ACCENT):
    """Small pill badge label."""
    return tk.Label(parent, text=f"  {text}  ", font=FONT_XS,
                    bg=color, fg="white", padx=2, pady=1)

def _input_group(parent, label_text, show=None, width=28):
    """Label + entry with bottom-border style."""
    tk.Label(parent, text=label_text, font=("Segoe UI", 9),
             bg=PANEL, fg=FG_MID).pack(anchor="w", pady=(10, 2))
    e = _entry(parent, show=show, width=width)
    e.pack(fill="x", ipady=7)
    return e


# ══════════════════════════════════════════════════════════════════════════════
# App Shell
# ══════════════════════════════════════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SecureMsg — Encrypted Messaging")
        self.geometry("940x660")
        self.minsize(800, 560)
        self.configure(bg=BG)
        self._build_nav()
        self._build_pages()
        self._show_page(0)

    # ── Top navigation bar ─────────────────────────────────────────────────────
    def _build_nav(self):
        self.nav = tk.Frame(self, bg=PANEL, height=52)
        self.nav.pack(side="top", fill="x")
        self.nav.pack_propagate(False)

        # Left — brand
        brand = tk.Frame(self.nav, bg=PANEL)
        brand.pack(side="left", padx=(14, 0))
        nav_logo = tk.Canvas(brand, width=30, height=30,
                             bg=PANEL, highlightthickness=0)
        nav_logo.pack(side="left")
        nav_logo.create_oval(1, 1, 29, 29, fill=ACCENT, outline="")
        nav_logo.create_text(15, 15, text="SM",
                             font=("Segoe UI", 9, "bold"),
                             fill="white", anchor="center")
        tk.Label(brand, text="  SecureMsg", font=("Segoe UI", 12, "bold"),
                 bg=PANEL, fg=FG).pack(side="left")

        # Thin vertical rule
        tk.Frame(self.nav, bg=BORDER, width=1).pack(side="left", fill="y",
                                                     padx=16, pady=10)

        # Nav pills (hidden until logged in)
        self.nav_frame = tk.Frame(self.nav, bg=PANEL)
        self.nav_frame.pack(side="left")
        self.nav_btns = {}
        defs = [("💬  Chat", 3), ("⚔  Attacks", 4), ("📋  Logs", 5)]
        for label, idx in defs:
            b = tk.Button(self.nav_frame, text=label, font=FONT_SM,
                          bg=PANEL, fg=FG_DIM, relief="flat",
                          activebackground=PANEL2, activeforeground=FG,
                          cursor="hand2", padx=10, pady=4,
                          command=lambda i=idx: self._nav_guard(i))
            b.pack(side="left", padx=2)
            self.nav_btns[idx] = b

        # Right side
        right = tk.Frame(self.nav, bg=PANEL)
        right.pack(side="right", padx=12)

        self.lbl_user = tk.Label(right, text="", font=FONT_SM, bg=PANEL, fg=FG_MID)
        self.lbl_user.pack(side="left", padx=(0, 10))

        self.btn_logout = tk.Button(right, text="Sign out", font=FONT_SM,
                                    bg=PANEL2, fg=FG_MID, relief="flat",
                                    activebackground=DANGER, activeforeground="white",
                                    cursor="hand2", padx=10, pady=4,
                                    command=self._logout)
        self._logout_shown = False

        # Status dot
        self.dot = tk.Label(right, text="●", font=("Segoe UI", 10),
                            bg=PANEL, fg=FG_DIM)
        self.dot.pack(side="left")

    def _nav_guard(self, page_idx):
        if not session["username"]:
            messagebox.showwarning("Sign in required", "Please sign in to continue.")
            return
        self._highlight_nav(page_idx)
        self._show_page(page_idx)

    def _highlight_nav(self, active_idx):
        for idx, btn in self.nav_btns.items():
            if idx == active_idx:
                btn.config(fg=ACCENT, bg=PANEL2)
            else:
                btn.config(fg=FG_DIM, bg=PANEL)

    # ── Page container ─────────────────────────────────────────────────────────
    def _build_pages(self):
        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)
        self.pages = {}
        for cls in (LandingPage, RegisterPage, LoginPage,
                    MessagingPage, AttacksPage, LogsPage):
            page = cls(self.container, self)
            self.pages[cls] = page
            page.place(relx=0, rely=0, relwidth=1, relheight=1)

    def _show_page(self, idx):
        order = [LandingPage, RegisterPage, LoginPage,
                 MessagingPage, AttacksPage, LogsPage]
        page = self.pages[order[idx]]
        page.lift()
        if hasattr(page, "on_show"):
            page.on_show()

    def _logout(self):
        if session["username"]:
            auth.logout_user(session["username"])
        session.update(username=None, token=None, peer=None)
        self.lbl_user.config(text="")
        self.dot.config(fg=FG_DIM)
        self.btn_logout.pack_forget()
        self._logout_shown = False
        for btn in self.nav_btns.values():
            btn.config(fg=FG_DIM, bg=PANEL)
        self._show_page(0)

    def on_login_success(self, username):
        session["username"] = username
        self.lbl_user.config(text=f"  {username}", fg=FG)
        self.dot.config(fg=ACCENT2)
        if not self._logout_shown:
            self.btn_logout.pack(side="left", padx=(4, 0))
            self._logout_shown = True
        self._highlight_nav(3)
        self._show_page(3)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 0 — Landing
# ══════════════════════════════════════════════════════════════════════════════
class LandingPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app

        # Center column
        col = tk.Frame(self, bg=BG)
        col.place(relx=0.5, rely=0.5, anchor="center")

        # ── Logo: canvas-drawn "SM" monogram in a circle ──────────────────────
        logo_size = 90
        logo_canvas = tk.Canvas(col, width=logo_size, height=logo_size,
                                bg=BG, highlightthickness=0)
        logo_canvas.pack(pady=(0, 6))

        # Outer ring
        pad = 4
        logo_canvas.create_oval(pad, pad, logo_size - pad, logo_size - pad,
                                 fill=ACCENT, outline="")
        # Inner slightly darker circle for depth
        inner_pad = 6
        logo_canvas.create_oval(inner_pad, inner_pad,
                                 logo_size - inner_pad, logo_size - inner_pad,
                                 fill="#4F46E5", outline="")
        # "SM" letters
        cx, cy = logo_size // 2, logo_size // 2
        logo_canvas.create_text(cx, cy, text="SM",
                                 font=("Segoe UI", 26, "bold"),
                                 fill="white", anchor="center")

        # Subtle glow ring
        logo_canvas.create_oval(1, 1, logo_size - 1, logo_size - 1,
                                 fill="", outline=ACCENT_HV, width=1.5)

        # App name + tagline
        tk.Label(col, text="SecureMsg", font=("Segoe UI", 28, "bold"),
                 bg=BG, fg=FG).pack(pady=(8, 0))
        tk.Label(col, text="Your messages. Encrypted. Always.",
                 font=("Segoe UI", 11), bg=BG, fg=FG_MID).pack(pady=(4, 32))

        # CTA row
        row = tk.Frame(col, bg=BG)
        row.pack()
        _btn(row, "Create account", lambda: app._show_page(1),
             color=ACCENT, width=16).pack(side="left", padx=6)
        _btn(row, "Sign in", lambda: app._show_page(2),
             color=PANEL2, fg=FG_MID, width=14).pack(side="left", padx=6)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — Register
# ══════════════════════════════════════════════════════════════════════════════
class RegisterPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app

        card = tk.Frame(self, bg=PANEL, padx=44, pady=40,
                        highlightthickness=1, highlightbackground=BORDER)
        card.place(relx=0.5, rely=0.5, anchor="center")

        # Header
        tk.Label(card, text="Create account", font=FONT_H1,
                 bg=PANEL, fg=FG).pack(anchor="w")
        tk.Label(card, text="Join SecureMsg — your messages stay private",
                 font=FONT_SM, bg=PANEL, fg=FG_MID).pack(anchor="w", pady=(2, 20))

        self.e_user = _input_group(card, "Username")
        self.e_pass = _input_group(card, "Password", show="•")
        self.e_conf = _input_group(card, "Confirm password", show="•")

        self.lbl_msg = tk.Label(card, text="", font=FONT_SM,
                                bg=PANEL, fg=DANGER)
        self.lbl_msg.pack(anchor="w", pady=(8, 0))

        _btn(card, "Register", self._register, color=ACCENT, width=28).pack(
            fill="x", pady=(14, 4))

        _divider(card)

        _ghost_btn(card, "← Back to home", lambda: app._show_page(0),
                   fg=FG_DIM, width=28).pack(fill="x")

    def _register(self):
        u, p, c = self.e_user.get().strip(), self.e_pass.get(), self.e_conf.get()
        if p != c:
            self.lbl_msg.config(text="⚠  Passwords do not match.")
            return
        ok, msg = auth.register_user(u, p)
        if ok:
            messagebox.showinfo("Account created", msg + "\n\nYou can now sign in.")
            self.app._show_page(2)
        else:
            self.lbl_msg.config(text=f"⚠  {msg}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — Login
# ══════════════════════════════════════════════════════════════════════════════
class LoginPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app

        card = tk.Frame(self, bg=PANEL, padx=44, pady=40,
                        highlightthickness=1, highlightbackground=BORDER)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text="Sign in", font=FONT_H1,
                 bg=PANEL, fg=FG).pack(anchor="w")
        tk.Label(card, text="Welcome back — your keys are waiting",
                 font=FONT_SM, bg=PANEL, fg=FG_MID).pack(anchor="w", pady=(2, 20))

        self.e_user = _input_group(card, "Username")
        self.e_pass = _input_group(card, "Password", show="•")
        self.e_pass.bind("<Return>", lambda e: self._login())

        self.lbl_msg = tk.Label(card, text="", font=FONT_SM,
                                bg=PANEL, fg=DANGER)
        self.lbl_msg.pack(anchor="w", pady=(8, 0))

        _btn(card, "Sign in", self._login, color=ACCENT, width=28).pack(
            fill="x", pady=(14, 4))

        _divider(card)

        row = tk.Frame(card, bg=PANEL)
        row.pack(fill="x")
        tk.Label(row, text="No account?", font=FONT_SM,
                 bg=PANEL, fg=FG_DIM).pack(side="left")
        tk.Button(row, text=" Register here", font=FONT_SM,
                  bg=PANEL, fg=ACCENT, relief="flat", cursor="hand2",
                  command=lambda: app._show_page(1)).pack(side="left")

        _ghost_btn(card, "← Back", lambda: app._show_page(0),
                   fg=FG_DIM, width=28).pack(fill="x", pady=(4, 0))

    def _login(self):
        u, p = self.e_user.get().strip(), self.e_pass.get()
        ok, tok = auth.login_user(u, p)
        if ok:
            session["token"] = tok
            self.app.on_login_success(u)
        else:
            self.lbl_msg.config(text=f"⚠  {tok}")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — Messaging
# ══════════════════════════════════════════════════════════════════════════════
class MessagingPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        # ── Sidebar ────────────────────────────────────────────────────────────
        sidebar = tk.Frame(self, bg=PANEL, width=200)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Sidebar header
        sh = tk.Frame(sidebar, bg=PANEL, padx=14, pady=14)
        sh.pack(fill="x")
        tk.Label(sh, text="Conversations", font=("Segoe UI", 10, "bold"),
                 bg=PANEL, fg=FG_MID).pack(anchor="w")

        # Contact list
        list_frame = tk.Frame(sidebar, bg=PANEL)
        list_frame.pack(fill="both", expand=True, padx=4)

        self.contact_list = tk.Listbox(
            list_frame, bg=PANEL, fg=FG, font=FONT_B,
            selectbackground=PANEL2, selectforeground=ACCENT,
            relief="flat", activestyle="none",
            highlightthickness=0, borderwidth=0,
            cursor="hand2")
        self.contact_list.pack(fill="both", expand=True)
        self.contact_list.bind("<<ListboxSelect>>", self._on_select_contact)

        # Bottom refresh
        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill="x")
        ref_bar = tk.Frame(sidebar, bg=PANEL, pady=8)
        ref_bar.pack(fill="x")
        tk.Button(ref_bar, text="↻  Refresh contacts", font=FONT_XS,
                  bg=PANEL, fg=FG_DIM, relief="flat", cursor="hand2",
                  activebackground=PANEL2, activeforeground=ACCENT,
                  command=self._refresh_contacts).pack(padx=12)

        # ── Thin divider ───────────────────────────────────────────────────────
        tk.Frame(self, bg=BORDER, width=1).pack(side="left", fill="y")

        # ── Chat area ─────────────────────────────────────────────────────────
        chat = tk.Frame(self, bg=BG)
        chat.pack(side="right", fill="both", expand=True)

        # Chat header
        self.chat_header = tk.Frame(chat, bg=BG2, height=50)
        self.chat_header.pack(fill="x")
        self.chat_header.pack_propagate(False)

        self.lbl_peer = tk.Label(self.chat_header, text="Select a conversation",
                                 font=("Segoe UI", 11, "bold"),
                                 bg=BG2, fg=FG_MID)
        self.lbl_peer.pack(side="left", padx=16)

        self.lbl_enc = tk.Label(self.chat_header, text="",
                                font=FONT_XS, bg=BG2, fg=ACCENT2)
        self.lbl_enc.pack(side="left")

        # Messages area
        self.chat_box = scrolledtext.ScrolledText(
            chat, font=MONO_ALT, bg=BG, fg=FG,
            relief="flat", state="disabled", wrap="word",
            pady=12, padx=16,
            insertbackground=ACCENT,
            highlightthickness=0)
        self.chat_box.pack(fill="both", expand=True)

        # Message tags
        self.chat_box.tag_config("me",    foreground=ACCENT)
        self.chat_box.tag_config("peer",  foreground=ACCENT2)
        self.chat_box.tag_config("ts",    foreground=FG_DIM)
        self.chat_box.tag_config("err",   foreground=DANGER)
        self.chat_box.tag_config("label", foreground=FG_DIM,
                                          font=("Segoe UI", 8))

        # Input bar
        tk.Frame(chat, bg=BORDER, height=1).pack(fill="x")
        bar = tk.Frame(chat, bg=BG2, pady=10, padx=14)
        bar.pack(fill="x")

        self.e_msg = tk.Entry(bar, font=FONT_B, bg=ENTRY_BG, fg=FG,
                              insertbackground=ACCENT, relief="flat",
                              highlightthickness=1, highlightbackground=BORDER,
                              highlightcolor=ACCENT)
        self.e_msg.pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 10))
        self.e_msg.bind("<Return>", lambda e: self._send())

        _btn(bar, "Send  🔒", self._send, color=ACCENT, width=10, pad=8).pack(side="right")

    def on_show(self):
        self._refresh_contacts()

    def _refresh_contacts(self):
        self.contact_list.delete(0, "end")
        for u in auth.get_all_users():
            if u != session["username"]:
                self.contact_list.insert("end", f"  {u}")

    def _on_select_contact(self, _event):
        sel = self.contact_list.curselection()
        if not sel:
            return
        session["peer"] = self.contact_list.get(sel[0]).strip()
        self.lbl_peer.config(text=f"  {session['peer']}", fg=FG)
        self.lbl_enc.config(text="  🔐 end-to-end encrypted")
        self._load_chat()

    def _load_chat(self):
        me, peer = session["username"], session["peer"]
        if not me or not peer:
            return

        key = encryption.get_shared_key(me, peer) or \
              encryption.generate_shared_key(me, peer)
        convo = msg_store.get_conversation(me, peer)

        self.chat_box.config(state="normal")
        self.chat_box.delete("1.0", "end")

        for m in convo:
            sender = m["sender"]
            ts = time.strftime("%H:%M", time.localtime(m["timestamp"]))
            ok, text = encryption.decrypt_message(m["payload"], key)

            if ok:
                is_me = sender == me
                align_label = "You" if is_me else sender
                tag = "me" if is_me else "peer"
                self.chat_box.insert("end", f"{align_label}  ", "label")
                self.chat_box.insert("end", f"{text}\n", tag)
                self.chat_box.insert("end", f"  {ts}\n\n", "ts")
            else:
                self.chat_box.insert("end", f"⚠  {text}\n\n", "err")

        self.chat_box.config(state="disabled")
        self.chat_box.see("end")

    def _send(self):
        me, peer = session["username"], session["peer"]
        text = self.e_msg.get().strip()
        if not me or not peer or not text:
            return

        if not auth.is_session_valid(me, session["token"]):
            messagebox.showerror("Session expired", "Please sign in again.")
            self.app._show_page(2)
            return

        key = encryption.get_shared_key(me, peer) or \
              encryption.generate_shared_key(me, peer)
        payload = encryption.encrypt_message(text, key)
        msg_store.store_message(me, peer, payload)
        self.e_msg.delete(0, "end")
        self._load_chat()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — Attack Simulations
# ══════════════════════════════════════════════════════════════════════════════
class AttacksPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        # Page header
        hdr = tk.Frame(self, bg=BG2, height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="Attack Simulations",
                 font=("Segoe UI", 14, "bold"), bg=BG2, fg=FG).pack(
            side="left", padx=20, pady=16)
        tk.Label(hdr, text="Demonstrate & detect real-world threats",
                 font=FONT_SM, bg=BG2, fg=FG_MID).pack(side="left", padx=4)

        # Cards row
        body = tk.Frame(self, bg=BG, padx=20, pady=20)
        body.pack(fill="both", expand=True)

        cards_row = tk.Frame(body, bg=BG)
        cards_row.pack(fill="x", pady=(0, 20))

        self._mitm_card(cards_row)
        self._replay_card(cards_row)
        self._bf_card(cards_row)

        # Results section
        tk.Label(body, text="Simulation output", font=("Segoe UI", 9, "bold"),
                 bg=BG, fg=FG_MID).pack(anchor="w", pady=(0, 4))

        self.out = scrolledtext.ScrolledText(
            body, font=MONO_ALT, bg=PANEL, fg=ACCENT2,
            relief="flat", height=11, state="disabled",
            highlightthickness=1, highlightbackground=BORDER,
            padx=12, pady=10)
        self.out.pack(fill="both", expand=True)

    def _attack_card(self, parent, icon, title, desc, btn_text, cmd, accent):
        card = tk.Frame(parent, bg=PANEL, padx=18, pady=16,
                        highlightthickness=1, highlightbackground=BORDER)
        card.pack(side="left", fill="both", expand=True, padx=(0, 10))

        top = tk.Frame(card, bg=PANEL)
        top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text=icon, font=("Segoe UI", 18),
                 bg=PANEL, fg=accent).pack(side="left")
        tk.Label(top, text=f"  {title}", font=("Segoe UI", 11, "bold"),
                 bg=PANEL, fg=FG).pack(side="left")

        tk.Label(card, text=desc, font=FONT_SM, bg=PANEL, fg=FG_MID,
                 wraplength=190, justify="left").pack(anchor="w", pady=(0, 14))

        _btn(card, btn_text, cmd, color=accent, width=16, pad=6).pack(anchor="w")
        return card

    def _mitm_card(self, p):
        self._attack_card(p, "🕵", "Man-in-the-Middle",
                          "Intercept & tamper with ciphertext.\nHMAC integrity check should catch it.",
                          "Run MitM demo", self._run_mitm, WARN)

    def _replay_card(self, p):
        self._attack_card(p, "🔁", "Replay Attack",
                          "Re-send a captured message.\nMessage IDs block re-use.",
                          "Run replay demo", self._run_replay, ACCENT)

    def _bf_card(self, parent):
        card = tk.Frame(parent, bg=PANEL, padx=18, pady=16,
                        highlightthickness=1, highlightbackground=BORDER)
        card.pack(side="left", fill="both", expand=True)

        top = tk.Frame(card, bg=PANEL)
        top.pack(fill="x", pady=(0, 8))
        tk.Label(top, text="🔑", font=("Segoe UI", 18),
                 bg=PANEL, fg=DANGER).pack(side="left")
        tk.Label(top, text="  Brute Force", font=("Segoe UI", 11, "bold"),
                 bg=PANEL, fg=FG).pack(side="left")

        tk.Label(card, text="Try common passwords against a user.\nTests real-world password strength.",
                 font=FONT_SM, bg=PANEL, fg=FG_MID, wraplength=190,
                 justify="left").pack(anchor="w", pady=(0, 8))

        tk.Label(card, text="Target username", font=FONT_XS,
                 bg=PANEL, fg=FG_DIM).pack(anchor="w")
        self.bf_user = _entry(card, width=20, bg=ENTRY_BG)
        self.bf_user.pack(anchor="w", pady=(2, 6), ipady=5)

        tk.Label(card, text="Weak password (optional)", font=FONT_XS,
                 bg=PANEL, fg=FG_DIM).pack(anchor="w")
        self.bf_weak = _entry(card, width=20, bg=ENTRY_BG)
        self.bf_weak.pack(anchor="w", pady=(2, 10), ipady=5)

        _btn(card, "Run brute force", self._run_bf,
             color=DANGER, width=16, pad=6).pack(anchor="w")

    def _show(self, result: dict):
        self.out.config(state="normal")
        self.out.delete("1.0", "end")
        self.out.insert("end", json.dumps(result, indent=2))
        self.out.config(state="disabled")

    def _run_mitm(self):
        me, peer = session["username"], session["peer"]
        convo = msg_store.get_conversation(me, peer) if me and peer else []
        if not convo:
            key = encryption.generate_shared_key("demo_a", "demo_b")
            payload = encryption.encrypt_message("Hello, this is a test message!", key)
        else:
            key = encryption.get_shared_key(me, peer)
            payload = convo[-1]["payload"]
        self._show(attacks.run_mitm_demo(payload, key))

    def _run_replay(self):
        me, peer = session["username"], session["peer"]
        convo = msg_store.get_conversation(me, peer) if me and peer else []
        if not convo:
            self._show({"attack": "Replay Attack",
                        "info": "No messages found. Send a message first."})
            return
        self._show(attacks.run_replay_demo(convo[-1]["id"]))

    def _run_bf(self):
        username = self.bf_user.get().strip()
        weak_pwd = self.bf_weak.get().strip() or None
        if not username:
            messagebox.showwarning("Input required", "Enter a username to target.")
            return
        self._show(attacks.run_brute_force_demo(username, weak_pwd))


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 5 — Security Logs
# ══════════════════════════════════════════════════════════════════════════════
class LogsPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=BG2, height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="Security Logs", font=("Segoe UI", 14, "bold"),
                 bg=BG2, fg=FG).pack(side="left", padx=20, pady=16)

        # Toolbar
        bar = tk.Frame(self, bg=BG, padx=20, pady=10)
        bar.pack(fill="x")
        _btn(bar, "↻  Refresh", self.on_show, color=PANEL2, fg=FG_MID,
             width=12, pad=5).pack(side="left", padx=(0, 8))
        _btn(bar, "🗑  Clear logs", self._clear, color=DANGER, fg="white",
             width=12, pad=5).pack(side="left")

        # Log area
        self.log_box = scrolledtext.ScrolledText(
            self, font=MONO_ALT, bg=PANEL, fg=FG,
            relief="flat", state="disabled", wrap="word",
            padx=16, pady=12,
            highlightthickness=1, highlightbackground=BORDER)
        self.log_box.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        # Color tags
        self.log_box.tag_config("auth",    foreground=ACCENT2,
                                            font=(MONO_ALT[0], MONO_ALT[1], "bold"))
        self.log_box.tag_config("encrypt", foreground=ACCENT)
        self.log_box.tag_config("decrypt", foreground=INFO)
        self.log_box.tag_config("fail",    foreground=DANGER)
        self.log_box.tag_config("attack",  foreground=WARN,
                                            font=(MONO_ALT[0], MONO_ALT[1], "bold"))
        self.log_box.tag_config("key",     foreground="#A78BFA")   # violet
        self.log_box.tag_config("default", foreground=FG_MID)

    def on_show(self):
        lines = read_logs(200)
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", "end")
        for line in lines:
            if "[AUTH]" in line:
                tag = "auth"
            elif "FAIL" in line or "failed" in line.lower():
                tag = "fail"
            elif "[ATTACK]" in line:
                tag = "attack"
            elif "[KEY]" in line:
                tag = "key"
            elif "[ENCRYPT]" in line:
                tag = "encrypt"
            elif "[DECRYPT]" in line:
                tag = "decrypt"
            else:
                tag = "default"
            self.log_box.insert("end", line + "\n", tag)
        self.log_box.config(state="disabled")
        self.log_box.see("end")

    def _clear(self):
        if messagebox.askyesno("Clear logs", "This will permanently delete all log entries. Continue?"):
            import os
            if os.path.exists("security.log"):
                os.remove("security.log")
            self.on_show()


# ── Entry point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.mainloop()