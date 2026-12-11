import tkinter as tk
from tkinter import ttk 
from app.estilo import colores
from logica.tracking import ENCUADRES

class PanelConfiguracion(tk.Frame):
    def __init__(self, parent):
        self.al_cambiar_encuadre = None
        self.al_cambiar_formato = None
        super().__init__(parent, bg=colores["panel"])
        self._crear_tarjetas()
        self._crear_encuadre()
        self._crear_formato()
        self._crear_estado()
        self._crear_botones()
        self.set_activo(False)

    def _crear_tarjetas(self):
        tk.Label(
            self, 
            text="Configuracion",
            bg=colores["panel"],
            fg=colores["texto"],
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w", padx=16, pady=(16, 8))

        contenedor = tk.Frame(self, bg=colores["panel"])
        contenedor.pack(fill="x", padx=16)

        contenedor.grid_columnconfigure(0, weight=1)
        contenedor.grid_columnconfigure(1, weight=1)

        self.lbl_formato = self._crear_tarjeta(
            contenedor, 0, "Formato de salida", "9:16"
        )
        self.lbl_resolucion = self._crear_tarjeta(
            contenedor, 1, "Resolucion", "_"
        )

    def _crear_encuadre(self):
        tk.Label(
            self,
            text="encuadre",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=16, pady=(14,4))

        self.combo_encuadre = ttk.Combobox(
            self, 
            values=list(ENCUADRES.keys()),
            state="readonly",
            style="Config.TCombobox",
        )
        self.combo_encuadre.set("Hasta medio muslo")
        self.combo_encuadre.pack(fill="x", padx=16)
        self.combo_encuadre.bind(
            "<<ComboboxSelected>>",
            self._notificar_encuadre,
        )

    def _notificar_encuadre(self, event=None):
        if self.al_cambiar_encuadre is not None:
            self.al_cambiar_encuadre(self.combo_encuadre.get())

    def _crear_formato(self):
        tk.Label(
            self,
            text="formato de salida",
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=16, pady=(10, 4))

        self.combo_formato = ttk.Combobox(
            self,
            values=["16:9", "9:16"],
            state="readonly",
            style="Config.TCombobox",
        )
        self.combo_formato.set("9:16")
        self.combo_formato.pack(fill="x", padx=16)
        self.combo_formato.bind(
            "<<ComboboxSelected>>",
            self._notificar_formato,
        )

    def _notificar_formato(self, event=None):
        formato = self.combo_formato.get()
        self.lbl_formato.configure(text=formato)
        if self.al_cambiar_formato is not None:
            self.al_cambiar_formato(formato)

    def set_formato(self, formato):
        if formato not in ("16:9", "9:16"):
            formato = "16:9"
        self.combo_formato.set(formato)
        self.lbl_formato.configure(text=formato)


    def _crear_tarjeta(self, parent, columna, etiqueta, valor):
        tarjeta = tk.Frame(parent, bg=colores["panel_secundario"])
        tarjeta.grid(
            row=0,
            column=columna,
            sticky="nsew",
            padx=(0, 6) if columna == 0 else (6, 0),
        )

        tk.Label(
            tarjeta,
            text=etiqueta,
            bg=colores["panel_secundario"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=12, pady=(10, 0))

        valor_label = tk.Label(
            tarjeta,
            text=valor,
            bg=colores["panel_secundario"],
            fg=colores["texto"],
            font=("Segoe UI", 13, "bold"),
        )
        valor_label.pack(anchor="w", padx=12, pady=(2, 10))
        return valor_label

    def _crear_estado(self):
        contenedor = tk.Frame(self, bg=colores["panel"])
        contenedor.pack(fill="x", padx=16, pady=(16, 8))

        self.lbl_seguimiento = self._crear_fila(
            contenedor,
            "seguimiento Automatico",
            "Inactivov",
            colores["texto_secundario"],
        )
        self.lbl_modelo = self._crear_fila(
            contenedor,
            "Deteccion de expositor",
            "en espera",
            colores["texto_secundario"],
        )

        self.lbl_fps = self._crear_fila(
            contenedor,
            "Rendimiento",
            "0 FPS",
        )

        self.lbl_expositor = self._crear_fila(
            contenedor,
            "Expositor",
            "sin detectar",
            colores["texto_secundario"],
        )

        self.lbl_grabacion = self._crear_fila(
            contenedor,
            "Grabacion",
            "inactiva",
            colores["texto_secundario"],
        )
    
    def _crear_fila(self, parent, etiqueta, valor, color=None):
        fila = tk.Frame(parent, bg=colores["panel"])
        fila.pack(fill="x", pady=5)

        tk.Label(
            fila,
            text=etiqueta,
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 10),
        ).pack(side="left")

        badge = tk.Frame(fila, bg=colores["panel_secundario"])
        badge.pack(side="right")

        valor_label = tk.Label(
            badge,
            text=valor,
            bg=colores["panel_secundario"],
            fg=color or colores["texto"],
            font=("Segoe UI", 9, "bold"),
        )
        valor_label.pack(padx=8, pady=3)
        return valor_label

    def _crear_botones(self):
        contenedor = tk.Frame(self, bg=colores["panel"])
        contenedor.pack(side="bottom", fill="x", padx=16, pady=16)

        contenedor.grid_columnconfigure(0, weight=1)
        contenedor.grid_columnconfigure(1, weight=1)

        self.btn_iniciar = ttk.Button(
            contenedor,
            text="Iniciar seguimiento",
            style="Primario.TButton",
        )
        self.btn_iniciar.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.btn_detener = ttk.Button(
            contenedor,
            text="Detener",
            style="Secundario.TButton",
        )
        self.btn_detener.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        self.btn_grabar = ttk.Button(
            contenedor,
            text="● Grabar",
            style="Secundario.TButton",
        )
        self.btn_grabar.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(8,4),
        )

    def set_activo(self, activo):
        self.btn_iniciar.configure(
            state="disable" if activo else "normal"
        )
        self.btn_detener.configure(
            state="normal" if activo else "disable"
        )
        self.btn_grabar.configure(
            state="normal" if activo else "disable"
        )
        self.combo_formato.configure(
            state="disable" if activo else "readonly"
        )
        self.lbl_seguimiento.configure(
            text="Activo" if activo else "Inactivo",
            fg=colores["verde"] if activo else colores["texto_secundario"],
        )

    def set_modelo(self, estado):
        estados = {
            "cargando": ("cargando...", colores["amarillo"]),
            "listo": ("YOLO", colores["verde"]),
            "error": ("error", colores["rojo"]),
            "inactivo": ("en espera", colores["texto_secundario"]),
        }
        texto, color = estados.get(estado, estados["inactivo"])
        self.lbl_modelo.configure(text=texto, fg=color)
    
    def set_grabando(self, grabando, con_audio=True):
        self.btn_grabar.configure(
            text="■ Detener Grabacion" if grabando else "● Grabar"
        )

        if grabando:
            texto = "grabando + audio" if con_audio else "grabando sin audio"
            color = colores["rojo"] if con_audio else colores["amarillo"]
        else:
            texto = "inactiva"
            color = colores["texto_secundario"]

        self.lbl_grabacion.configure(text=texto, fg=color)

    def set_resolucion(self, ancho=None, alto=None):
        if ancho and alto:
            self.lbl_resolucion.configure(text=f"{ancho} x {alto}")
        else:
            self.lbl_resolucion.configure(text="_")

    def set_metricas(self, fps, detectando):
        self.lbl_fps.configure(text=f"{fps:.0f} FPS")

        if detectando:
            self.lbl_expositor.configure(
                text="detectado",
                fg=colores["verde"],
            )
        else:
            self.lbl_expositor.configure(
                text="sin detectar",
                fg=colores["texto_secundario"],
            )

    def set_procesando(self, procesando):
        if procesando:
            self.btn_iniciar.configure(state="disable")
            self.btn_detener.configure(state="disable")
            self.btn_grabar.configure(state="disable")
            self.combo_formato.configure(state="disable")
        else:
            self.set_activo(False)