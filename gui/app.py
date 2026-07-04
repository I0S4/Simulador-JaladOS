"""
app.py - Interfaz gráfica Tkinter del simulador de SO.
Muestra las 8 colas, tabla de páginas, RAM, disco y log de eventos.
"""

import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
import threading

from core.simulator import Simulator
from core.process import Proceso, TAMANO_MARCO


# ─── Paleta de colores ────────────────────────────────────────────
BG_DARK = "#0f1117"
BG_PANEL = "#181c25"
BG_CARD = "#1e2330"
BG_INPUT = "#252a38"
BORDER_COLOR = "#2d3348"
ACCENT = "#6c5ce7"
ACCENT_LIGHT = "#a29bfe"
GREEN = "#00cec9"
RED = "#ff7675"
YELLOW = "#ffeaa7"
ORANGE = "#fab1a0"
CYAN = "#81ecec"
TEXT_PRIMARY = "#dfe6e9"
TEXT_SECONDARY = "#b2bec3"
TEXT_MUTED = "#636e72"

# Colores de estados
ESTADO_COLORES = {
    "nuevo": "#74b9ff",
    "listo": "#55efc4",
    "ejecutando": "#ffeaa7",
    "bloqueado": "#ff7675",
    "finalizado": "#636e72",
}

DISPOSITIVO_COLORES = {
    "teclado": "#74b9ff",
    "impresora": "#a29bfe",
    "disco": "#fab1a0",
    "monitor": "#55efc4",
    "audifonos": "#fd79a8",
}


