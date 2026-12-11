import os
import queue
import tkinter as tk
import time
from tkinter import filedialog, messagebox, ttk

import cv2

from app.estilo import colores, dimensiones
from app.componentes.sidebar import Sidebar
from app.componentes.encabezado import Encabezado
from app.componentes.panel_camara import PanelCamara
from app.componentes.panel_configuracion import PanelConfiguracion
from app.componentes.dialogo_expositor import DialogoExpositor
from logica.camera import Camera, detectar_area_util
from logica.detector import Detector
from logica.hilo_captura import HiloCaptura
from logica.procesador_video import ProcesadorVideo
from logica.tracking import tamano_salida

class PresenterAI:
    def __init__(self, root):
        self.root = root
        self.camera = Camera()
        self.hilo = None
        self.procesador = None
        self.modelo_anunciado = False
        self.video_activo = False
        self._estado_expositor = None
        self._formato_salida = "9:16"
        self._configurar_ventana()
        self._construir_layout()
        self._conectar_eventos()
        self.root.protocol("WM_DELETE_WINDOW", self._cerrar)
        self._ultima_metrica = 0.0

    def _configurar_ventana(self):
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

    def _construir_layout(self):
        self.main_container = ttk.Frame(
            self.root,
            style="TFrame"
        )
        self.main_container.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.main_container.grid_rowconfigure(1, weight=1)
        self.main_container.grid_columnconfigure(1, weight=1)

        self._crear_sidebar()
        self._crear_encabezado()
        self._crear_cuerpo()

    def _crear_sidebar(self):
        self.sidebar = Sidebar(
            self.main_container
        )
        self.sidebar.grid(
            row=0, 
            column=0, 
            rowspan=2, 
            sticky="ns"
        )

    def _crear_encabezado(self):
        self.encabezado = Encabezado(self.main_container,)
        self.encabezado.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=dimensiones["padding"],
            pady=(dimensiones["padding"], 0),
        )

    def _crear_cuerpo(self):
        self.cuerpo = ttk.Frame(self.main_container, style="TFrame")

        self.cuerpo.grid(
            row=1,
            column=1,
            sticky="nsew",
            padx=dimensiones["padding"],
            pady=dimensiones["padding"],
        )
        self.cuerpo.grid_rowconfigure(0, weight=1)
        self.cuerpo.grid_columnconfigure(0, weight=3)
        self.cuerpo.grid_columnconfigure(1, weight=2)

        self.panel_camara = PanelCamara(self.cuerpo)
        self.panel_camara.grid(
            row=0, 
            column=0,
            sticky="nsew",
            padx=(0,8)
        )

        self.panel_configuracion = PanelConfiguracion(self.cuerpo)
        self.panel_configuracion.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(8, 0),     
        )
        self.panel_camara.set_formato(self._formato_salida)

    def _conectar_eventos(self):
        self.panel_configuracion.btn_iniciar.configure(
            command=self._iniciar_video
        )
        self.panel_configuracion.btn_detener.configure(
            command=self._detener_video
        )
        self.panel_configuracion.btn_grabar.configure(
            command=self._alternar_grabacion
        )
        self.panel_configuracion.al_cambiar_encuadre = self._cambiar_encuadre
        self.panel_configuracion.al_cambiar_formato = self._cambiar_formato
        self.sidebar.al_procesar_video = self._accion_video
        self.sidebar.al_elegir_expositor = self._elegir_expositor
        self.panel_camara.al_hacer_clic = self._clic_en_video

    def _iniciar_video(self):
        if self.video_activo or self.procesador is not None:
            return

        if not self.camera.abrir():
            return

        self.modelo_anunciado = False
        self._formato_salida = self.panel_configuracion.combo_formato.get()
        self.panel_camara.set_formato(self._formato_salida)
        self.hilo = HiloCaptura(
            self.camera, 
            lambda: Detector(confianza=0.25, imgsz=960),
            encuadre=self.panel_configuracion.combo_encuadre.get(),
            formato=self._formato_salida,
        )
        self.hilo.start()

        self.video_activo = True
        self.panel_configuracion.set_modelo("cargando")
        self.panel_configuracion.set_resolucion()
        self.encabezado.set_estado("cargando")
        self.panel_configuracion.set_activo(True)
        self.panel_configuracion.set_grabando(False)
        self.sidebar.set_expositor_activo(True)
        self.sidebar.set_modo_expositor(
            "automático",
            colores["texto_secundario"],
            "Elegir expositor",
        )
        self._estado_expositor = None
        self._actualizar_video()

    def _detener_video(self):
        self.video_activo = False
        self.panel_configuracion.set_modelo("inactivo")
        self.panel_configuracion.set_resolucion()

        if self.hilo is not None:
            self.hilo.detener_grabacion()
            self.hilo.detener()
            self.hilo.join(timeout=1.0)
            self.hilo = None

        self.camera.cerrar()
        self.panel_camara.mostrar_placeholder()
        self.encabezado.set_estado("desconectada")
        self.panel_configuracion.set_activo(False)
        self.panel_configuracion.set_grabando(False)
        self.sidebar.set_expositor_activo(False)
        self.sidebar.set_modo_expositor(
            "automático",
            colores["texto_secundario"],
            "Elegir expositor",
        )
        self._estado_expositor = None
        self._ultima_metrica = 0.0
        self.panel_configuracion.set_metricas(0, False)
    
    def _cambiar_encuadre(self, nombre):
        if self.hilo is not None:
            self.hilo.cambiar_encuadre(nombre)

        if self.procesador is not None:
            self.procesador.cambiar_encuadre(nombre)

    def _cambiar_formato(self, formato):
        self._formato_salida = formato
        if self.hilo is None and self.procesador is None:
            self.panel_camara.set_formato(formato)

    def _alternar_grabacion(self):
        if not self.video_activo or self.hilo is None:
            return

        if self.hilo.modo_seleccion:
            return

        if self.hilo.grabando:
            self.hilo.detener_grabacion()
            self.panel_configuracion.set_grabando(False)
            self.sidebar.set_expositor_activo(True)
            return

        ruta = self.hilo.iniciar_grabacion()
        if ruta is None:
            print("No se pudo iniciar la grabacion")
            self.panel_configuracion.set_grabando(False)
            return
        self.panel_configuracion.set_grabando(
            True,
            self.hilo.audio_activo,
        )
        self.sidebar.set_expositor_activo(False)
        print(f"grabando en : {ruta}")

    def _elegir_expositor(self):
        if not self.video_activo or self.hilo is None:
            return

        if self.hilo.grabando:
            messagebox.showwarning(
                "Grabando",
                "Detén la grabación antes de elegir al expositor.",
            )
            return

        if self.hilo.modo_seleccion:
            self.hilo.cancelar_seleccion()
            self._actualizar_estado_expositor(force=True)
            return

        self.hilo.iniciar_seleccion()
        self.sidebar.set_modo_expositor(
            "haz clic sobre el pastor",
            colores["amarillo"],
            "Cancelar selección",
        )

    def _clic_en_video(self, punto):
        if not self.video_activo or self.hilo is None:
            return

        if not self.hilo.modo_seleccion:
            return

        self.hilo.seleccionar_en(punto)
        self.sidebar.set_modo_expositor(
            "buscando persona...",
            colores["amarillo"],
            "Cancelar selección",
        )

    def _actualizar_estado_expositor(self, force=False):
        if self.hilo is None:
            return

        estado = (
            self.hilo.modo_seleccion,
            self.hilo.fijado,
            self.hilo.seleccion_fallida,
        )
        if not force and estado == self._estado_expositor:
            return
        self._estado_expositor = estado

        if self.hilo.modo_seleccion:
            if self.hilo.seleccion_fallida:
                self.sidebar.set_modo_expositor(
                    "no se encontró persona; intenta otra vez",
                    colores["rojo"],
                    "Cancelar selección",
                )
            else:
                self.sidebar.set_modo_expositor(
                    "haz clic sobre el pastor",
                    colores["amarillo"],
                    "Cancelar selección",
                )
        elif self.hilo.fijado:
            self.sidebar.set_modo_expositor(
                "fijado",
                colores["verde"],
                "Cambiar expositor",
            )
        else:
            self.sidebar.set_modo_expositor(
                "automático",
                colores["texto_secundario"],
                "Elegir expositor",
            )

    def _accion_video(self):
        if self.procesador is not None:
            self.procesador.detener()
            self.sidebar.set_progreso_video(
                self.procesador.set_progreso_video,
                "cancelando....",
                colores["amarillo"], 
            )
            return

        if self.video_activo:
            messagebox.showwarning(
                "Seguimiento activo",
                "Deten el seguimiento en vivo antes de procesar un video.",
            )
            return

        ruta = filedialog.askopenfilename(
            title="Selecciona un video",
            filetypes=[
                ("Videos", "*.mp4 *.avi *.mov *.mkv *.webm *.m4v"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if not ruta:
            return

        captura = cv2.VideoCapture(ruta)
        ok, frame = captura.read()
        captura.release()

        if not ok or frame is None:
            messagebox.showerror(
                "Video inválido",
                "No se pudo leer el primer fotograma del video.",
            )
            return

        area = detectar_area_util(frame)
        if area is not None:
            y1, y2, x1, x2 = area
            frame = frame[y1:y2, x1:x2]

        self.sidebar.set_progreso_video(
            0.0,
            "detectando personas...",
            colores["amarillo"],
        )
        self.root.update_idletasks()

        try:
            detector = Detector(confianza=0.2, imgsz=960)
            detecciones = detector.detectar_todas(frame, imgsz=1280)
        except Exception as error:
            messagebox.showerror(
                "Error de detección",
                str(error),
            )
            self.sidebar.set_progreso_video(
                0.0,
                "sin video seleccionado",
                colores["texto_secundario"],
            )
            return

        dialogo = DialogoExpositor(self.root, frame, detecciones)
        self.root.wait_window(dialogo)

        if dialogo.modo == "cancelar":
            self.sidebar.set_progreso_video(
                0.0,
                "sin video seleccionado",
                colores["texto_secundario"],
            )
            return

        caja_inicial = (
            dialogo.resultado
            if dialogo.modo == "manual"
            else None
        )

        self.procesador = ProcesadorVideo(
            ruta,
            encuadre=self.panel_configuracion.combo_encuadre.get(),
            caja_inicial=caja_inicial,
            detector=detector,
            formato=self.panel_configuracion.combo_formato.get(),
        )
        self._formato_salida = self.panel_configuracion.combo_formato.get()
        self.panel_camara.set_formato(self._formato_salida)
        self.sidebar.set_procesando(True)
        self.panel_configuracion.set_procesando(True)
        self.sidebar.set_progreso_video(
            0.0,
            "preparando video...",
            colores["amarillo"],
        )
        self.encabezado.set_estado("procesando")
        self.procesador.start()
        self.root.after(200, self._actualizar_procesamiento)

    def _actualizar_procesamiento(self):
        procesador = self.procesador
        if procesador is None:
            return

        if procesador.terminado:
            try:
                frame = procesador.cola_preview.get_nowait()
            except queue.Empty:
                frame = None

            if frame is not None:
                self.panel_camara.mostrar_frame(frame, en_vivo=False)

            self._finalizar_procesamiento()
            return
        if procesador.frames_totales > 0:
            texto = (
                f"{procesador.estado} "
                f"{procesador.progreso * 100:.0f}%"
            )
        else:
            texto = procesador.estado

        self.sidebar.set_progreso_video(
            procesador.progreso,
            texto,
            colores["amarillo"],
        )

        try:
            frame = procesador.cola_preview.get_nowait()
        except queue.Empty:
            frame = None

        if frame is not None:
            self.panel_camara.mostrar_frame(frame, en_vivo=False)

        self.root.after(200, self._actualizar_procesamiento)

    def _finalizar_procesamiento(self):
        procesador = self.procesador
        self.procesador = None
        self.sidebar.set_procesando(False)
        self.panel_configuracion.set_procesando(False)

        if procesador is None:
            return
        
        if procesador.error is not None:
            self.sidebar.set_progreso_video(
                0.0,
                f"error: {procesador.error}",
                colores["rojo"],
            )
            self.encabezado.set_estado("video_error")
            messagebox.showerror(
                "No se pudo procesar el video",
                str(procesador.error),
            )
            return

        if procesador.cancelado:
            self.sidebar.set_progreso_video(
                0.0,
                "procesamiento cancelado",
                colores["texto_secundario"],
            )
            self.encabezado.set_estado("video_cancelado")
            return

        ruta_salida = os.path.abspath(procesador.ruta_salida)
        self.sidebar.set_progreso_video(
            1.0,
            "listo: " + os.path.basename(ruta_salida),
            colores["verde"],
        )
        self.encabezado.set_estado("video_listo")

        mensaje = "Video guardado en:\n\n" + ruta_salida
        if procesador.audio_conservado:
            mensaje += "\n\nAudio conservado del video original."
        else:
            mensaje += "\n\nEl video quedo sin audio."

        if procesador.detecciones == 0:
            if procesador.fijado:
                messagebox.showwarning(
                    "Expositor no seguido",
                    "No se pudo seguir al expositor automáticamente.\n"
                    "Se mantuvo el encuadre sobre la zona que "
                    "seleccionaste.\n\n" + mensaje,
                )
            else:
                messagebox.showwarning(
                    "Expositor no detectado",
                    "No se detectó ninguna persona en el video.\n"
                    "Se guardó el video sin recortar.\n\n" + mensaje,
                )
            return
        
        messagebox.showinfo("Video listo", mensaje)

    def _actualizar_video(self):
        if not self.video_activo:
            return

        if self.hilo.error is not None:
            self._detener_video()
            self.encabezado.set_estado("error")
            self.panel_configuracion.set_modelo("error")
            return

        if self.hilo.modelo_listo and not self.modelo_anunciado:
            self.modelo_anunciado = True
            self.encabezado.set_estado("activa")
            self.panel_configuracion.set_modelo("listo")

        self._actualizar_estado_expositor()

        ahora = time.monotonic()
        if ahora - self._ultima_metrica >= 0.5:
            self._ultima_metrica = ahora
            self.panel_configuracion.set_metricas(
                self.hilo.fps,
                self.hilo.rastreador.caja is not None,
            )

            if self.hilo.resolucion is not None:
                ancho_f, alto_f = self.hilo.resolucion
                ancho_s, alto_s = tamano_salida(
                    alto_f,
                    self._formato_salida,
                )
                self.panel_configuracion.set_resolucion(ancho_s, alto_s)

        try:
            frame, caja = self.hilo.cola.get_nowait()
        except queue.Empty:
            self.root.after(15, self._actualizar_video)
            return

        formato_preview = (
            "16:9" if self.hilo.modo_seleccion else self._formato_salida
        )
        self.panel_camara.set_formato(formato_preview)
        self.panel_camara.mostrar_frame(
            frame,
            caja,
            ajuste="pad" if self.hilo.modo_seleccion else "fit",
        )
        self.root.after(15, self._actualizar_video)
    
    def _cerrar(self):
        try:
            if self.procesador is not None:
                self.procesador.detener()
                self.procesador.join(timeout=3.0)
                self.procesador = None     
            self._detener_video()
        finally:
            self.root.destroy()