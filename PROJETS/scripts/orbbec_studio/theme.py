"""Palette claire, boutons sémantiques, styles ttk et fabriques de widgets."""
import tkinter as tk
from tkinter import ttk

# Palette claire (flat, inspirée de Google)
C_BG_MAIN = "#f8f9fa"
C_BG_CARD = "#ffffff"
C_BG_SUBCARD = "#f8f9fa"
C_BG_INPUT = "#f1f3f4"
C_BORDER = "#dadce0"
C_TEXT = "#202124"
C_TEXT_DIM = "#5f6368"
C_TEXT_MUTED = "#80868b"
C_ACCENT = "#1a73e8"
C_OK = "#1e8e3e"
C_WARN = "#b06000"           # ambre foncé : lisible en texte sur fond clair
C_ERR = "#d93025"
C_DISABLED = "#9aa0a6"
C_CONSOLE_BG = "#202124"
C_CONSOLE_FG = "#e8eaed"
# Boutons : bleu = action, vert = résultats, rouge = arrêter/supprimer, gris = secondaire.
# Un bouton inactif est toujours gris.
BTN_BLUE = C_ACCENT
BTN_BLUE_HOVER = "#1765cc"
BTN_GREEN = C_OK
BTN_GREEN_HOVER = "#187a34"
BTN_GREY = C_BG_INPUT
BTN_GREY_HOVER = "#e2e5e9"
BTN_RED = C_ERR
BTN_RED_HOVER = "#b3261e"


class StudioButton(tk.Button):
    """Bouton plat moderne avec couleur sémantique et effet de survol."""

    def __init__(self, parent, text: str, command=None, color: str = BTN_GREY, hover: str | None = None, **kwargs):
        if hover is None:
            hover = {
                BTN_BLUE: BTN_BLUE_HOVER,
                BTN_GREEN: BTN_GREEN_HOVER,
                BTN_GREY: BTN_GREY_HOVER,
                BTN_RED: BTN_RED_HOVER,
            }.get(color, BTN_GREY_HOVER)

        self._bg_normal = color
        self._bg_hover = hover

        defaults = dict(
            text=text,
            command=command,
            bg=color,
            fg=C_TEXT if color == BTN_GREY else "#ffffff",
            activebackground=hover,
            activeforeground=C_TEXT if color == BTN_GREY else "#ffffff",
            disabledforeground=C_DISABLED,
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=6,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
        )
        defaults.update(kwargs)
        super().__init__(parent, **defaults)

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self._paint()

    def configure(self, cnf=None, **kwargs):
        result = super().configure(cnf, **kwargs)
        if "state" in kwargs or (isinstance(cnf, dict) and "state" in cnf):
            self._paint()
        return result

    config = configure

    def _paint(self):
        off = str(self["state"]) == "disabled"
        super().configure(bg=C_BG_INPUT if off else self._bg_normal, cursor="arrow" if off else "hand2")

    def _on_enter(self, _event):
        if str(self["state"]) != "disabled":
            self.configure(bg=self._bg_hover)

    def _on_leave(self, _event):
        if str(self["state"]) != "disabled":
            self.configure(bg=self._bg_normal)