class OSSimulatorApp:
    """Aplicación principal del simulador de SO."""

    def __init__(self, root):
        self.root = root
        self.root.title("Simulador de Sistema Operativo — Gestión de Memoria Paginada")
        self.root.configure(bg=BG_DARK)
        self.root.state("zoomed")

        # Fuentes
        self.font_title = tkfont.Font(family="Segoe UI", size=14, weight="bold")
        self.font_subtitle = tkfont.Font(family="Segoe UI", size=11, weight="bold")
        self.font_normal = tkfont.Font(family="Consolas", size=9)
        self.font_small = tkfont.Font(family="Consolas", size=8)
        self.font_label = tkfont.Font(family="Segoe UI", size=9)
        self.font_btn = tkfont.Font(family="Segoe UI", size=9, weight="bold")

        # Variables
        self.simulator = None
        self.auto_running = False
        self.speed_ms = 300  # ms entre ticks automáticos

        # Configurar estilo ttk
        self._configurar_estilos()

        # Crear interfaz
        self._crear_interfaz()

    def _configurar_estilos(self):
        """Configura los estilos de ttk."""
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Dark.TFrame", background=BG_DARK)
        style.configure("Panel.TFrame", background=BG_PANEL)
        style.configure("Card.TFrame", background=BG_CARD)

        style.configure("Dark.TLabel", background=BG_DARK, foreground=TEXT_PRIMARY,
                        font=("Segoe UI", 9))
        style.configure("Panel.TLabel", background=BG_PANEL, foreground=TEXT_PRIMARY,
                        font=("Segoe UI", 9))
        style.configure("Title.TLabel", background=BG_DARK, foreground=ACCENT_LIGHT,
                        font=("Segoe UI", 14, "bold"))
        style.configure("Subtitle.TLabel", background=BG_PANEL, foreground=ACCENT_LIGHT,
                        font=("Segoe UI", 11, "bold"))
        style.configure("Card.TLabel", background=BG_CARD, foreground=TEXT_PRIMARY,
                        font=("Segoe UI", 9))
        style.configure("Stat.TLabel", background=BG_CARD, foreground=GREEN,
                        font=("Consolas", 12, "bold"))

        style.configure("Accent.TButton", background=ACCENT, foreground="white",
                        font=("Segoe UI", 9, "bold"), padding=(10, 5))
        style.map("Accent.TButton",
                  background=[("active", ACCENT_LIGHT), ("disabled", TEXT_MUTED)])

        style.configure("Green.TButton", background=GREEN, foreground=BG_DARK,
                        font=("Segoe UI", 9, "bold"), padding=(10, 5))
        style.map("Green.TButton",
                  background=[("active", "#00b894"), ("disabled", TEXT_MUTED)])

        style.configure("Red.TButton", background=RED, foreground="white",
                        font=("Segoe UI", 9, "bold"), padding=(10, 5))
        style.map("Red.TButton",
                  background=[("active", "#d63031"), ("disabled", TEXT_MUTED)])

        # Treeview
        style.configure("Dark.Treeview",
                        background=BG_CARD, foreground=TEXT_PRIMARY,
                        fieldbackground=BG_CARD, borderwidth=0,
                        font=("Consolas", 9), rowheight=22)
        style.configure("Dark.Treeview.Heading",
                        background=BG_INPUT, foreground=ACCENT_LIGHT,
                        font=("Segoe UI", 9, "bold"), borderwidth=0)
        style.map("Dark.Treeview",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", "white")])

        # Combobox
        style.configure("Dark.TCombobox",
                        fieldbackground=BG_INPUT, background=BG_INPUT,
                        foreground=TEXT_PRIMARY, arrowcolor=ACCENT_LIGHT,
                        font=("Segoe UI", 9))
        style.map("Dark.TCombobox",
                  fieldbackground=[("readonly", BG_INPUT)],
                  foreground=[("readonly", TEXT_PRIMARY)])

        # Scale
        style.configure("Dark.Horizontal.TScale", background=BG_PANEL,
                        troughcolor=BG_INPUT, sliderlength=20)

        # Labelframe
        style.configure("Dark.TLabelframe", background=BG_PANEL,
                        foreground=ACCENT_LIGHT, borderwidth=1,
                        font=("Segoe UI", 10, "bold"))
        style.configure("Dark.TLabelframe.Label", background=BG_PANEL,
                        foreground=ACCENT_LIGHT, font=("Segoe UI", 10, "bold"))

    def _crear_interfaz(self):
        """Crea toda la interfaz gráfica."""
        # Frame principal
        self.main_frame = tk.Frame(self.root, bg=BG_DARK)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # ── TÍTULO ──
        title_frame = tk.Frame(self.main_frame, bg=BG_DARK)
        title_frame.pack(fill=tk.X, padx=5, pady=(5, 10))
        tk.Label(title_frame, text="⚙  SIMULADOR DE SISTEMA OPERATIVO",
                 font=self.font_title, bg=BG_DARK, fg=ACCENT_LIGHT).pack(side=tk.LEFT)
        tk.Label(title_frame, text="Gestión de Memoria Paginada",
                 font=self.font_label, bg=BG_DARK, fg=TEXT_SECONDARY).pack(side=tk.LEFT, padx=15)

        # ── PANEL SUPERIOR: Configuración + Controles + CPU ──
        top_frame = tk.Frame(self.main_frame, bg=BG_DARK)
        top_frame.pack(fill=tk.X, padx=5, pady=(0, 5))

        self._crear_panel_config(top_frame)
        self._crear_panel_controles(top_frame)
        self._crear_panel_cpu(top_frame)

        # ── PANEL CENTRAL: Colas + RAM + Tabla ──
        center_frame = tk.Frame(self.main_frame, bg=BG_DARK)
        center_frame.pack(fill=tk.BOTH, expand=True, padx=5)

        # Izquierda: Colas
        left_frame = tk.Frame(center_frame, bg=BG_DARK)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 3))
        self._crear_panel_colas(left_frame)

        # Centro: RAM + Disco
        mid_frame = tk.Frame(center_frame, bg=BG_DARK)
        mid_frame.pack(side=tk.LEFT, fill=tk.BOTH, padx=3, expand=True)
        self._crear_panel_ram(mid_frame)
        self._crear_panel_disco(mid_frame)

        # Derecha: Tabla de páginas + Log
        right_frame = tk.Frame(center_frame, bg=BG_DARK)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(3, 0))
        self._crear_panel_tabla_paginas(right_frame)
        self._crear_panel_log(right_frame)

    # ═══════════════════════════════════════════════════════════
    # PANELES DE CONFIGURACIÓN
    # ═══════════════════════════════════════════════════════════

    def _crear_panel_config(self, parent):
        """Panel de configuración de algoritmos."""
        frame = tk.LabelFrame(parent, text="  ⚡ Configuración  ", font=self.font_subtitle,
                              bg=BG_PANEL, fg=ACCENT_LIGHT, bd=1, relief=tk.GROOVE,
                              highlightbackground=BORDER_COLOR)
        frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5), ipadx=10, ipady=5)

        # Algoritmo de planificación
        tk.Label(frame, text="Algoritmo Planificación:", font=self.font_label,
                 bg=BG_PANEL, fg=TEXT_SECONDARY).grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.var_algoritmo = tk.StringVar(value="FCFS")
        combo_alg = ttk.Combobox(frame, textvariable=self.var_algoritmo,
                                 values=["FCFS", "SJF", "RR", "PRIORIDADES"],
                                 state="readonly", style="Dark.TCombobox", width=15)
        combo_alg.grid(row=0, column=1, padx=5, pady=2)

        # Algoritmo de reemplazo
        tk.Label(frame, text="Reemplazo de Página:", font=self.font_label,
                 bg=BG_PANEL, fg=TEXT_SECONDARY).grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.var_reemplazo = tk.StringVar(value="FIFO")
        combo_reemp = ttk.Combobox(frame, textvariable=self.var_reemplazo,
                                   values=["FIFO", "SEGUNDA_OPORTUNIDAD"],
                                   state="readonly", style="Dark.TCombobox", width=15)
        combo_reemp.grid(row=1, column=1, padx=5, pady=2)

        # Quantum
        tk.Label(frame, text="Quantum (RR):", font=self.font_label,
                 bg=BG_PANEL, fg=TEXT_SECONDARY).grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.var_quantum = tk.IntVar(value=5)
        tk.Spinbox(frame, from_=1, to=50, textvariable=self.var_quantum, width=5,
                   bg=BG_INPUT, fg=TEXT_PRIMARY, font=self.font_normal,
                   buttonbackground=BG_INPUT, insertbackground=TEXT_PRIMARY).grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)

        # Umbral X
        tk.Label(frame, text="Umbral Largo Plazo (X):", font=self.font_label,
                 bg=BG_PANEL, fg=TEXT_SECONDARY).grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        self.var_umbral = tk.IntVar(value=300)
        tk.Spinbox(frame, from_=50, to=2000, textvariable=self.var_umbral, width=5,
                   bg=BG_INPUT, fg=TEXT_PRIMARY, font=self.font_normal,
                   buttonbackground=BG_INPUT, insertbackground=TEXT_PRIMARY).grid(row=3, column=1, sticky=tk.W, padx=5, pady=2)

        # Expropiativo
        self.var_expropiativo = tk.BooleanVar(value=False)
        tk.Checkbutton(frame, text="Expropiativo", variable=self.var_expropiativo,
                       bg=BG_PANEL, fg=TEXT_PRIMARY, selectcolor=BG_INPUT,
                       activebackground=BG_PANEL, activeforeground=TEXT_PRIMARY,
                       font=self.font_label).grid(row=4, column=0, columnspan=2, sticky=tk.W, padx=5, pady=2)

        # Botón iniciar SO
        btn_iniciar = tk.Button(frame, text="🚀 INICIAR SO", font=self.font_btn,
                                bg=ACCENT, fg="white", activebackground=ACCENT_LIGHT,
                                bd=0, padx=15, pady=5, cursor="hand2",
                                command=self._iniciar_so)
        btn_iniciar.grid(row=5, column=0, columnspan=2, pady=(10, 5), padx=5, sticky=tk.EW)

    def _crear_panel_controles(self, parent):
        """Panel de controles de simulación y creación de procesos."""
        frame = tk.LabelFrame(parent, text="  🎮 Controles  ", font=self.font_subtitle,
                              bg=BG_PANEL, fg=ACCENT_LIGHT, bd=1, relief=tk.GROOVE,
                              highlightbackground=BORDER_COLOR)
        frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, ipadx=10, ipady=5)

        # Crear proceso manual
        tk.Label(frame, text="Tamaño proceso (KB):", font=self.font_label,
                 bg=BG_PANEL, fg=TEXT_SECONDARY).grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.var_tamano = tk.IntVar(value=128)
        tk.Spinbox(frame, from_=32, to=1024, increment=32, textvariable=self.var_tamano,
                   width=6, bg=BG_INPUT, fg=TEXT_PRIMARY, font=self.font_normal,
                   buttonbackground=BG_INPUT, insertbackground=TEXT_PRIMARY).grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)

        btn_crear = tk.Button(frame, text="➕ Crear Proceso", font=self.font_btn,
                              bg=GREEN, fg=BG_DARK, activebackground="#00b894",
                              bd=0, padx=10, pady=4, cursor="hand2",
                              command=self._crear_proceso_manual)
        btn_crear.grid(row=1, column=0, columnspan=2, pady=3, padx=5, sticky=tk.EW)

        btn_20 = tk.Button(frame, text="📦 20 Procesos Aleatorios", font=self.font_btn,
                           bg=ORANGE, fg=BG_DARK, activebackground="#e17055",
                           bd=0, padx=10, pady=4, cursor="hand2",
                           command=self._crear_20_procesos)
        btn_20.grid(row=2, column=0, columnspan=2, pady=3, padx=5, sticky=tk.EW)

        # Separador
        tk.Frame(frame, bg=BORDER_COLOR, height=1).grid(row=3, column=0, columnspan=2,
                                                         sticky=tk.EW, padx=5, pady=8)

        # Controles de simulación
        btn_step = tk.Button(frame, text="⏭ Step (1 Tick)", font=self.font_btn,
                             bg=ACCENT, fg="white", activebackground=ACCENT_LIGHT,
                             bd=0, padx=10, pady=4, cursor="hand2",
                             command=self._step)
        btn_step.grid(row=4, column=0, columnspan=2, pady=3, padx=5, sticky=tk.EW)

        self.btn_auto = tk.Button(frame, text="▶ Auto", font=self.font_btn,
                                  bg=GREEN, fg=BG_DARK, activebackground="#00b894",
                                  bd=0, padx=10, pady=4, cursor="hand2",
                                  command=self._toggle_auto)
        self.btn_auto.grid(row=5, column=0, columnspan=2, pady=3, padx=5, sticky=tk.EW)

        # Velocidad
        tk.Label(frame, text="Velocidad (ms):", font=self.font_label,
                 bg=BG_PANEL, fg=TEXT_SECONDARY).grid(row=6, column=0, sticky=tk.W, padx=5, pady=2)
        self.var_speed = tk.IntVar(value=300)
        speed_spin = tk.Spinbox(frame, from_=50, to=2000, increment=50,
                                textvariable=self.var_speed, width=6,
                                bg=BG_INPUT, fg=TEXT_PRIMARY, font=self.font_normal,
                                buttonbackground=BG_INPUT, insertbackground=TEXT_PRIMARY)
        speed_spin.grid(row=6, column=1, sticky=tk.W, padx=5, pady=2)

        # Reset
        btn_reset = tk.Button(frame, text="🔄 Reset", font=self.font_btn,
                              bg=RED, fg="white", activebackground="#d63031",
                              bd=0, padx=10, pady=4, cursor="hand2",
                              command=self._reset)
        btn_reset.grid(row=7, column=0, columnspan=2, pady=(8, 3), padx=5, sticky=tk.EW)

    def _crear_panel_cpu(self, parent):
        """Panel de la CPU."""
        frame = tk.LabelFrame(parent, text="  🖥  CPU  ", font=self.font_subtitle,
                              bg=BG_PANEL, fg=ACCENT_LIGHT, bd=1, relief=tk.GROOVE,
                              highlightbackground=BORDER_COLOR)
        frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, ipadx=10, ipady=5)

        # Info CPU
        info_frame = tk.Frame(frame, bg=BG_PANEL)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.lbl_ticks = tk.Label(info_frame, text="Ticks: 0", font=("Consolas", 16, "bold"),
                                  bg=BG_PANEL, fg=GREEN)
        self.lbl_ticks.pack(anchor=tk.W, pady=2)

        self.lbl_pc = tk.Label(info_frame, text="PC: —", font=("Consolas", 12),
                               bg=BG_PANEL, fg=CYAN)
        self.lbl_pc.pack(anchor=tk.W, pady=2)

        self.lbl_proceso_cpu = tk.Label(info_frame, text="Proceso: —", font=("Consolas", 12),
                                         bg=BG_PANEL, fg=YELLOW)
        self.lbl_proceso_cpu.pack(anchor=tk.W, pady=2)

        self.lbl_pagina_cpu = tk.Label(info_frame, text="Página: —", font=("Consolas", 10),
                                        bg=BG_PANEL, fg=TEXT_SECONDARY)
        self.lbl_pagina_cpu.pack(anchor=tk.W, pady=2)

        self.lbl_burst_cpu = tk.Label(info_frame, text="Burst rest: —", font=("Consolas", 10),
                                       bg=BG_PANEL, fg=TEXT_SECONDARY)
        self.lbl_burst_cpu.pack(anchor=tk.W, pady=2)

        self.lbl_quantum_cpu = tk.Label(info_frame, text="Quantum rest: —", font=("Consolas", 10),
                                         bg=BG_PANEL, fg=ORANGE)
        self.lbl_quantum_cpu.pack(anchor=tk.W, pady=2)

        self.lbl_algoritmo = tk.Label(info_frame, text="Algoritmo: —", font=("Consolas", 10),
                                       bg=BG_PANEL, fg=ACCENT_LIGHT)
        self.lbl_algoritmo.pack(anchor=tk.W, pady=2)

        self.lbl_ram_uso = tk.Label(info_frame, text="RAM: —", font=("Consolas", 10),
                                     bg=BG_PANEL, fg=TEXT_SECONDARY)
        self.lbl_ram_uso.pack(anchor=tk.W, pady=2)

    # ═══════════════════════════════════════════════════════════
    # PANELES DE COLAS
    # ═══════════════════════════════════════════════════════════

    def _crear_panel_colas(self, parent):
        """Panel con las 8 colas del sistema."""
        frame = tk.LabelFrame(parent, text="  📋 Colas del Sistema  ", font=self.font_subtitle,
                              bg=BG_PANEL, fg=ACCENT_LIGHT, bd=1, relief=tk.GROOVE,
                              highlightbackground=BORDER_COLOR)
        frame.pack(fill=tk.BOTH, expand=True)

        # Notebook con pestañas para las colas
        self.notebook_colas = ttk.Notebook(frame)
        self.notebook_colas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Estilo del notebook
        style = ttk.Style()
        style.configure("TNotebook", background=BG_PANEL, borderwidth=0)
        style.configure("TNotebook.Tab", background=BG_INPUT, foreground=TEXT_SECONDARY,
                        font=("Segoe UI", 8, "bold"), padding=(8, 4))
        style.map("TNotebook.Tab",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", "white")])

        colas_info = [
            ("Totales", "cola_totales"),
            ("Listos", "cola_listos"),
            ("Teclado", "cola_teclado"),
            ("Impresora", "cola_impresora"),
            ("Disco", "cola_disco"),
            ("Monitor", "cola_monitor"),
            ("Audífonos", "cola_audifonos"),
            ("Finalizados", "cola_finalizados"),
        ]

        self.trees_colas = {}

        for nombre, key in colas_info:
            tab = tk.Frame(self.notebook_colas, bg=BG_CARD)
            self.notebook_colas.add(tab, text=f" {nombre} ")

            tree = ttk.Treeview(tab, columns=("pid", "tam", "burst_t", "burst_r", "estado", "pags"),
                                show="headings", style="Dark.Treeview", height=8)
            tree.heading("pid", text="PID")
            tree.heading("tam", text="Tam(KB)")
            tree.heading("burst_t", text="Burst T")
            tree.heading("burst_r", text="Burst R")
            tree.heading("estado", text="Estado")
            tree.heading("pags", text="Págs")

            tree.column("pid", width=45, anchor=tk.CENTER)
            tree.column("tam", width=60, anchor=tk.CENTER)
            tree.column("burst_t", width=55, anchor=tk.CENTER)
            tree.column("burst_r", width=55, anchor=tk.CENTER)
            tree.column("estado", width=75, anchor=tk.CENTER)
            tree.column("pags", width=40, anchor=tk.CENTER)

            scroll = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=scroll.set)
            tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scroll.pack(side=tk.RIGHT, fill=tk.Y)

            self.trees_colas[key] = tree

    # ═══════════════════════════════════════════════════════════
    # PANEL RAM
    # ═══════════════════════════════════════════════════════════

    def _crear_panel_ram(self, parent):
        """Panel de la RAM con visualización de marcos."""
        frame = tk.LabelFrame(parent, text="  💾 RAM (1024 KB = 32 Marcos)  ",
                              font=self.font_subtitle, bg=BG_PANEL, fg=ACCENT_LIGHT,
                              bd=1, relief=tk.GROOVE, highlightbackground=BORDER_COLOR)
        frame.pack(fill=tk.BOTH, expand=True, pady=(0, 3))

        # Canvas para los marcos
        canvas_frame = tk.Frame(frame, bg=BG_PANEL)
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.ram_canvas = tk.Canvas(canvas_frame, bg=BG_CARD, highlightthickness=0,
                                    height=200)
        self.ram_canvas.pack(fill=tk.BOTH, expand=True)

        self.marco_rects = []
        self.marco_labels = []

    def _dibujar_ram(self):
        """Dibuja los marcos de la RAM en el canvas."""
        self.ram_canvas.delete("all")
        self.marco_rects.clear()
        self.marco_labels.clear()

        canvas_w = self.ram_canvas.winfo_width()
        canvas_h = self.ram_canvas.winfo_height()
        if canvas_w < 50 or canvas_h < 50:
            return

        cols = 8
        rows = 4
        pad = 4
        cell_w = (canvas_w - pad * (cols + 1)) / cols
        cell_h = (canvas_h - pad * (rows + 1)) / rows

        for i in range(32):
            row = i // cols
            col = i % cols
            x1 = pad + col * (cell_w + pad)
            y1 = pad + row * (cell_h + pad)
            x2 = x1 + cell_w
            y2 = y1 + cell_h

            marco = None
            color = BG_INPUT
            texto = f"M{i}\nLibre"

            if self.simulator and self.simulator.ram.marcos[i] is not None:
                pagina = self.simulator.ram.marcos[i]
                # Generar color basado en PID
                hue = (pagina.pid * 47) % 360
                color = self._hsl_to_hex(hue, 60, 35)
                texto = f"M{i}\nP{pagina.pid}\npág{pagina.numero_pagina}"

            rect = self.ram_canvas.create_rectangle(x1, y1, x2, y2, fill=color,
                                                      outline=BORDER_COLOR, width=1)
            label = self.ram_canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2,
                                                 text=texto, fill=TEXT_PRIMARY,
                                                 font=("Consolas", 7), justify=tk.CENTER)
            self.marco_rects.append(rect)
            self.marco_labels.append(label)

    @staticmethod
    def _hsl_to_hex(h, s, l):
        """Convierte HSL a hex."""
        s /= 100
        l /= 100
        c = (1 - abs(2 * l - 1)) * s
        x = c * (1 - abs((h / 60) % 2 - 1))
        m = l - c / 2
        if h < 60:
            r, g, b = c, x, 0
        elif h < 120:
            r, g, b = x, c, 0
        elif h < 180:
            r, g, b = 0, c, x
        elif h < 240:
            r, g, b = 0, x, c
        elif h < 300:
            r, g, b = x, 0, c
        else:
            r, g, b = c, 0, x
        r, g, b = int((r + m) * 255), int((g + m) * 255), int((b + m) * 255)
        return f"#{r:02x}{g:02x}{b:02x}"

    # ═══════════════════════════════════════════════════════════
    # PANEL DISCO
    # ═══════════════════════════════════════════════════════════

    def _crear_panel_disco(self, parent):
        """Panel de páginas en disco."""
        frame = tk.LabelFrame(parent, text="  💿 Disco (Páginas no en RAM)  ",
                              font=self.font_subtitle, bg=BG_PANEL, fg=ACCENT_LIGHT,
                              bd=1, relief=tk.GROOVE, highlightbackground=BORDER_COLOR)
        frame.pack(fill=tk.BOTH, expand=True, pady=(3, 0))

        self.tree_disco = ttk.Treeview(frame,
                                        columns=("pid", "pag", "tam", "burst_r", "ref"),
                                        show="headings", style="Dark.Treeview", height=5)
        self.tree_disco.heading("pid", text="PID")
        self.tree_disco.heading("pag", text="Página")
        self.tree_disco.heading("tam", text="Tam(KB)")
        self.tree_disco.heading("burst_r", text="Burst R")
        self.tree_disco.heading("ref", text="Bit Ref")

        self.tree_disco.column("pid", width=45, anchor=tk.CENTER)
        self.tree_disco.column("pag", width=55, anchor=tk.CENTER)
        self.tree_disco.column("tam", width=55, anchor=tk.CENTER)
        self.tree_disco.column("burst_r", width=55, anchor=tk.CENTER)
        self.tree_disco.column("ref", width=50, anchor=tk.CENTER)

        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.tree_disco.yview)
        self.tree_disco.configure(yscrollcommand=scroll.set)
        self.tree_disco.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

    # ═══════════════════════════════════════════════════════════
    # PANEL TABLA DE PÁGINAS
    # ═══════════════════════════════════════════════════════════

    def _crear_panel_tabla_paginas(self, parent):
        """Panel de la tabla de páginas."""
        frame = tk.LabelFrame(parent, text="  📑 Tabla de Páginas  ",
                              font=self.font_subtitle, bg=BG_PANEL, fg=ACCENT_LIGHT,
                              bd=1, relief=tk.GROOVE, highlightbackground=BORDER_COLOR)
        frame.pack(fill=tk.BOTH, expand=True, pady=(0, 3))

        self.tree_tabla = ttk.Treeview(frame,
                                        columns=("pid", "pag", "marco", "validez", "ref", "burst_t", "burst_r", "ints"),
                                        show="headings", style="Dark.Treeview", height=10)
        self.tree_tabla.heading("pid", text="PID")
        self.tree_tabla.heading("pag", text="Pág")
        self.tree_tabla.heading("marco", text="Marco")
        self.tree_tabla.heading("validez", text="Validez")
        self.tree_tabla.heading("ref", text="Ref")
        self.tree_tabla.heading("burst_t", text="B.Total")
        self.tree_tabla.heading("burst_r", text="B.Rest")
        self.tree_tabla.heading("ints", text="Ints")

        for col in ("pid", "pag", "marco", "validez", "ref", "burst_t", "burst_r", "ints"):
            self.tree_tabla.column(col, width=50, anchor=tk.CENTER)

        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.tree_tabla.yview)
        self.tree_tabla.configure(yscrollcommand=scroll.set)
        self.tree_tabla.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

    # ═══════════════════════════════════════════════════════════
    # PANEL LOG
    # ═══════════════════════════════════════════════════════════

    def _crear_panel_log(self, parent):
        """Panel de log de eventos."""
        frame = tk.LabelFrame(parent, text="  📜 Log de Eventos  ",
                              font=self.font_subtitle, bg=BG_PANEL, fg=ACCENT_LIGHT,
                              bd=1, relief=tk.GROOVE, highlightbackground=BORDER_COLOR)
        frame.pack(fill=tk.BOTH, expand=True, pady=(3, 0))

        self.text_log = tk.Text(frame, bg=BG_CARD, fg=TEXT_PRIMARY,
                                font=self.font_small, bd=0, wrap=tk.WORD,
                                insertbackground=TEXT_PRIMARY, height=8)
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.text_log.yview)
        self.text_log.configure(yscrollcommand=scroll.set)
        self.text_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, pady=5)

        # Configurar tags de colores
        self.text_log.tag_configure("page_fault", foreground=RED)
        self.text_log.tag_configure("io", foreground=ORANGE)
        self.text_log.tag_configure("finalizado", foreground=TEXT_MUTED)
        self.text_log.tag_configure("admitido", foreground=GREEN)
        self.text_log.tag_configure("quantum", foreground=YELLOW)
        self.text_log.tag_configure("normal", foreground=TEXT_SECONDARY)

    # ═══════════════════════════════════════════════════════════
    # LÓGICA DE CONTROL
    # ═══════════════════════════════════════════════════════════

    def _iniciar_so(self):
        """Inicializa el simulador con la configuración seleccionada."""
        if self.simulator:
            if not messagebox.askyesno("Reiniciar", "¿Desea reiniciar el simulador?"):
                return

        self.simulator = Simulator(
            algoritmo_planificacion=self.var_algoritmo.get(),
            algoritmo_reemplazo=self.var_reemplazo.get(),
            quantum=self.var_quantum.get(),
            umbral_x=self.var_umbral.get(),
            expropiativo=self.var_expropiativo.get(),
        )

        self.auto_running = False
        self.btn_auto.configure(text="▶ Auto", bg=GREEN, fg=BG_DARK)

        # Limpiar log
        self.text_log.delete("1.0", tk.END)
        self._log_gui("Sistema Operativo iniciado")
        self._log_gui(f"  Algoritmo: {self.var_algoritmo.get()}")
        self._log_gui(f"  Reemplazo: {self.var_reemplazo.get()}")
        self._log_gui(f"  Quantum: {self.var_quantum.get()}")
        self._log_gui(f"  Umbral X: {self.var_umbral.get()}")
        self._log_gui(f"  Expropiativo: {self.var_expropiativo.get()}")
        self._log_gui("─" * 40)

        self._actualizar_vista()

    def _crear_proceso_manual(self):
        """Crea un proceso con el tamaño especificado."""
        if not self.simulator:
            messagebox.showwarning("Aviso", "Primero debe iniciar el SO.")
            return

        tamano = self.var_tamano.get()
        if tamano < 1:
            messagebox.showerror("Error", "El tamaño debe ser mayor a 0.")
            return

        proceso = Proceso(tamano_kb=tamano)
        self.simulator.agregar_proceso(proceso)
        self._log_gui(f"Proceso P{proceso.pid} creado manualmente ({tamano} KB, burst={proceso.burst_total})")
        self._actualizar_vista()

    def _crear_20_procesos(self):
        """Crea 20 procesos aleatorios."""
        if not self.simulator:
            messagebox.showwarning("Aviso", "Primero debe iniciar el SO.")
            return

        procesos = self.simulator.agregar_procesos_aleatorios(20)
        self._log_gui(f"20 procesos aleatorios creados")
        self._actualizar_vista()

    def _step(self):
        """Ejecuta un tick del simulador."""
        if not self.simulator:
            messagebox.showwarning("Aviso", "Primero debe iniciar el SO.")
            return

        eventos = self.simulator.step()
        for evento in eventos:
            self._log_gui(evento)

        self._actualizar_vista()

    def _toggle_auto(self):
        """Alterna entre ejecución automática y manual."""
        if not self.simulator:
            messagebox.showwarning("Aviso", "Primero debe iniciar el SO.")
            return

        self.auto_running = not self.auto_running
        if self.auto_running:
            self.btn_auto.configure(text="⏸ Pausar", bg=RED, fg="white")
            self._auto_step()
        else:
            self.btn_auto.configure(text="▶ Auto", bg=GREEN, fg=BG_DARK)

    def _auto_step(self):
        """Ejecuta ticks automáticamente."""
        if not self.auto_running or not self.simulator:
            return

        if not self.simulator.hay_procesos_pendientes():
            self.auto_running = False
            self.btn_auto.configure(text="▶ Auto", bg=GREEN, fg=BG_DARK)
            self._log_gui("═══ Todos los procesos han sido completados ═══")
            self._actualizar_vista()
            return

        eventos = self.simulator.step()
        for evento in eventos:
            self._log_gui(evento)

        self._actualizar_vista()
        self.speed_ms = self.var_speed.get()
        self.root.after(self.speed_ms, self._auto_step)

    def _reset(self):
        """Reinicia todo el simulador."""
        if self.simulator:
            self.auto_running = False
            self.btn_auto.configure(text="▶ Auto", bg=GREEN, fg=BG_DARK)
            self.simulator.reset()
            self.text_log.delete("1.0", tk.END)
            self._log_gui("Sistema reiniciado")
            self._actualizar_vista()

    # ═══════════════════════════════════════════════════════════
    # ACTUALIZACIÓN DE VISTA
    # ═══════════════════════════════════════════════════════════

    def _actualizar_vista(self):
        """Actualiza todos los componentes visuales."""
        if not self.simulator:
            return

        self._actualizar_cpu()
        self._actualizar_colas()
        self._actualizar_ram()
        self._actualizar_tabla_paginas()
        self._actualizar_disco()

    def _actualizar_cpu(self):
        """Actualiza el panel de la CPU."""
        sim = self.simulator
        self.lbl_ticks.configure(text=f"Ticks: {sim.cpu.ticks}")
        self.lbl_pc.configure(text=f"PC: {sim.cpu.program_counter}")

        if sim.proceso_ejecutando:
            p = sim.proceso_ejecutando
            pag = p.obtener_pagina_actual()
            self.lbl_proceso_cpu.configure(text=f"Proceso: P{p.pid} ({p.tamano}KB)")
            if pag:
                self.lbl_pagina_cpu.configure(text=f"Página: {pag.numero_pagina} (burst_r={pag.burst_restante_pag})")
            else:
                self.lbl_pagina_cpu.configure(text="Página: —")
            self.lbl_burst_cpu.configure(text=f"Burst rest: {p.burst_restante}/{p.burst_total}")
        else:
            self.lbl_proceso_cpu.configure(text="Proceso: — (IDLE)")
            self.lbl_pagina_cpu.configure(text="Página: —")
            self.lbl_burst_cpu.configure(text="Burst rest: —")

        if sim.medium_term.algoritmo == "RR":
            self.lbl_quantum_cpu.configure(text=f"Quantum rest: {sim.medium_term.quantum_restante}/{sim.medium_term.quantum}")
        else:
            self.lbl_quantum_cpu.configure(text=f"Quantum rest: N/A")

        self.lbl_algoritmo.configure(text=f"Alg: {sim.algoritmo_planificacion} | Reemp: {sim.algoritmo_reemplazo}")
        libre = sim.ram.get_marcos_libres()
        self.lbl_ram_uso.configure(text=f"RAM: {32 - libre}/32 marcos ({(32 - libre) * 32}KB/{1024}KB)")

    def _actualizar_colas(self):
        """Actualiza todas las colas."""
        sim = self.simulator

        cola_map = {
            "cola_totales": sim.queues.cola_totales,
            "cola_listos": sim.queues.cola_listos,
            "cola_teclado": sim.queues.cola_teclado,
            "cola_impresora": sim.queues.cola_impresora,
            "cola_disco": sim.queues.cola_disco,
            "cola_monitor": sim.queues.cola_monitor,
            "cola_audifonos": sim.queues.cola_audifonos,
            "cola_finalizados": sim.queues.cola_finalizados,
        }

        for key, cola in cola_map.items():
            tree = self.trees_colas[key]
            tree.delete(*tree.get_children())
            for proceso in cola:
                tree.insert("", tk.END, values=(
                    f"P{proceso.pid}",
                    proceso.tamano,
                    proceso.burst_total,
                    proceso.burst_restante,
                    proceso.estado,
                    len(proceso.paginas),
                ))

    def _actualizar_ram(self):
        """Actualiza la visualización de la RAM."""
        self._dibujar_ram()

    def _actualizar_tabla_paginas(self):
        """Actualiza la tabla de páginas."""
        self.tree_tabla.delete(*self.tree_tabla.get_children())
        if not self.simulator:
            return

        entradas = self.simulator.page_table.get_todas_las_entradas()
        for pid, pagina in entradas:
            marco_str = str(pagina.marco_asignado) if pagina.marco_asignado is not None else "—"
            self.tree_tabla.insert("", tk.END, values=(
                f"P{pid}",
                pagina.numero_pagina,
                marco_str,
                pagina.bit_validez,
                pagina.bit_referencia,
                pagina.burst_total_pag,
                pagina.burst_restante_pag,
                pagina.cantidad_interrupciones_pag,
            ))

    def _actualizar_disco(self):
        """Actualiza la vista de páginas en disco."""
        self.tree_disco.delete(*self.tree_disco.get_children())
        if not self.simulator:
            return

        paginas_disco = self.simulator.page_table.get_paginas_en_disco()
        for pagina in paginas_disco:
            self.tree_disco.insert("", tk.END, values=(
                f"P{pagina.pid}",
                pagina.numero_pagina,
                pagina.tamano,
                pagina.burst_restante_pag,
                pagina.bit_referencia,
            ))

    def _log_gui(self, mensaje):
        """Agrega un mensaje al log visual con colores."""
        tag = "normal"
        msg_lower = mensaje.lower()
        if "page fault" in msg_lower or "page_fault" in msg_lower:
            tag = "page_fault"
        elif "e/s" in msg_lower or "io" in msg_lower:
            tag = "io"
        elif "finalizado" in msg_lower or "errado" in msg_lower:
            tag = "finalizado"
        elif "admitido" in msg_lower or "creado" in msg_lower:
            tag = "admitido"
        elif "quantum" in msg_lower:
            tag = "quantum"

        self.text_log.insert(tk.END, mensaje + "\n", tag)
        self.text_log.see(tk.END)


def run_app():
    """Ejecuta la aplicación."""
    root = tk.Tk()
    root.minsize(1200, 700)
    app = OSSimulatorApp(root)
    root.mainloop()
