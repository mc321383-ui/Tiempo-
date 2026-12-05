"""Interfaz simplificada de PC Checkup con panel y burbuja flotante en tiempo real."""
from __future__ import annotations

import json
import os
import queue
import threading
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox
from pathlib import Path
from typing import Any

from .gestures import is_deliberate_double_click
from .core import (
    collect_diagnostics,
    collect_live_metrics,
    format_bytes,
    format_text_report,
)

APP_VERSION = "2.0.0"

COLORS = {
    "sidebar": "#0B1424",
    "sidebar_hover": "#17263D",
    "sidebar_active": "#1D3658",
    "accent": "#66A9FF",
    "accent_hover": "#3D8BEA",
    "background": "#0E192B",
    "card": "#16263D",
    "text": "#F2F6FC",
    "muted": "#9AABC2",
    "line": "#293D59",
    "bubble": "#101F34",
    "green": "#45D6A0",
    "cpu": "#63A9FF",
    "memory": "#B49AFF",
    "disk": "#43D9C0",
    "battery": "#F5BD62",
}


class PCCheckupApp:
    """Live PC monitor. Closing the dashboard hides it; the bubble stays active."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("PC Checkup | Monitor en tiempo real")
        self.root.geometry("1040x700")
        self.root.minsize(900, 620)
        self.root.configure(bg=COLORS["background"])
        self.root.option_add("*Font", "TkDefaultFont")

        self.data: dict[str, Any] = {}
        self.latest_live: dict[str, Any] = {}
        self.events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.current_page = "Resumen"
        self.pages: dict[str, tk.Frame] = {}
        self.nav_buttons: dict[str, tk.Button] = {}
        self.metric_vars: dict[str, tk.StringVar] = {}
        self.progress_canvases: dict[str, tk.Canvas] = {}
        self.metric_colors = {
            "cpu": COLORS["cpu"], "memory": COLORS["memory"],
            "disk": COLORS["disk"], "battery": COLORS["battery"],
        }
        self.monitor_enabled = threading.Event()
        self.monitor_enabled.set()
        self.stop_event = threading.Event()
        self.monitor_thread: threading.Thread | None = None
        self.orb_drag_origin: tuple[int, int, int, int] | None = None
        self.orb_drag_moved = False
        self.last_orb_click_time = 0.0
        self.last_orb_click_pos: tuple[int, int] | None = None
        self.is_quitting = False

        self._build_shell()
        self._build_floating_bubble()
        self.root.protocol("WM_DELETE_WINDOW", self.hide_dashboard)
        self.root.report_callback_exception = self._report_callback_exception
        self.show_page("Resumen")
        self.root.after(120, self._process_events)
        self._start_initial_snapshot()
        self._start_live_monitor()

    def _build_shell(self) -> None:
        shell = tk.Frame(self.root, bg=COLORS["background"])
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg=COLORS["sidebar"], width=224)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        self._build_sidebar(sidebar)

        main = tk.Frame(shell, bg=COLORS["background"])
        main.pack(side="left", fill="both", expand=True)
        header = tk.Frame(main, bg=COLORS["background"], padx=34, pady=28)
        header.pack(fill="x")
        heading = tk.Frame(header, bg=COLORS["background"])
        heading.pack(side="left", fill="x", expand=True)

        self.page_title_var = tk.StringVar(value="Resumen")
        tk.Label(
            heading, textvariable=self.page_title_var, bg=COLORS["background"],
            fg=COLORS["text"], font=("Segoe UI Semibold", 25),
        ).pack(anchor="w")
        self.subtitle_label = tk.Label(
            heading, text="Una vista clara de lo que está pasando en tu PC.",
            bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9),
        )
        self.subtitle_label.pack(anchor="w", pady=(5, 0))

        actions = tk.Frame(header, bg=COLORS["background"])
        actions.pack(side="right", anchor="center")
        live_badge = tk.Label(
            actions, text="●  EN VIVO", bg="#14372F", fg=COLORS["green"],
            padx=12, pady=9, font=("Segoe UI Semibold", 8),
        )
        live_badge.pack(side="left", padx=(0, 10))
        self.save_button = tk.Button(
            actions, text="Guardar informe", command=self.save_report, state="disabled",
            bg=COLORS["card"], fg=COLORS["text"], activebackground=COLORS["sidebar_active"],
            activeforeground=COLORS["text"], relief="flat", bd=0,
            padx=14, pady=10, cursor="hand2", font=("Segoe UI Semibold", 9),
            highlightthickness=1, highlightbackground=COLORS["line"],
        )
        self.save_button.pack(side="left", padx=(0, 8))
        self.monitor_button = tk.Button(
            actions, text="Ⅱ  Pausar", command=self.toggle_monitoring,
            bg="#203957", fg="#DCEBFF", activebackground="#2A4B72",
            activeforeground="#FFFFFF", relief="flat", bd=0,
            padx=14, pady=10, cursor="hand2", font=("Segoe UI Semibold", 9),
        )
        self.monitor_button.pack(side="left")

        self.page_host = tk.Frame(main, bg=COLORS["background"], padx=34, pady=4)
        self.page_host.pack(fill="both", expand=True)
        self._build_overview_page()
        self._build_about_page()

        footer = tk.Frame(main, bg=COLORS["background"], padx=34, pady=15)
        footer.pack(fill="x", side="bottom")
        tk.Label(
            footer, text="PC CHECKUP     ·     DATOS LOCALES     ·     SOLO LECTURA",
            bg=COLORS["background"], fg="#71839D", font=("Segoe UI Semibold", 8),
        ).pack(anchor="w")

    def _build_sidebar(self, sidebar: tk.Frame) -> None:
        brand = tk.Frame(sidebar, bg=COLORS["sidebar"], padx=23, pady=30)
        brand.pack(fill="x")
        tk.Label(
            brand, text="PC Checkup", bg=COLORS["sidebar"], fg="#FFFFFF",
            font=("Segoe UI Semibold", 21),
        ).pack(anchor="w")
        tk.Label(
            brand, text="MONITOR EN TIEMPO REAL", bg=COLORS["sidebar"],
            fg="#8FA5C2", font=("Segoe UI Semibold", 7),
        ).pack(anchor="w", pady=(5, 0))
        tk.Frame(sidebar, bg="#263952", height=1).pack(fill="x", padx=18, pady=(5, 22))
        tk.Label(
            sidebar, text="ESPACIO DE TRABAJO", bg=COLORS["sidebar"],
            fg="#7187A4", font=("Segoe UI Semibold", 8),
        ).pack(anchor="w", padx=23, pady=(0, 12))
        for page, icon in [("Resumen", "◈"), ("Acerca de", "ⓘ")]:
            button = tk.Button(
                sidebar, text=f"{icon}    {page}", command=lambda target=page: self.show_page(target),
                anchor="w", bg=COLORS["sidebar"], fg="#C8D5E6",
                activebackground=COLORS["sidebar_hover"], activeforeground="#FFFFFF",
                relief="flat", bd=0, padx=20, pady=14, cursor="hand2",
                font=("Segoe UI", 10),
            )
            button.pack(fill="x", padx=10, pady=3)
            self.nav_buttons[page] = button
        spacer = tk.Frame(sidebar, bg=COLORS["sidebar"])
        spacer.pack(fill="both", expand=True)
        tk.Label(
            sidebar, text="VERSIÓN 2.0.0", bg=COLORS["sidebar"], fg="#61758F",
            font=("Segoe UI Semibold", 8),
        ).pack(anchor="w", padx=23, pady=20)

    def _new_page(self, name: str) -> tk.Frame:
        page = tk.Frame(self.page_host, bg=COLORS["background"])
        self.pages[name] = page
        return page

    def _card(self, parent: tk.Widget, padding: int = 22) -> tk.Frame:
        return tk.Frame(
            parent, bg=COLORS["card"], padx=padding, pady=padding,
            highlightthickness=1, highlightbackground=COLORS["line"], bd=0,
        )

    def _build_overview_page(self) -> None:
        """Four clear live metrics with visual usage bars."""
        page = self._new_page("Resumen")
        intro = tk.Frame(page, bg=COLORS["background"])
        intro.pack(fill="x", pady=(0, 17))
        tk.Label(
            intro, text="Tu computador, de un vistazo", bg=COLORS["background"],
            fg=COLORS["text"], font=("Segoe UI Semibold", 15),
        ).pack(anchor="w")
        tk.Label(
            intro, text="Las mediciones se actualizan automáticamente mientras la aplicación está abierta.",
            bg=COLORS["background"], fg=COLORS["muted"], font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(4, 0))

        grid = tk.Frame(page, bg=COLORS["background"])
        grid.pack(fill="both", expand=True, anchor="n")
        for column in range(2):
            grid.grid_columnconfigure(column, weight=1, uniform="metrics")
        grid.grid_rowconfigure(0, weight=1)
        grid.grid_rowconfigure(1, weight=1)
        metrics = [
            ("cpu", "PROCESADOR", "Uso actual del procesador", "cpu"),
            ("memory", "MEMORIA RAM", "Memoria en uso", "memory"),
            ("disk", "DISCO PRINCIPAL", "Espacio utilizado", "disk"),
            ("battery", "BATERÍA", "Nivel de carga", "battery"),
        ]
        for index, (key, title, hint, color_key) in enumerate(metrics):
            color = self.metric_colors[key]
            card = self._card(grid, 21)
            card.grid(
                row=index // 2, column=index % 2, sticky="nsew",
                padx=(0, 12) if index % 2 == 0 else (6, 0),
                pady=(0, 13),
            )
            top = tk.Frame(card, bg=COLORS["card"])
            top.pack(fill="x")
            tk.Label(
                top, text=title, bg=COLORS["card"], fg=COLORS["muted"],
                font=("Segoe UI Semibold", 8),
            ).pack(side="left")
            tk.Label(top, text="●", bg=COLORS["card"], fg=color, font=("Segoe UI", 9)).pack(side="right")

            value = tk.StringVar(value="—")
            self.metric_vars[key] = value
            tk.Label(
                card, textvariable=value, bg=COLORS["card"], fg=COLORS["text"],
                font=("Segoe UI Semibold", 34),
            ).pack(anchor="w", pady=(13, 1))
            detail = tk.StringVar(value=hint)
            self.metric_vars[f"{key}_detail"] = detail
            tk.Label(
                card, textvariable=detail, bg=COLORS["card"], fg=COLORS["muted"],
                font=("Segoe UI", 9), wraplength=330, justify="left",
            ).pack(anchor="w", pady=(0, 14))
            bar = tk.Canvas(card, height=7, bg=COLORS["card"], highlightthickness=0, bd=0)
            bar.pack(fill="x", side="bottom")
            bar.bind("<Configure>", lambda event, k=key: self._draw_progress(k, self._last_percent(k)))
            self.progress_canvases[key] = bar

    def _build_about_page(self) -> None:
        page = self._new_page("Acerca de")
        card = self._card(page, 24)
        card.pack(fill="both", expand=True)
        tk.Label(
            card, text=f"PC Checkup {APP_VERSION}", bg=COLORS["card"],
            fg=COLORS["text"], font=("Segoe UI Semibold", 21),
        ).pack(anchor="w")
        tk.Label(
            card, text="Un monitor ligero para consultar el uso de tu computador.",
            bg=COLORS["card"], fg=COLORS["muted"], font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(5, 18))
        sections = [
            ("DATOS EN VIVO", "CPU, memoria RAM, disco principal y batería se actualizan aproximadamente cada 1–2 segundos."),
            ("BURBUJA FLOTANTE", "Puedes arrastrar el icono sin abrir ventanas. Un doble clic sobre el icono minimizado vuelve a mostrar el panel. La burbuja expandida ofrece controles para pausar, abrir y salir."),
            ("PRIVACIDAD", "Las mediciones se realizan localmente. No se envían datos a Internet ni se recopilan nombres de usuario, direcciones IP o listas de procesos."),
            ("SOLO LECTURA", "PC Checkup no elimina archivos, no detiene procesos y no modifica configuraciones del sistema."),
            ("LIMITACIONES", "La temperatura de CPU y el estado SMART de los discos no están incluidos en esta versión."),
        ]
        for title, description in sections:
            tk.Label(
                card, text=title, bg=COLORS["card"], fg=COLORS["accent"],
                font=("Segoe UI Semibold", 8),
            ).pack(anchor="w", pady=(8, 4))
            tk.Label(
                card, text=description, bg=COLORS["card"], fg="#C6D3E4",
                font=("Segoe UI", 9), justify="left", wraplength=690,
            ).pack(anchor="w")

    def show_page(self, name: str) -> None:
        if name not in self.pages:
            return
        self.current_page = name
        self.page_title_var.set(name)
        descriptions = {
            "Resumen": "Una vista clara de lo que está pasando en tu PC.",
            "Acerca de": "Privacidad y funcionamiento de PC Checkup.",
        }
        for page_name, frame in self.pages.items():
            frame.pack(fill="both", expand=True) if page_name == name else frame.pack_forget()
        for page_name, button in self.nav_buttons.items():
            selected = page_name == name
            button.configure(
                bg=COLORS["sidebar_active"] if selected else COLORS["sidebar"],
                fg="#FFFFFF" if selected else "#C8D5E6",
                font=("Segoe UI Semibold" if selected else "Segoe UI", 10),
            )
        self.subtitle_label.configure(text=descriptions.get(name, ""))

    BUBBLE_WIDTH = 432
    BUBBLE_HEIGHT = 232
    ORB_SIZE = 84

    def _build_floating_bubble(self) -> None:
        """Build a readable, frameless floating widget with a compact icon mode."""
        self.bubble = tk.Toplevel(self.root)
        self.bubble.withdraw()
        self.bubble.overrideredirect(True)
        self.bubble_state = "expanded"
        self.bubble_hover_target: str | None = None
        self.bubble_press_target: str | None = None
        self.bubble_drag_origin: tuple[int, int, int, int] | None = None
        self.bubble_drag_moved = False
        self.orb_drag_origin: tuple[int, int, int, int] | None = None
        self.orb_drag_moved = False
        self.last_orb_click_time = 0.0
        self.last_orb_click_pos: tuple[int, int] | None = None

        # Windows transparent-color support produces a truly rounded widget.
        self._bubble_key_colour = "#010203"
        self.bubble.configure(bg=self._bubble_key_colour)
        try:
            self.bubble.attributes("-topmost", True)
            self.bubble.attributes("-alpha", 0.99)
            self.bubble.attributes("-transparentcolor", self._bubble_key_colour)
        except tk.TclError:
            # Other desktop environments retain a dark, clean rectangular fallback.
            self._bubble_key_colour = COLORS["background"]
            self.bubble.configure(bg=self._bubble_key_colour)

        self.bubble_canvas = tk.Canvas(
            self.bubble, width=self.BUBBLE_WIDTH, height=self.BUBBLE_HEIGHT,
            bg=self._bubble_key_colour, highlightthickness=0, bd=0,
        )
        self.bubble_canvas.pack(fill="both", expand=True)
        self.bubble_canvas.bind("<ButtonPress-1>", self._bubble_pointer_down)
        self.bubble_canvas.bind("<B1-Motion>", self._bubble_pointer_move)
        self.bubble_canvas.bind("<ButtonRelease-1>", self._bubble_pointer_up)
        self.bubble_canvas.bind("<Motion>", self._bubble_pointer_hover)
        self.bubble_canvas.bind("<Leave>", self._bubble_pointer_leave)

        self.bubble_cpu_var = tk.StringVar(value="—")
        self.bubble_ram_var = tk.StringVar(value="—")
        self._draw_bubble()
        self.bubble.geometry(self._default_bubble_geometry())
        self.bubble.deiconify()
        self.bubble.lift()

    @staticmethod
    def _rounded_rect_points(x1: int, y1: int, x2: int, y2: int, radius: int) -> list[int]:
        """Return control points for a smooth rounded rectangle on a Tk canvas."""
        r = max(2, min(radius, (x2 - x1) // 2, (y2 - y1) // 2))
        return [
            x1+r, y1, x2-r, y1, x2, y1, x2, y1+r,
            x2, y2-r, x2, y2, x2-r, y2, x1+r, y2,
            x1, y2, x1, y2-r, x1, y1+r, x1, y1,
        ]

    def _bubble_round_rect(
        self, x1: int, y1: int, x2: int, y2: int, radius: int,
        *, fill: str, outline: str = "", width: int = 1,
    ) -> int:
        return self.bubble_canvas.create_polygon(
            self._rounded_rect_points(x1, y1, x2, y2, radius),
            smooth=True, splinesteps=20, fill=fill, outline=outline, width=width,
        )

    def _draw_bubble(self) -> None:
        """Draw crisp text and balanced spacing in both floating-widget states."""
        self.bubble_canvas.delete("all")
        if self.bubble_state == "collapsed":
            self._draw_bubble_orb()
        else:
            self._draw_bubble_panel()

    def _draw_bubble_orb(self) -> None:
        canvas = self.bubble_canvas
        size = self.ORB_SIZE
        canvas.configure(width=size, height=size)
        # A restrained layered circular surface, with no tiny or decorative copy.
        canvas.create_oval(7, 9, 79, 81, fill="#07111F", outline="")
        canvas.create_oval(5, 4, 77, 76, fill="#101D2E", outline="#52749B", width=1)
        canvas.create_oval(10, 9, 72, 71, fill="#172B43", outline="#2C496A", width=1)
        canvas.create_arc(13, 12, 69, 68, start=40, extent=285, style="arc", outline="#72B7FF", width=2)
        # Simple monitor glyph, centered and legible at small sizes.
        self._bubble_round_rect(25, 23, 58, 48, 6, fill="#203E5D", outline="#8BC5FF", width=1)
        canvas.create_line(30, 29, 53, 29, fill="#A9D3FF", width=1)
        canvas.create_line(31, 34, 52, 34, fill="#7FB8F2", width=1)
        canvas.create_line(41, 48, 41, 53, fill="#B7D5F4", width=2)
        canvas.create_line(34, 54, 48, 54, fill="#B7D5F4", width=2)
        canvas.create_oval(57, 13, 68, 24, fill=COLORS["green"], outline="#152B43", width=2)

    def _draw_bubble_panel(self) -> None:
        canvas = self.bubble_canvas
        canvas.configure(width=self.BUBBLE_WIDTH, height=self.BUBBLE_HEIGHT)

        # Main shell and header.
        self._bubble_round_rect(8, 10, 424, 226, 22, fill="#070E18")
        self._bubble_round_rect(4, 4, 420, 220, 22, fill="#101B2B", outline="#31465F", width=1)
        self._bubble_round_rect(17, 16, 407, 60, 13, fill="#17263B")
        canvas.create_oval(29, 30, 38, 39, fill=COLORS["green"], outline="")
        canvas.create_text(49, 31, anchor="w", text="PC Checkup", fill="#F5F8FD",
                           font=("Segoe UI Semibold", 11))
        canvas.create_text(49, 46, anchor="w", text="MONITOR EN TIEMPO REAL", fill="#9FB2C9",
                           font=("Segoe UI", 8))

        # Minimize control: generous hit target and clear glyph.
        collapse_fill = "#314A67" if self.bubble_hover_target == "collapse" else "#22364E"
        self._bubble_round_rect(367, 22, 395, 51, 9, fill=collapse_fill, outline="#3D5878")
        canvas.create_line(376, 36, 386, 36, fill="#F0F5FC", width=2, capstyle="round")

        cpu_value = self.bubble_cpu_var.get() if hasattr(self, "bubble_cpu_var") else "—"
        ram_value = self.bubble_ram_var.get() if hasattr(self, "bubble_ram_var") else "—"
        cards = [
            (17, 72, 210, 160, "PROCESADOR", cpu_value, COLORS["cpu"], "cpu"),
            (217, 72, 407, 160, "MEMORIA RAM", ram_value, COLORS["memory"], "memory"),
        ]
        for x1, y1, x2, y2, title, value, accent, key in cards:
            self._bubble_round_rect(x1, y1, x2, y2, 13, fill="#192A40", outline="#2B405B")
            canvas.create_text(x1 + 15, y1 + 20, anchor="w", text=title,
                               fill="#A9BBD0", font=("Segoe UI Semibold", 8))
            canvas.create_text(x1 + 15, y1 + 52, anchor="w", text=value,
                               fill="#F7FAFF", font=("Segoe UI Semibold", 25))
            bar_x1, bar_x2, bar_y = x1 + 15, x2 - 15, y2 - 13
            canvas.create_line(bar_x1, bar_y, bar_x2, bar_y, fill="#334960", width=5, capstyle="round")
            percent = self._last_percent(key)
            if percent is not None:
                ratio = max(0.0, min(100.0, float(percent))) / 100.0
                end_x = bar_x1 + int((bar_x2 - bar_x1) * ratio)
                if end_x > bar_x1:
                    canvas.create_line(bar_x1, bar_y, end_x, bar_y, fill=accent, width=5, capstyle="round")

        controls = [
            (17, 174, 147, 210, "toggle", "Ⅱ  Pausar" if self.monitor_enabled.is_set() else "▶  Reanudar", "#203A56", "#2A4C70"),
            (155, 174, 302, 210, "dashboard", "Abrir panel", "#246DB6", "#3187D8"),
            (310, 174, 407, 210, "quit", "Salir", "#382A39", "#503647"),
        ]
        for x1, y1, x2, y2, tag, label, normal, hover in controls:
            over = self.bubble_hover_target == tag
            self._bubble_round_rect(x1, y1, x2, y2, 10,
                                    fill=hover if over else normal,
                                    outline="#86BFFF" if over else "")
            canvas.create_text((x1 + x2) // 2, (y1 + y2) // 2, text=label,
                               fill="#FFFFFF", font=("Segoe UI Semibold", 9))

    def _bubble_hit_test(self, x: int, y: int) -> str | None:
        if self.bubble_state != "expanded":
            return None
        if 365 <= x <= 398 and 20 <= y <= 54:
            return "collapse"
        if 174 <= y <= 212:
            if 17 <= x <= 147:
                return "toggle"
            if 155 <= x <= 302:
                return "dashboard"
            if 310 <= x <= 407:
                return "quit"
        return None

    def _bubble_pointer_down(self, event: tk.Event) -> None:
        self.bubble_drag_moved = False
        self.orb_drag_moved = False
        if self.bubble_state == "collapsed":
            self.orb_drag_origin = (event.x_root, event.y_root, self.bubble.winfo_x(), self.bubble.winfo_y())
            return
        self.bubble_press_target = self._bubble_hit_test(event.x, event.y)
        # Drag only from the header; buttons remain easy to click.
        if event.y <= 63 and self.bubble_press_target is None:
            self.bubble_drag_origin = (event.x_root, event.y_root, self.bubble.winfo_x(), self.bubble.winfo_y())
        else:
            self.bubble_drag_origin = None

    def _bubble_pointer_move(self, event: tk.Event) -> None:
        origin = self.orb_drag_origin if self.bubble_state == "collapsed" else self.bubble_drag_origin
        if not origin:
            return
        start_x, start_y, bubble_x, bubble_y = origin
        dx, dy = event.x_root - start_x, event.y_root - start_y
        if abs(dx) > 4 or abs(dy) > 4:
            self.bubble_drag_moved = True
            if self.bubble_state == "collapsed":
                self.orb_drag_moved = True
                self.last_orb_click_time = 0.0
                self.last_orb_click_pos = None
            self.bubble.geometry(f"+{bubble_x + dx}+{bubble_y + dy}")

    def _bubble_pointer_up(self, event: tk.Event) -> None:
        if self.bubble_state == "collapsed":
            moved = self.orb_drag_moved
            self.orb_drag_origin = None
            if moved:
                self.last_orb_click_time = 0.0
                self.last_orb_click_pos = None
                return
            self._handle_orb_click(event)
            return

        moved = self.bubble_drag_moved
        self.bubble_drag_origin = None
        if moved:
            self.bubble_press_target = None
            return
        target = self._bubble_hit_test(event.x, event.y)
        if target and target == self.bubble_press_target:
            self._run_bubble_action(target)
        self.bubble_press_target = None

    def _handle_orb_click(self, event: tk.Event) -> None:
        """A single click is inert; a deliberate double click expands only the bubble."""
        import time
        now = time.monotonic()
        point = (event.x_root, event.y_root)
        is_double = is_deliberate_double_click(
            self.last_orb_click_time if self.last_orb_click_time > 0 else None,
            now, self.last_orb_click_pos, point,
        )
        if is_double:
            self.last_orb_click_time = 0.0
            self.last_orb_click_pos = None
            self.root.withdraw()
            self.expand_bubble()
        else:
            self.last_orb_click_time = now
            self.last_orb_click_pos = point

    def _bubble_pointer_hover(self, event: tk.Event) -> None:
        target = self._bubble_hit_test(event.x, event.y)
        if target != self.bubble_hover_target:
            self.bubble_hover_target = target
            if self.bubble_state == "expanded":
                self._draw_bubble()

    def _bubble_pointer_leave(self, _event: tk.Event) -> None:
        if self.bubble_hover_target is not None:
            self.bubble_hover_target = None
            if self.bubble_state == "expanded":
                self._draw_bubble()

    def _run_bubble_action(self, target: str) -> None:
        if target == "collapse":
            self.collapse_bubble()
        elif target == "toggle":
            self.toggle_monitoring()
        elif target == "dashboard":
            self.show_dashboard()
        elif target == "quit":
            self.quit_app()

    def _clamped_bubble_position(self, width: int, height: int) -> tuple[int, int]:
        screen_w = self.bubble.winfo_screenwidth()
        screen_h = self.bubble.winfo_screenheight()
        x = min(max(8, self.bubble.winfo_x()), max(8, screen_w - width - 8))
        y = min(max(8, self.bubble.winfo_y()), max(8, screen_h - height - 8))
        return x, y

    def collapse_bubble(self) -> None:
        self.bubble_state = "collapsed"
        self.bubble_hover_target = None
        self.bubble_canvas.configure(width=self.ORB_SIZE, height=self.ORB_SIZE)
        x, y = self._clamped_bubble_position(self.ORB_SIZE, self.ORB_SIZE)
        self.bubble.geometry(f"{self.ORB_SIZE}x{self.ORB_SIZE}+{x}+{y}")
        self._draw_bubble()
        self.bubble.lift()

    def expand_bubble(self) -> None:
        self.bubble_state = "expanded"
        self.bubble_hover_target = None
        self.bubble_canvas.configure(width=self.BUBBLE_WIDTH, height=self.BUBBLE_HEIGHT)
        x, y = self._clamped_bubble_position(self.BUBBLE_WIDTH, self.BUBBLE_HEIGHT)
        self.bubble.geometry(f"{self.BUBBLE_WIDTH}x{self.BUBBLE_HEIGHT}+{x}+{y}")
        self._draw_bubble()
        self.bubble.lift()

    def _default_bubble_geometry(self) -> str:
        self.root.update_idletasks()
        width, height = self.BUBBLE_WIDTH, self.BUBBLE_HEIGHT
        x = max(10, self.root.winfo_screenwidth() - width - 28)
        y = max(10, self.root.winfo_screenheight() - height - 82)
        return f"{width}x{height}+{x}+{y}"

    def _draw_progress(self, key: str, percent: float | None) -> None:
        canvas = self.progress_canvases.get(key)
        if canvas is None:
            return
        try:
            width = max(10, canvas.winfo_width())
            height = max(5, canvas.winfo_height())
            canvas.delete("all")
            canvas.create_rectangle(0, 0, width, height, fill="#263B56", outline="")
            if percent is not None:
                fraction = max(0.0, min(100.0, float(percent))) / 100.0
                fill_width = max(0, int((width - 2) * fraction))
                canvas.create_rectangle(0, 0, fill_width, height, fill=self.metric_colors[key], outline="")
        except tk.TclError:
            pass

    def _last_percent(self, key: str) -> float | None:
        if key == "cpu":
            return (self.latest_live.get("cpu") or {}).get("percent")
        if key == "memory":
            return (self.latest_live.get("memory") or {}).get("percent")
        if key == "disk":
            disks = self.latest_live.get("disks") or []
            disk = max(disks, key=lambda item: item.get("total", 0), default=None)
            return disk.get("percent") if disk else None
        if key == "battery":
            battery = self.latest_live.get("battery")
            return battery.get("percent") if battery else None
        return None

    def _report_callback_exception(self, exc_type: type[BaseException], exc_value: BaseException, exc_traceback: Any) -> None:
        """Keep unexpected Tk callbacks from terminating the whole interface."""
        try:
            base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
            folder = base / "PC Checkup" / "logs"
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / "gui-error.log").open("a", encoding="utf-8") as handle:
                handle.write("\n" + "=" * 72 + "\n")
                handle.write("".join(traceback.format_exception(exc_type, exc_value, exc_traceback)))
        except OSError:
            pass
        # No console is required for the Windows GUI build; errors are persisted above.

    def show_dashboard(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_dashboard(self) -> None:
        # The monitor keeps running; the user can reopen the panel from the bubble.
        self.root.withdraw()

    # --------------------------- Live monitor ---------------------------
    def _start_initial_snapshot(self) -> None:
        def worker() -> None:
            try:
                snapshot = collect_diagnostics()
                self.events.put(("snapshot", snapshot))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        threading.Thread(target=worker, name="PCCheckupInitialScan", daemon=True).start()

    def _start_live_monitor(self) -> None:
        if self.monitor_thread and self.monitor_thread.is_alive():
            return
        self.monitor_thread = threading.Thread(target=self._monitor_loop, name="PCCheckupLiveMonitor", daemon=True)
        self.monitor_thread.start()

    def _monitor_loop(self) -> None:
        while not self.stop_event.is_set():
            if not self.monitor_enabled.wait(timeout=0.25):
                continue
            if self.stop_event.is_set():
                break
            try:
                live = collect_live_metrics(cpu_interval=0.8)
                self.events.put(("live", live))
            except Exception as exc:
                self.events.put(("error", str(exc)))
                # Avoid a hot error loop if a sensor or dependency is unavailable.
                self.stop_event.wait(2.0)
            self.stop_event.wait(0.35)

    def toggle_monitoring(self) -> None:
        if self.monitor_enabled.is_set():
            self.monitor_enabled.clear()
            self.monitor_button.configure(text="▶  Reanudar")
        else:
            self.monitor_enabled.set()
            self.monitor_button.configure(text="Ⅱ  Pausar")
        self._draw_bubble()

    def _process_events(self) -> None:
        if self.is_quitting:
            return
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "snapshot":
                    self.data = payload
                    if self.latest_live:
                        self._merge_live(self.latest_live)
                    self._render_snapshot(payload)
                    self.save_button.configure(state="normal")
                elif kind == "live":
                    self.latest_live = payload
                    if not self.data:
                        self.data = {"app_version": APP_VERSION, "system": {}, "limitations": [], "privacy": "Las métricas se procesan localmente."}
                    self._merge_live(payload)
                    self._render_live(payload)
                    self.save_button.configure(state="normal")
                elif kind == "error":
                    self._log_monitor_error(payload)
                    print(f"[PC Checkup] Sensor no disponible; se reintentará: {payload}", flush=True)
        except queue.Empty:
            pass
        try:
            self.root.after(140, self._process_events)
        except tk.TclError:
            pass

    def _merge_live(self, live: dict[str, Any]) -> None:
        self.data["generated_at"] = live.get("generated_at")
        self.data["app_version"] = APP_VERSION
        if live.get("cpu") is not None:
            old_cpu = self.data.get("cpu") or {}
            old_cpu.update(live["cpu"])
            self.data["cpu"] = old_cpu
        if live.get("memory") is not None:
            self.data["memory"] = live["memory"]
        if live.get("disks") is not None:
            self.data["disks"] = live["disks"]
        if "battery" in live:
            self.data["battery"] = live["battery"]

    def _render_snapshot(self, data: dict[str, Any]) -> None:
        # The initial snapshot is retained for the optional TXT/JSON export.
        # The dashboard intentionally stays focused on the live metrics only.
        self.data = data

    def _render_live(self, live: dict[str, Any]) -> None:
        cpu = live.get("cpu") or {}
        memory = live.get("memory") or {}
        disks = live.get("disks") or []
        battery = live.get("battery")
        cpu_percent = cpu.get("percent")
        ram_percent = memory.get("percent")
        primary_disk = max(disks, key=lambda item: item.get("total", 0), default=None)
        disk_percent = primary_disk.get("percent") if primary_disk else None
        battery_percent = battery.get("percent") if battery else None

        self.metric_vars["cpu"].set(f"{cpu_percent:.1f}%" if cpu_percent is not None else "N/D")
        self.metric_vars["cpu_detail"].set("Uso actual del procesador")
        self.metric_vars["memory"].set(f"{ram_percent:.1f}%" if ram_percent is not None else "N/D")
        self.metric_vars["memory_detail"].set(f"{format_bytes(memory.get('available'))} disponibles de {format_bytes(memory.get('total'))}")
        self.metric_vars["disk"].set(f"{disk_percent:.1f}%" if disk_percent is not None else "N/D")
        self.metric_vars["disk_detail"].set(f"{format_bytes(primary_disk.get('free'))} libres" if primary_disk else "No se detectaron unidades")
        if battery is None:
            self.metric_vars["battery"].set("N/D")
            self.metric_vars["battery_detail"].set("No detectada o no disponible")
        else:
            self.metric_vars["battery"].set(f"{battery_percent:.0f}%" if battery_percent is not None else "N/D")
            self.metric_vars["battery_detail"].set("Conectada a corriente" if battery.get("plugged") is True else "Sin conectar a corriente" if battery.get("plugged") is False else "Conexión no disponible")

        self.bubble_cpu_var.set(f"{cpu_percent:.0f}%" if cpu_percent is not None else "N/D")
        self.bubble_ram_var.set(f"{ram_percent:.0f}%" if ram_percent is not None else "N/D")
        self._draw_progress("cpu", cpu_percent)
        self._draw_progress("memory", ram_percent)
        self._draw_progress("disk", disk_percent)
        self._draw_progress("battery", battery_percent)
        self._draw_bubble()

    def _log_monitor_error(self, error: Any) -> None:
        """Persist sensor errors without adding a status/recommendation panel."""
        try:
            base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
            folder = base / "PC Checkup" / "logs"
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / "monitor.log").open("a", encoding="utf-8") as handle:
                from datetime import datetime
                handle.write(f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {error}\n")
        except OSError:
            pass

    def save_report(self) -> None:
        if not self.data:
            messagebox.showinfo("PC Checkup", "Todavía no hay datos para guardar. Espera la primera lectura.", parent=self.root)
            return
        destination = filedialog.asksaveasfilename(
            title="Guardar informe de diagnóstico", defaultextension=".txt",
            filetypes=[("Informe de texto", "*.txt"), ("Informe JSON", "*.json")],
            initialfile="informe_pc_checkup.txt", parent=self.root,
        )
        if not destination:
            return
        path = Path(destination)
        try:
            if path.suffix.lower() == ".json":
                path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
            else:
                path.write_text(format_text_report(self.data), encoding="utf-8")
            messagebox.showinfo("Informe guardado", f"El informe se guardó correctamente en:\n{path}", parent=self.root)
        except OSError as exc:
            messagebox.showerror("No se pudo guardar", str(exc), parent=self.root)

    def quit_app(self) -> None:
        if self.is_quitting:
            return
        if not messagebox.askyesno("Cerrar PC Checkup", "¿Quieres cerrar también la burbuja flotante y detener la supervisión?", parent=self.bubble):
            return
        self.is_quitting = True
        self.stop_event.set()
        try:
            self.bubble.destroy()
        except tk.TclError:
            pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass


def launch() -> None:
    """Build the complete UI before showing it to avoid a partial-window flash."""
    root = tk.Tk()
    root.withdraw()
    try:
        PCCheckupApp(root)
        # The floating monitor is the only window shown at startup.
        root.withdraw()
        root.mainloop()
    finally:
        try:
            if root.winfo_exists():
                root.destroy()
        except tk.TclError:
            pass
