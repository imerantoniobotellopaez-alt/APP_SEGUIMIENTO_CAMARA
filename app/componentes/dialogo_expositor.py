import tkinter as tk
from tkinter import ttk

import cv2
from PIL import Image, ImageTk

from app.estilo import colores
from logica.tracking import elegir_por_punto


class DialogoExpositor(tk.Toplevel):
    def __init__(self, parent, frame, detecciones):
        super().__init__(parent)
        self.title("Selecciona al expositor")
        self.configure(bg=colores["panel"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.frame = frame
        self.detecciones = detecciones
        self.resultado = None
        self.modo = "cancelar"
        self._seleccion = None
        self._escala = 1.0
        self._imagen_tk = None

        self.protocol("WM_DELETE_WINDOW", self._cancelar)
        self._crear_interfaz()
        self._dibujar()

    def _crear_interfaz(self):
        alto, ancho = self.frame.shape[:2]
        max_ancho = 1000
        max_alto = 620
        self._escala = min(max_ancho / ancho, max_alto / alto, 1.0)

        ancho_vista = max(1, int(ancho * self._escala))
        alto_vista = max(1, int(alto * self._escala))

        self.canvas = tk.Canvas(
            self,
            width=ancho_vista,
            height=alto_vista,
            bg=colores["video_fondo"],
            highlightthickness=0,
            cursor="crosshair",
        )
        self.canvas.pack(padx=12, pady=(12, 6))
        self.canvas.bind("<Button-1>", self._clic)

        self.lbl_estado = tk.Label(
            self,
            text=(
                "Haz clic sobre el pastor (el expositor). "
                "Si no tiene recuadro, haz clic igualmente sobre él."
            ),
            bg=colores["panel"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 9),
            wraplength=max(300, ancho_vista),
            justify="left",
        )
        self.lbl_estado.pack(fill="x", padx=12)

        botones = tk.Frame(self, bg=colores["panel"])
        botones.pack(fill="x", padx=12, pady=10)

        self.btn_usar = ttk.Button(
            botones,
            text="Usar esta persona",
            style="Primario.TButton",
            state="disable",
            command=self._usar,
        )
        self.btn_usar.pack(side="right")

        ttk.Button(
            botones,
            text="Automático",
            style="Secundario.TButton",
            command=self._automatico,
        ).pack(side="right", padx=(0, 8))

        ttk.Button(
            botones,
            text="Cancelar",
            style="Secundario.TButton",
            command=self._cancelar,
        ).pack(side="left")

    def _dibujar(self):
        alto, ancho = self.frame.shape[:2]
        vista = cv2.resize(
            self.frame,
            (
                max(1, int(ancho * self._escala)),
                max(1, int(alto * self._escala)),
            ),
            interpolation=cv2.INTER_AREA,
        )

        for indice, deteccion in enumerate(self.detecciones, start=1):
            x1, y1, x2, y2 = deteccion[:4]
            x1 = int(x1 * self._escala)
            y1 = int(y1 * self._escala)
            x2 = int(x2 * self._escala)
            y2 = int(y2 * self._escala)

            cv2.rectangle(vista, (x1, y1), (x2, y2), (80, 200, 120), 2)
            cv2.putText(
                vista,
                str(indice),
                (x1 + 4, max(y1 + 18, 18)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (80, 200, 120),
                2,
            )

        if self._seleccion is not None:
            x1, y1, x2, y2 = self._seleccion
            x1 = int(x1 * self._escala)
            y1 = int(y1 * self._escala)
            x2 = int(x2 * self._escala)
            y2 = int(y2 * self._escala)
            cv2.rectangle(vista, (x1, y1), (x2, y2), (60, 60, 230), 3)

        rgb = cv2.cvtColor(vista, cv2.COLOR_BGR2RGB)
        imagen = Image.fromarray(rgb)
        self._imagen_tk = ImageTk.PhotoImage(imagen)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self._imagen_tk)

    def _clic(self, evento):
        punto = (
            evento.x / self._escala,
            evento.y / self._escala,
        )

        caja = elegir_por_punto(self.detecciones, punto)
        if caja is None:
            caja = self._caja_manual(punto)

        self._seleccion = caja
        self._dibujar()
        self.btn_usar.configure(state="normal")
        self.lbl_estado.configure(
            text="Persona seleccionada. Pulsa «Usar esta persona».",
            fg=colores["verde"],
        )

    def _caja_manual(self, punto):
        alto, ancho = self.frame.shape[:2]
        px, py = punto

        alto_caja = max(40.0, alto * 0.35)
        ancho_caja = max(20.0, alto_caja * 0.45)

        x1 = int(max(0, min(px - ancho_caja / 2, ancho - ancho_caja)))
        y1 = int(max(0, min(py - alto_caja / 2, alto - alto_caja)))
        x2 = int(min(ancho, x1 + ancho_caja))
        y2 = int(min(alto, y1 + alto_caja))

        return (x1, y1, x2, y2)

    def _usar(self):
        if self._seleccion is None:
            return
        self.resultado = self._seleccion
        self.modo = "manual"
        self.destroy()

    def _automatico(self):
        self.resultado = None
        self.modo = "auto"
        self.destroy()

    def _cancelar(self):
        self.resultado = None
        self.modo = "cancelar"
        self.destroy()
