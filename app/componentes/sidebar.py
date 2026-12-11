import tkinter as tk
from tkinter import ttk
from app.estilo import colores, dimensiones

class Sidebar(tk.Frame):
    def __init__(self, parent):
        super().__init__(
            parent,
            width=dimensiones["sidebar_ancho"],
            bg=colores["panel"],
        )
        self.pack_propagate(False)
        self._items = {}
        self.al_procesar_video = None
        self.al_elegir_expositor = None
        self._crear_logo()
        self._crear_navegacion()
        self._crear_expositor()
        self._crear_video()
        self._crear_pie()
        
    
    def _crear_logo(self):
        contenedor = tk.Frame(
        self, 
        bg=colores["panel"]
    )   
        contenedor.pack(
            fill="x",
            padx=18,
            pady=(24, 28)    
        )

        tk.Label(
            contenedor,
            text="◉",
            bg=colores["panel"],
            fg=colores["azul"],
            font=("Segoe UI", 20),
        ).pack(side="left")

        tk.Label(
            contenedor,
            text="Presenter",
            bg=colores["panel"],
            fg=colores["texto"],
            font=("Segoe UI", 14, "bold"),
        ).pack(side="left", padx=(8, 0))

    def _crear_navegacion(self):
        tk.Label(
            self,
            text="MENU",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", padx=22, pady=(0, 6))

        self._crear_item("▣", "Seguimiento")

    def _crear_item(self, icono, texto):
        fila = tk.Frame(self, bg=colores["azul"])
        fila.pack(fill="x", padx=10, pady=2)

        tk.Label( 
            fila,
            text=icono, 
            bg=colores["azul"],
            fg=colores["texto"], 
            font=("Segoe UI", 12)
        ).pack(side="left", padx=(12, 10), pady=10)

        tk.Label( 
            fila,
            text=texto,
            bg=colores["azul"],
            fg=colores["texto"],
            font=("Segoe UI", 11),
        ).pack(side="left")

    def _crear_expositor(self):
        tk.Label(
            self,
            text="EXPOSITOR",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", padx=22, pady=(18, 6))

        self.btn_expositor = ttk.Button(
            self,
            text="Elegir expositor",
            style="Secundario.TButton",
            state="disable",
            command=self._accion_expositor,
        )
        self.btn_expositor.pack(fill="x", padx=12)

        self.lbl_expositor = tk.Label(
            self,
            text="automático",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 8),
            anchor="w",
        )
        self.lbl_expositor.pack(fill="x", padx=12, pady=(4, 0))

    def _accion_expositor(self):
        if self.al_elegir_expositor is not None:
            self.al_elegir_expositor()

    def set_expositor_activo(self, activo):
        self.btn_expositor.configure(
            state="normal" if activo else "disable"
        )

    def set_modo_expositor(self, texto, color=None, boton=None):
        self.lbl_expositor.configure(
            text=texto,
            fg=color or colores["texto_secundario"],
        )
        if boton is not None:
            self.btn_expositor.configure(text=boton)
        
    def _crear_video(self):
        tk.Label(
            self,
            text="PROCESAR VIDEO",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", padx=22, pady=(22, 6))

        self.btn_video = ttk.Button(
            self, 
            text="Seleccionar video...",
            style="Secundario.TButton",
            command=self._accion_video
        )
        self.btn_video.pack(fill="x", padx=12)

        self.barra_video = ttk.Progressbar(
            self,
            mode="determinate",
            maximum=100,
            style="Video.Horizontal.TProgressbar",
        )
        self.barra_video.pack(fill="x", padx=12, pady=(10, 0))
        
        self.lbl_video = tk.Label(
            self,
            text="sin video seleccionado",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 8),
            anchor="w",
            justify="left",
            wraplength=190,
        )
        self.lbl_video.pack(fill="x", padx=12, pady=(5, 0))

    def _accion_video(self):
        if self.al_procesar_video is not None:
            self.al_procesar_video()

    def set_procesando(self, procesando):
        self.btn_video.configure(
            text=(
                "Cancelar procesamiento"
                if procesando
                else "Seleccionar video..."
            )
        )

    def set_progreso_video(self, progreso, texto=None, color=None):
        self.barra_video["value"] = max(0.0, min(progreso, 1.0)) * 100

        if texto is not None:
            self.lbl_video.configure(
                text=texto,
                fg=color or colores["texto_secundario"],
            )

    def _crear_pie(self):
        tk.Label(
            self,
            text="V0.1 Presenter",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 9),
        ).pack(side="bottom", pady=(0, 16))

        tk.Frame(
            self,
            bg=colores["borde"],
            height=1,
        ).pack(
            side="bottom",
            fill="x",
            padx=16,
            pady=(0, 12),
        )
