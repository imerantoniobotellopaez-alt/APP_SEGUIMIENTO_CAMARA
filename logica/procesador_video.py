import os
import queue
import threading
from datetime import datetime

import cv2

from logica.camera import detectar_area_util
from logica.detector import Detector
from logica.grabador import Grabador
from logica.tracking import ENCUADRES, Rastreador, calcular_recorte

def crear_ruta_video_procesado(ruta_entrada, carpeta="grabacion"):
    os.makedirs(carpeta, exist_ok=True)

    base = os.path.splitext(os.path.basename(ruta_entrada))[0]
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre = f"{base}_expositor_{marca}.mp4"
    return os.path.join(carpeta, nombre)

class ProcesadorVideo(threading.Thread):
    def __init__(
        self,
        ruta_entrada,
        ruta_salida=None,
        encuadre="Hasta medio muslo",
        detecciones_por_segundo=4.0,
    ):
        super().__init__(daemon=True)

        self.ruta_entrada = ruta_entrada
        self.ruta_salida = ruta_salida or crear_ruta_video_procesado(ruta_entrada)
        self.encuadre = (
            encuadre if encuadre in ENCUADRES else "Hasta medio muslo"
        )
        self.detecciones_por_segundo = max(0.5, detecciones_por_segundo)

        self.progreso = 0.0
        self.estado = "en espera"
        self.error = None
        self.terminado = False
        self.cancelado = False
        self.frames_totales = 0
        self.frames_procesados = 0
        self.detecciones = 0

        self.cola_preview = queue.Queue(maxsize=1)
        self._parar = threading.Event()

        self._centro = None
        self._tamaño = None
        self._suavizado_centro = 0.18
        self._suavizado_tamaño = 0.05

    def cambiar_encuadre(self, nombre):
        if nombre in ENCUADRES:
            self.encuadre = nombre

    def detener(self):
        self._parar.set()

    def run(self):
        captura = None
        grabador = None

        try:
            self.estado = "abriendo video"
            captura = cv2.VideoCapture(self.ruta_entrada)
            if not captura.isOpened():
                raise RuntimeError("No se pudo abrir el video seleccionado")

            fps = captura.get(cv2.CAP_PROP_FPS)
            if not fps or fps <= 0 or fps > 120:
                fps = 30.0

            self.frames_totales = int(
                captura.get(cv2.CAP_PROP_FRAME_COUNT) or 0
            )

            ok, primer_frame = captura.read()
            if not ok or primer_frame is None:
                raise RuntimeError("El video no tiene frames legibles.")

            area_util = detectar_area_util(primer_frame)
            primer_frame = self._recortar_bordes(primer_frame, area_util)
            alto, _ = primer_frame.shape[:2]

            alto_salida = 1080 if alto >= 1080 else 720
            ancho_salida = int(round(alto_salida * 16 / 9))

            self.estado = "cargando detector"
            detector = Detector()
            rastreador = Rastreador()
            cada = max(
                1,
                int(round(fps / self.detecciones_por_segundo)),
            )

            self.estado = "procesando"
            grabador = Grabador(
                self.ruta_salida,
                ancho=ancho_salida,
                alto=alto_salida,
                fps=round(fps, 2),
            )

            frame = primer_frame
            ultima_caja = None
            contador = 0

            while not self._parar.is_set():
                if contador > 0:
                    ok, frame = captura.read()
                    if not ok or frame is None:
                        break
                    frame = self._recortar_bordes(frame, area_util)

                if contador % cada ==0:
                    deteccion = detector.detectar(frame)
                    if deteccion is not None:
                        self.detecciones += 1
                    rastreador.actualizar(deteccion)

                caja = rastreador.caja
                if caja is not None:
                    ultima_caja = caja

                recorte = self._encuadrar(frame, ultima_caja)
                grabador.escribir(recorte)

                if contador % 8 == 0:
                    self._publicar_preview(recorte)

                contador += 1 
                self.frames_procesados = contador
                if self.frames_totales > 0:
                    self.progreso = min(
                        contador / self.frames_totales,
                        1.0,
                    )

            if self._parar.is_set():
                self.cancelado = True
                self.estado = "cancelado"
            else:
                self.progreso = 1.0
                self.estado = "terminado"

        except Exception as error:
            self.error = error
            self.estado = "error"
        finally:
            if grabador is not None:
                grabador.cerrar()
            if captura is not None:
                captura.release()

            if self.error is not None or self.cancelado:
                try:
                    if os.path.exists(self.ruta_salida):
                        os.remove(self.ruta_salida)
                except OSError:
                    pass

            self.terminado = True
    
    def _publicar_preview(self, frame):
        try:
            self.cola_preview.put_nowait(frame)
        except queue.Full:
            try:
                self.cola_preview.get_nowait()
            except queue.Empty:
                pass
            try:
                self.cola_preview.put_nowait(frame)
            except queue.Full:
                pass

    @staticmethod
    def _recortar_bordes(frame, area_util):
        if area_util is None:
            return frame

        y1, y2, x1, x2 = area_util
        return frame[y1:y2, x1:x2]

    def _encuadrar(self, frame, caja):
        alto, ancho = frame.shape[:2]

        if caja is None:
            return frame

        fraccion, margen = ENCUADRES[self.encuadre]
        x1, y1, x2, y2 = calcular_recorte(
            caja,
            ancho,
            alto,
            margen=margen,
            fraccion_cuerpo=fraccion,
        )    

        centro_objetivo = ((x1 + x2) / 2.0 (y1 + y2) / 2.0)
        tamaño_objetivo = (float(x2 - x1), float(y2 - y1))

        if self._centro is None:
            self._centro = centro_objetivo
            self._tamaño = tamaño_objetivo
        else:
            self._centro = tuple(
                actual + (nuevo - actual) * self._suavizado_centro
                for actual, nuevo in zip(self._centro, centro_objetivo)
            )
            self._tamaño = tuple(
                actual + (nuevo - actual) * self._suavizado_tamaño
                for actual, nuevo in zip(self._tamaño, tamaño_objetivo)
            )

        ancho_ventana = min(
            max(int(round(self._tamaño[0])), 16),
            ancho,
        )
        alto_ventana = min(
            max(int(round(self._tamaño[1])), 16),
            alto,
        )

        x1 = int(round(self._centro[0] - ancho_ventana / 2))
        y1 = int(round(self._centro[1] - alto_ventana / 2))
        x1 = max(0, min(x1, ancho - ancho_ventana))
        y1 = max(0, min(y1, alto - alto_ventana))

        return frame[y1:y1 + alto_ventana, x1:x1 + ancho_ventana]