def setup_styles(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure("TNotebook", background=C_BG_MAIN, borderwidth=0, tabmargins=[6, 6, 6, 0],
                    bordercolor=C_BORDER, lightcolor=C_BG_MAIN, darkcolor=C_BG_MAIN)
    style.configure("TScrollbar", background=C_BORDER, troughcolor=C_BG_INPUT, bordercolor=C_BG_INPUT,
                    lightcolor=C_BORDER, darkcolor=C_BORDER, arrowcolor=C_TEXT_DIM)
    style.configure("Studio.Horizontal.TProgressbar", background=C_ACCENT, troughcolor=C_BG_INPUT,
                    bordercolor=C_BG_INPUT, lightcolor=C_ACCENT, darkcolor=C_ACCENT, thickness=4)
    style.configure(
        "TNotebook.Tab",
        background=C_BG_MAIN,
        foreground=C_TEXT_DIM,
        padding=[14, 8],
        font=("Segoe UI", 9, "bold"),
        borderwidth=2,
        bordercolor=C_BG_CARD,
        lightcolor=C_BG_CARD,
        darkcolor=C_BG_CARD,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", C_BG_CARD), ("active", C_BG_INPUT)],
        foreground=[("selected", C_ACCENT), ("active", C_TEXT)],
        lightcolor=[("selected", BTN_BLUE)],     # liseré d'accent en haut de l'onglet actif
        padding=[("selected", (14, 8))],         # clam impose sinon [4, 4, 4, 2]
        expand=[("selected", (0, 0, 0, 0))],     # clam impose sinon [2, 2, 2, 0]
    )

    style.configure(
        "TCombobox",
        fieldbackground=C_BG_INPUT,
        background=C_BG_INPUT,
        foreground=C_TEXT,
        arrowcolor=C_TEXT,
        borderwidth=1,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", C_BG_INPUT)],
        foreground=[("readonly", C_TEXT)],
    )

    style.configure(
        "Treeview",
        background=C_BG_SUBCARD,
        foreground=C_TEXT,
        fieldbackground=C_BG_SUBCARD,
        rowheight=26,
        borderwidth=0,
        font=("Segoe UI", 9),
    )
    style.configure(
        "Treeview.Heading",
        background=C_BG_INPUT,
        foreground=C_TEXT,
        font=("Segoe UI", 9, "bold"),
        relief=tk.FLAT,
    )
    style.map("Treeview", background=[("selected", BTN_BLUE)], foreground=[("selected", "#ffffff")])

# --------------------------------------------------------------------------
# EN-TÊTE & CONSOLE DOCKÉE


def make_card(parent, title: str, subtitle: str = "", fill=tk.X, expand=False, side=tk.TOP, padx=0, pady=6):
    outer = tk.Frame(parent, bg=C_BG_CARD, highlightbackground=C_BORDER, highlightthickness=1, padx=14, pady=10)
    outer.pack(side=side, fill=fill, expand=expand, padx=padx, pady=pady)
    hdr = tk.Frame(outer, bg=C_BG_CARD)
    hdr.pack(fill=tk.X, pady=(0, 6))
    tk.Label(hdr, text=title, bg=C_BG_CARD, fg=C_TEXT, font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)
    if subtitle:
        tk.Label(hdr, text=subtitle, bg=C_BG_CARD, fg=C_ACCENT, font=("Consolas", 8, "bold")).pack(side=tk.RIGHT)
    return outer


def make_label(parent, text: str, dim: bool = False, **kw):
    return tk.Label(parent, text=text, bg=kw.pop("bg", C_BG_CARD), fg=C_TEXT_DIM if dim else C_TEXT,
                    font=kw.pop("font", ("Segoe UI", 9)), **kw)


def make_entry(parent, var, width=10):
    return tk.Entry(parent, textvariable=var, width=width, bg=C_BG_INPUT, fg=C_TEXT,
                    insertbackground=C_TEXT, relief=tk.FLAT,
                    highlightthickness=1, highlightbackground=C_BORDER, highlightcolor=C_ACCENT, font=("Consolas", 9))


def make_check(parent, text: str, var, command=None, bg=C_BG_CARD):
    return tk.Checkbutton(parent, text=text, variable=var, command=command, bg=bg, fg=C_TEXT,
                          selectcolor=C_BG_CARD, activebackground=bg, activeforeground=C_TEXT,
                          font=("Segoe UI", 9), cursor="hand2")


def make_radio(parent, text: str, var, value, command=None, bg=C_BG_CARD):
    return tk.Radiobutton(parent, text=text, variable=var, value=value, command=command, bg=bg, fg=C_TEXT,
                          selectcolor=C_BG_CARD, activebackground=bg, activeforeground=C_TEXT,
                          font=("Segoe UI", 9), cursor="hand2")


def make_row(parent, pady=(2, 6)):
    row = tk.Frame(parent, bg=C_BG_CARD)
    row.pack(fill=tk.X, pady=pady)
    return row


def labeled_entry(row, text: str, var, width=8, gap=14):
    """Étiquette + champ de saisie sur une ligne."""
    make_label(row, text).pack(side=tk.LEFT)
    make_entry(row, var, width).pack(side=tk.LEFT, padx=(4, gap))
