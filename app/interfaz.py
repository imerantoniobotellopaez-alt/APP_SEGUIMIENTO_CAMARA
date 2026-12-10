import queue
import tkinter as tk
import time
from tkinter import ttk
from app.estilo import colores, dimensiones
from app.componentes.sidebar import Sidebar
from app.componentes.encabezado import Encabezado
from app.componentes.panel_camara import PanelCamara
from app.componentes.panel_configuracion import PanelConfiguracion
from logica.camera import Camera
from logica.detector import Detector
from logica.hilo_captura import HiloCaptura


class PresenterAI:
    def __init__(self, root):
        self.root = root
        self.camera = Camera()
        self.hilo = None
        self.modelo_anunciado = False
        self.video_activo = False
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
        self.panel_configuracion.al_cambiar_encuadre = self.al_cambiar_encuadre

    def _iniciar_video(self):
        if self.video_activo:
            return

        if not self.camera.abrir():
            return

        self.modelo_anunciado = False
        self.hilo = HiloCaptura(
            self.camera, 
            Detector, 
            encuadre=self.panel_configuracion.combo_encuadre.get(),
        )
        self.hilo.start()

        self.video_activo = True
        self.panel_configuracion.set_modelo("cargando")
        self.panel_configuracion.set_resolucion()
        self.encabezado.set_estado("cargando")
        self.panel_configuracion.set_activo(True)
        self.panel_configuracion.set_grabando(False)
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
        self._ultima_metrica = 0.0
        self.panel_configuracion.set_metricas(0, False)
    
    def _cambiar_encuadre(self, nombre):
        if self.hilo is not None:
            self.hilo.cambiar_encuadre(nombre)

    def _alternar_grabacion(self):
        if not self.video_activo or self.hilo is None:
            return

        if self.hilo.grabando:
            self.hilo.detener_grabacion()
            self.panel_configuracion.set_grabando(False)
            return

        ruta = self.hilo.iniciar_grabacion()
        if ruta is None:
            print("No se pudo iniciar la grabacion")
            self.panel_configuracion.set_grabando(False)
            return
        self.panel_configuracion.set_grabando(True)
        print(f"grabando en : {ruta}")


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

        ahora = time.monotonic()
        if ahora - self._ultima_metrica >= 0.5:
            self._ultima_metrica = ahora
            self.panel_configuracion.set_metricas(
                self.hilo.fps,
                self.hilo.rastreador.caja is not None,
            )

            if self.hilo.resolucion is not None:
                self.panel_configuracion.set_resolucion(*self.hilo.resolucion)

        try:
            frame, caja = self.hilo.cola.get_nowait()
        except queue.Empty:
            self.root.after(15, self._actualizar_video)
            return

        self.panel_camara.mostrar_frame(frame, caja)
        self.root.after(15, self._actualizar_video)
    
    def _cerrar(self):
        try:     
            self._detener_video()
        finally:
            self.root.destroy()