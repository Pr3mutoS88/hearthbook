"""Erscheinungsbild: Schrift, Farbpalette, ttk-Styles und wiederverwendbare Bausteine (Karte, Seitenkopf, Tabelle)."""
import json
import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont
from .config import UI_PREFS_PATH, PREFERRED_FONTS, PALETTES


class ThemeMixin:
    def pick_font(self):
        """Choose a modern UI font that is actually installed and apply it to Tk's named fonts."""
        try:
            # Case-insensitive: some Tk builds report family names in lower case ("inter").
            installed = {name.casefold(): name for name in tkfont.families(self.root)}
        except tk.TclError:
            installed = {}
        default = tkfont.nametofont("TkDefaultFont")
        family = next((installed[name.casefold()] for name in PREFERRED_FONTS if name.casefold() in installed),
                      default.actual("family"))
        # Dialogs, message boxes and combobox lists use the named fonts.
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont", "TkCaptionFont"):
            try:
                tkfont.nametofont(name).configure(family=family, size=10)
            except tk.TclError:
                pass
        return family

    @staticmethod
    def load_ui_prefs():
        try:
            data = json.loads(UI_PREFS_PATH.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def save_ui_prefs(self, **changes):
        prefs = self.load_ui_prefs()
        prefs.update(changes)
        try:
            UI_PREFS_PATH.write_text(json.dumps(prefs, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass  # A missing preference file must never block the app.

    def apply_theme(self):
        """Style Tk's native Clam widgets from the design tokens.

        Only colours, fonts and spacing are changed. No ttk elements or widget
        layouts are created (except hiding the page tabs), because custom
        elements proved fragile across Tk builds in earlier versions.
        """
        c = dict(PALETTES["dark" if self.dark else "light"])
        self.colors = c
        f = self.font_family
        st = self.style
        bg, surface, alt, line = c["bg"], c["surface"], c["surface_alt"], c["line"]
        fg, muted, accent, side = c["fg"], c["muted"], c["accent"], c["sidebar"]
        self.root.configure(bg=bg)
        st.configure(".", background=bg, foreground=fg, font=(f, 10), borderwidth=0,
                     focusthickness=0, focuscolor=bg, troughcolor=bg,
                     selectbackground=c["accent_soft"], selectforeground=fg)

        # Surfaces
        st.configure("TFrame", background=bg)
        st.configure("Sidebar.TFrame", background=side)
        st.configure("CardBorder.TFrame", background=line)
        st.configure("Card.TFrame", background=surface)
        st.configure("Divider.TFrame", background=line)
        st.configure("NavMark.TFrame", background=side)
        st.configure("NavMarkActive.TFrame", background=accent)

        # Text
        st.configure("TLabel", background=bg, foreground=fg)
        st.configure("PageTitle.TLabel", background=bg, foreground=fg, font=(f, 20, "bold"))
        st.configure("PageSub.TLabel", background=bg, foreground=muted, font=(f, 10))
        st.configure("Footer.TLabel", background=bg, foreground=muted, font=(f, 9))
        st.configure("Card.TLabel", background=surface, foreground=fg)
        st.configure("CardTitle.TLabel", background=surface, foreground=fg, font=(f, 11, "bold"))
        st.configure("CardMuted.TLabel", background=surface, foreground=muted)
        st.configure("CardSmall.TLabel", background=surface, foreground=muted, font=(f, 9))
        st.configure("Eyebrow.TLabel", background=surface, foreground=muted, font=(f, 8, "bold"))
        st.configure("CardValue.TLabel", background=surface, foreground=fg, font=(f, 10, "bold"))
        st.configure("CardValuePos.TLabel", background=surface, foreground=c["green"], font=(f, 10, "bold"))
        st.configure("CardValueNeg.TLabel", background=surface, foreground=c["red"], font=(f, 10, "bold"))
        st.configure("KpiValue.TLabel", background=surface, foreground=fg, font=(f, 19, "bold"))
        st.configure("KpiPos.TLabel", background=surface, foreground=c["green"], font=(f, 19, "bold"))
        st.configure("KpiNeg.TLabel", background=surface, foreground=c["red"], font=(f, 19, "bold"))
        st.configure("Delta.TLabel", background=surface, foreground=muted, font=(f, 9))
        st.configure("DeltaPos.TLabel", background=surface, foreground=c["green"], font=(f, 9, "bold"))
        st.configure("DeltaNeg.TLabel", background=surface, foreground=c["red"], font=(f, 9, "bold"))
        st.configure("Pill.TLabel", background=c["accent_soft"], foreground=c["accent_text"],
                     font=(f, 10, "bold"), padding=(12, 6))
        for name, tone in (("Pos", "green"), ("Neg", "red"), ("Neutral", "amber")):
            st.configure(f"Banner{name}.TLabel", background=c[f"{tone}_soft"], foreground=c[tone],
                         font=(f, 10, "bold"), padding=(12, 10))
        st.configure("Status.TLabel", background=surface, foreground=muted, font=(f, 9))
        st.configure("StatusOk.TLabel", background=surface, foreground=c["green"], font=(f, 9, "bold"))
        st.configure("Brand.TLabel", background=side, foreground=fg, font=(f, 13, "bold"))
        st.configure("Side.TLabel", background=side, foreground=fg)
        st.configure("SideMuted.TLabel", background=side, foreground=muted, font=(f, 9))
        st.configure("SideLink.TLabel", background=side, foreground=c["accent_text"] if self.dark else accent,
                     font=(f, 9, "underline"))
        st.configure("SideEyebrow.TLabel", background=side, foreground=muted, font=(f, 8, "bold"))

        # Buttons
        # "raised" with light/dark set to the fill colour draws a clean 1px outline in Clam.
        st.configure("TButton", background=surface, foreground=fg, padding=(14, 7),
                     relief="raised", borderwidth=1, bordercolor=c["line_strong"],
                     lightcolor=surface, darkcolor=surface, focuscolor=surface)
        st.map("TButton",
               background=[("pressed", c["nav_hover"]), ("active", c["nav_hover"])],
               lightcolor=[("pressed", c["nav_hover"]), ("active", c["nav_hover"])],
               darkcolor=[("pressed", c["nav_hover"]), ("active", c["nav_hover"])],
               bordercolor=[("focus", accent)],
               relief=[("pressed", "raised")],
               foreground=[("disabled", muted)])
        st.configure("Accent.TButton", background=accent, foreground=c["on_accent"],
                     bordercolor=accent, lightcolor=accent, darkcolor=accent,
                     focuscolor=accent, font=(f, 10, "bold"))
        st.map("Accent.TButton",
               background=[("pressed", c["accent_hover"]), ("active", c["accent_hover"])],
               lightcolor=[("pressed", c["accent_hover"]), ("active", c["accent_hover"])],
               darkcolor=[("pressed", c["accent_hover"]), ("active", c["accent_hover"])],
               bordercolor=[("pressed", c["accent_hover"]), ("active", c["accent_hover"])],
               foreground=[("active", c["on_accent"]), ("pressed", c["on_accent"])])
        st.configure("Danger.TButton", foreground=c["red"])
        st.map("Danger.TButton",
               background=[("pressed", c["red_soft"]), ("active", c["red_soft"])],
               lightcolor=[("pressed", c["red_soft"]), ("active", c["red_soft"])],
               darkcolor=[("pressed", c["red_soft"]), ("active", c["red_soft"])],
               foreground=[("active", c["red"])])
        st.configure("Step.TButton", padding=(10, 7), font=(f, 11, "bold"))
        st.configure("Nav.TButton", background=side, foreground=muted, bordercolor=side,
                     lightcolor=side, darkcolor=side, focuscolor=side,
                     anchor="w", padding=(12, 9), font=(f, 10))
        st.map("Nav.TButton",
               background=[("active", c["nav_hover"])], foreground=[("active", fg)],
               lightcolor=[("active", c["nav_hover"])], darkcolor=[("active", c["nav_hover"])],
               bordercolor=[("active", c["nav_hover"])])
        st.configure("NavActive.TButton", background=c["accent_soft"], foreground=c["accent_text"],
                     bordercolor=c["accent_soft"], lightcolor=c["accent_soft"],
                     darkcolor=c["accent_soft"], focuscolor=c["accent_soft"],
                     anchor="w", padding=(12, 9), font=(f, 10, "bold"))
        st.map("NavActive.TButton",
               background=[("active", c["accent_soft"])], foreground=[("active", c["accent_text"])],
               lightcolor=[("active", c["accent_soft"])], darkcolor=[("active", c["accent_soft"])],
               bordercolor=[("active", c["accent_soft"])])
        # Segmented control (language switch) in the sidebar.
        st.configure("Seg.TButton", background=side, foreground=muted, lightcolor=side, darkcolor=side,
                     focuscolor=side, padding=(6, 6), anchor="center", font=(f, 9))
        st.configure("SegActive.TButton", background=c["accent_soft"], foreground=c["accent_text"],
                     bordercolor=c["accent_soft"], lightcolor=c["accent_soft"], darkcolor=c["accent_soft"],
                     focuscolor=c["accent_soft"], padding=(6, 6), anchor="center", font=(f, 9, "bold"))
        st.map("SegActive.TButton",
               background=[("active", c["accent_soft"])], foreground=[("active", c["accent_text"])],
               lightcolor=[("active", c["accent_soft"])], darkcolor=[("active", c["accent_soft"])],
               bordercolor=[("active", c["accent_soft"])])
        st.configure("Side.TButton", background=side, lightcolor=side, darkcolor=side,
                     focuscolor=side, padding=(12, 7))

        # Inputs: thin border that turns into the accent colour while focused.
        st.configure("TEntry", fieldbackground=c["field"], foreground=fg, insertcolor=fg,
                     padding=(10, 7), bordercolor=c["line_strong"], lightcolor=c["field"],
                     darkcolor=c["field"], borderwidth=1, relief="flat")
        st.map("TEntry",
               bordercolor=[("focus", accent)], lightcolor=[("focus", accent)],
               fieldbackground=[("readonly", alt), ("disabled", alt)],
               foreground=[("disabled", muted)])
        st.configure("TCombobox", fieldbackground=c["field"], background=c["field"],
                     foreground=fg, arrowcolor=muted, padding=(10, 6), bordercolor=c["line_strong"],
                     lightcolor=c["field"], darkcolor=c["field"], borderwidth=1, relief="flat",
                     insertcolor=fg)
        st.map("TCombobox",
               fieldbackground=[("readonly", c["field"]), ("focus", c["field"])],
               background=[("active", c["nav_hover"]), ("readonly", c["field"])],
               bordercolor=[("focus", accent)], lightcolor=[("focus", accent)],
               foreground=[("readonly", fg)], arrowcolor=[("active", fg)],
               selectbackground=[("readonly", c["field"])], selectforeground=[("readonly", fg)])
        self.root.option_add("*TCombobox*Listbox.background", surface)
        self.root.option_add("*TCombobox*Listbox.foreground", fg)
        self.root.option_add("*TCombobox*Listbox.selectBackground", c["accent_soft"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", c["accent_text"])
        self.root.option_add("*TCombobox*Listbox.font", (f, 10))
        self.root.option_add("*TCombobox*Listbox.borderWidth", 0)

        # Tables
        st.configure("Treeview", background=surface, fieldbackground=surface, foreground=fg,
                     rowheight=self.row_height(), borderwidth=0, relief="flat", font=(f, 10),
                     bordercolor=surface, lightcolor=surface, darkcolor=surface)
        # Only map "selected": a broader default map hides tag colours on Tk 8.6.9.
        st.map("Treeview", background=[("selected", c["accent_soft"])],
               foreground=[("selected", c["accent_text"])])
        st.configure("Treeview.Heading", background=alt, foreground=muted,
                     font=(f, 9, "bold"), padding=(10, 8), relief="flat", borderwidth=0,
                     bordercolor=line, lightcolor=alt, darkcolor=alt)
        st.map("Treeview.Heading", background=[("active", c["nav_hover"])],
               lightcolor=[("active", c["nav_hover"])], darkcolor=[("active", c["nav_hover"])])
        for orient in ("Vertical", "Horizontal"):
            st.configure(f"{orient}.TScrollbar", troughcolor=surface, background=line,
                         bordercolor=surface, lightcolor=line, darkcolor=line,
                         arrowcolor=muted, relief="flat", gripcount=0, arrowsize=11)
            st.map(f"{orient}.TScrollbar", background=[("active", muted)])

        # Misc
        for widget in ("TCheckbutton", "TRadiobutton"):
            st.configure(widget, background=bg, foreground=fg, focuscolor=bg, padding=(2, 3),
                         indicatorbackground=c["field"], indicatorforeground=accent)
            st.map(widget, background=[("active", bg)], foreground=[("disabled", muted)])
        st.configure("Card.TCheckbutton", background=surface, foreground=fg, focuscolor=surface,
                     indicatorbackground=c["field"], indicatorforeground=accent)
        st.map("Card.TCheckbutton", background=[("active", surface)], foreground=[("disabled", muted)])
        st.configure("TSeparator", background=line)
        st.configure("TLabelframe", background=surface, foreground=fg, bordercolor=line)
        st.configure("TLabelframe.Label", background=surface, foreground=fg)

        # Pages are switched from the sidebar; the notebook itself shows no tabs or frame.
        st.configure("Pages.TNotebook", background=bg, borderwidth=0, padding=0,
                     tabmargins=0, bordercolor=bg, lightcolor=bg, darkcolor=bg)
        try:
            st.layout("Pages.TNotebook.Tab", [])
            self._tabs_hidden = True
        except tk.TclError:
            self._tabs_hidden = False

    def row_height(self):
        """Table row height that follows the font size (HiDPI / large system fonts)."""
        try:
            linespace = tkfont.Font(root=self.root, family=self.font_family, size=10).metrics("linespace")
        except tk.TclError:
            linespace = 17
        return max(32, linespace + 16)

    def ui_scale(self):
        """1.0 at 96 dpi; larger on HiDPI screens where Tk scales point sizes."""
        try:
            return max(1.0, float(self.root.tk.call("tk", "scaling")) / (96 / 72))
        except (tk.TclError, ValueError):
            return 1.0

    def card(self, parent, padding=18):
        """Return (shell, body): a surface with a 1px hairline border.

        The border is a second frame rather than a ttk border element, which renders
        identically on every Tk build. Pack/grid the shell, put content into body.
        """
        shell = ttk.Frame(parent, style="CardBorder.TFrame", padding=1)
        body = ttk.Frame(shell, style="Card.TFrame", padding=padding)
        body.pack(fill="both", expand=True)
        return shell, body

    def page_header(self, parent, title, subtitle=""):
        """Page title with optional subtitle. Returns (actions_frame, subtitle_label)."""
        head = ttk.Frame(parent)
        head.pack(fill="x", pady=(0, 18))
        actions = ttk.Frame(head)
        actions.pack(side="right", anchor="ne", pady=(4, 0))
        text = ttk.Frame(head)
        text.pack(side="left", fill="x", expand=True)
        ttk.Label(text, text=title, style="PageTitle.TLabel").pack(anchor="w")
        sub = ttk.Label(text, text=subtitle, style="PageSub.TLabel", wraplength=480, justify="left")
        sub.pack(anchor="w", pady=(4, 0))
        # Wrap the subtitle to the space left next to the action buttons (any font size).
        text.bind("<Configure>", lambda e: sub.configure(wraplength=max(240, min(760, e.width - 8))), add="+")
        return actions, sub

    def table(self, parent, columns, height=10, tree_column=None):
        """Treeview inside a card with a scrollbar that only appears when needed.

        columns: iterable of (id, heading, width, anchor[, stretch]).
        tree_column: optional (heading, width) to show Tk's hierarchy column #0.
        """
        shell, body = self.card(parent, padding=0)
        ids = [col[0] for col in columns]
        tree = ttk.Treeview(body, columns=ids, show="tree headings" if tree_column else "headings",
                            height=height, selectmode="browse")
        if tree_column:
            tree.heading("#0", text=tree_column[0], anchor="w")
            tree.column("#0", width=tree_column[1], minwidth=120, anchor="w", stretch=True)
        scroll = ttk.Scrollbar(body, orient="vertical", command=tree.yview)

        def autoscroll(first, last):
            if float(first) <= 0.0 and float(last) >= 1.0:
                if scroll.winfo_manager():
                    scroll.pack_forget()
            elif not scroll.winfo_manager():
                scroll.pack(side="right", fill="y", before=tree)
            scroll.set(first, last)

        tree.configure(yscrollcommand=autoscroll)
        tree.pack(side="left", fill="both", expand=True)
        for col in columns:
            cid, heading, width, anchor = col[:4]
            stretch = col[4] if len(col) > 4 else True
            tree.heading(cid, text=heading, anchor=anchor)
            tree.column(cid, width=width, minwidth=60, anchor=anchor, stretch=stretch)
        return shell, tree

    def style_tree_tags(self, tree):
        c = self.colors
        tree.tag_configure("odd", background=c["surface_alt"])
        tree.tag_configure("even", background=c["surface"])
        tree.tag_configure("neg", foreground=c["red"])
        tree.tag_configure("muted", foreground=c["muted"])

    @staticmethod
    def clear_tree(tree):
        """Delete all rows in one Tcl call instead of crossing the Python/Tk bridge per row."""
        items = tree.get_children("")
        if items:
            tree.delete(*items)
