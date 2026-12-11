import tkinter as tk
import cv2
from PIL import Image, ImageOps, ImageTk
from app.estilo import colores, dimensiones
from logica.tracking import ratio_formato


class _EventoRedimension:
    def __init__(self, width, height):
        self.width = width
        self.height = height


class PanelCamara(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=colores["panel"])
        self.image_tk = None
        self.al_hacer_clic = None
        self._frame_mostrado = None
        self._ajuste_actual = "fit"
        self.ratio = dimensiones["preview_ratio"]
        self._crear_area_video()

    def _crear_area_video(self):
        self.area_video = tk.Frame(self, 
            bg=colores["video_fondo"],
            highlightthickness=1,
            highlightbackground=colores["borde"],
        )
        self.area_video.place(
            relx=0.5, 
            rely=0.5, 
            anchor="center"
        )

        self.video_label = tk.Label(self.area_video, bg=colores["video_fondo"])
        self.video_label.place(x=0, y=0, relwidth=1, relheight=1)
        self.video_label.bind("<Button-1>", self._clic_video)

        self.bind("<Configure>", self._ajustar_ratio)
        self._crear_placeholder()
        self._crear_badge()
    
    def _crear_badge(self):
        self.badge_vivo = tk.Frame(
            self.area_video,
            bg=colores["panel_secundario"],
        )

        tk.Label(
            self.badge_vivo,
            text="●",
            bg=colores["panel_secundario"],
            fg=colores["rojo"],
            font=("Segoe UI", 8),
        ).pack(side="left", padx=(9,4), pady=4)

        tk.Label(
            self.badge_vivo,
            text="EN VIVO",
            bg=colores["panel_secundario"],
            fg=colores["texto"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", padx=(0, 10), pady=4)

    def _ajustar_ratio(self, evento):
        margen = dimensiones["padding"]
        ancho_disponible = evento.width - margen * 2
        alto_disponible = evento.height - margen * 2

        if ancho_disponible <= 0 or alto_disponible <= 0:
            return

        ancho = ancho_disponible
        alto = ancho / self.ratio

        if alto > alto_disponible:
            alto = alto_disponible
            ancho = alto * self.ratio

        self.area_video.place_configure(
            width=int(ancho),
            height=int(alto),
        )

    def set_formato(self, formato):
        ratio = ratio_formato(formato)
        if abs(ratio - self.ratio) < 1e-6:
            return

        self.ratio = ratio
        ancho = self.winfo_width()
        alto = self.winfo_height()
        if ancho > 1 and alto > 1:
            self._ajustar_ratio(
                _EventoRedimension(ancho, alto)
            )
    
    def _crear_placeholder(self):
        self.placeholder = tk.Frame(self.area_video, bg=colores["video_fondo"])
        self.placeholder.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            self.placeholder,
            text="▶",
            bg=colores["video_fondo"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 28),
        ).pack()

        tk.Label(
            self.placeholder,
            text="vista previa del seguimiento",
            bg=colores["video_fondo"],
            fg=colores["texto"],
            font=("Segoe UI", 12, "bold"),
        ).pack(pady=(8, 0))

        tk.Label(
            self.placeholder,
            text="video en tiempo real",
            bg=colores["video_fondo"],
            fg=colores["texto_secundario"],
            font=("Segoe UI", 9),
        ).pack(pady=(2, 0))

    def mostrar_frame(self, frame, caja=None, en_vivo=True, ajuste="fit"):
        ancho = self.area_video.winfo_width()
        alto = self.area_video.winfo_height()

        if ancho < 2 or alto < 2:
            return

        if caja is not None:
            frame = frame.copy()
            x1,y1,x2,y2 = caja
            cv2.rectangle(frame, (x1,y1), (x2,y2), (80, 200, 120), 2)
            cv2.putText(
                frame, "EXPOSITOR", (x1, max(y1 - 8, 14)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (80, 200, 120), 1,
            )

        self._frame_mostrado = frame
        self._ajuste_actual = ajuste

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        imagen = Image.fromarray(rgb)

        alto_f, ancho_f = frame.shape[:2]
        if ancho_f * alto_f > ancho * alto:
            metodo = Image.BILINEAR
        else:
            metodo = Image.LANCZOS

        if ajuste == "pad":
            imagen = ImageOps.pad(
                imagen,
                (ancho, alto),
                color=(0, 0, 0),
                method=metodo,
            )
            self.video_label.configure(cursor="crosshair")
        else:
            imagen = ImageOps.fit(imagen, (ancho, alto), metodo)
            self.video_label.configure(cursor="")

        self.image_tk = ImageTk.PhotoImage(imagen)
        self.video_label.configure(image=self.image_tk)

        if self.placeholder.winfo_ismapped():
            self.placeholder.place_forget()

        if en_vivo:
            if not self.badge_vivo.winfo_ismapped():
                self.badge_vivo.place(x=12, y=12)
                self.badge_vivo.lift()
        else:
            self.badge_vivo.place_forget

    def _clic_video(self, evento):
        if self.al_hacer_clic is None or self._frame_mostrado is None:
            return

        punto = self._mapear_clic(evento.x, evento.y)
        if punto is not None:
            self.al_hacer_clic(punto)

    def _mapear_clic(self, x, y):
        alto_f, ancho_f = self._frame_mostrado.shape[:2]
        ancho_d = self.area_video.winfo_width()
        alto_d = self.area_video.winfo_height()

        if ancho_f <= 0 or alto_f <= 0 or ancho_d <= 1 or alto_d <= 1:
            return None

        if self._ajuste_actual == "pad":
            escala = min(ancho_d / ancho_f, alto_d / alto_f)
            offset_x = (ancho_d - ancho_f * escala) / 2.0
            offset_y = (alto_d - alto_f * escala) / 2.0
            px = (x - offset_x) / escala
            py = (y - offset_y) / escala
        else:
            escala = max(ancho_d / ancho_f, alto_d / alto_f)
            ancho_visible = ancho_d / escala
            alto_visible = alto_d / escala
            izquierda = (ancho_f - ancho_visible) / 2.0
            arriba = (alto_f - alto_visible) / 2.0
            px = izquierda + x / escala
            py = arriba + y / escala

        px = max(0.0, min(px, ancho_f - 1.0))
        py = max(0.0, min(py, alto_f - 1.0))
        return (px, py)

    def mostrar_placeholder(self):
        self.badge_vivo.place_forget()
        self.image_tk = None
        self._frame_mostrado = None
        self.video_label.configure(image="", cursor="")
        self.placeholder.place(relx=0.5, rely=0.5, anchor="center")
        self.placeholder.lift()
