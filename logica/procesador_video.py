import os
import queue
import threading
from datetime import datetime

import cv2

from logica.audio import conservar_audio
from logica.camera import detectar_area_util
from logica.detector import Detector
from logica.grabador import Grabador
from logica.tracking import (
    ENCUADRES,
    FORMATOS,
    EncuadreSuave,
    Rastreador,
    elegir_expositor,
    minimo_alto_ventana,
    ratio_formato,
    tamano_salida,
)


def crear_ruta_video_procesado(ruta_entrada, carpeta="grabaciones"):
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
        caja_inicial=None,
        detector=None,
        nitidez=0.4,
        formato="16:9",
    ):
        super().__init__(daemon=True)

        self.ruta_entrada = ruta_entrada
        self.ruta_salida = ruta_salida or crear_ruta_video_procesado(ruta_entrada)
        self.encuadre = (
            encuadre if encuadre in ENCUADRES else "Hasta medio muslo"
        )
        self.formato = formato if formato in FORMATOS else "16:9"
        self.detecciones_por_segundo = max(0.5, detecciones_por_segundo)
        self.caja_inicial = caja_inicial
        self.detector = detector
        self.nitidez = max(0.0, float(nitidez))
        self.fijado = caja_inicial is not None

        self.progreso = 0.0
        self.estado = "en espera"
        self.error = None
        self.terminado = False
        self.cancelado = False
        self.audio_conservado = False
        self.frames_totales = 0
        self.frames_procesados = 0
        self.detecciones = 0

        self.cola_preview = queue.Queue(maxsize=1)
        self._parar = threading.Event()

        self._encuadre_suave = EncuadreSuave()

    def cambiar_encuadre(self, nombre):
        if nombre in ENCUADRES:
            self.encuadre = nombre

    def cambiar_formato(self, formato):
        if formato in FORMATOS and formato != self.formato:
            self.formato = formato
            self._encuadre_suave.reiniciar()

    def detener(self):
        self._parar.set()

    def run(self):
        captura = None
        grabador = None

        try:
            self.estado = "abriendo video"
            captura = cv2.VideoCapture(self.ruta_entrada)
            if not captura.isOpened():
                raise RuntimeError("No se pudo abrir el video seleccionado.")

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

            ancho_salida, alto_salida = tamano_salida(
                alto,
                self.formato,
            )

            self.estado = "cargando detector"
            detector = self.detector
            if detector is None:
                detector = Detector(confianza=0.25, imgsz=960)
            rastreador = Rastreador(
                adaptativo=True,
                anticipacion=0.5,
            )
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
                nitidez=self.nitidez,
            )

            frame = primer_frame
            ultima_caja = None
            contador = 0

            if self.caja_inicial is not None:
                rastreador.actualizar(self.caja_inicial)
                ultima_caja = self.caja_inicial

            while not self._parar.is_set():
                if contador > 0:
                    ok, frame = captura.read()
                    if not ok or frame is None:
                        break
                    frame = self._recortar_bordes(frame, area_util)

                if contador % cada == 0:
                    referencia = rastreador.caja or ultima_caja
                    detecciones = detector.detectar_todas(frame)
                    deteccion = elegir_expositor(
                        detecciones,
                        referencia,
                        estricto=self.fijado,
                    )
                    if deteccion is not None:
                        self.detecciones += 1
                    rastreador.actualizar(deteccion)

                caja = rastreador.caja_flotante
                if caja is not None:
                    ultima_caja = caja
                elif self.fijado:
                    caja = ultima_caja

                recorte = self._encuadrar(frame, caja)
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

            if grabador is not None:
                grabador.cerrar()
                grabador = None

            if not self._parar.is_set():
                self.progreso = 1.0
                self.estado = "conservando audio"
                self.audio_conservado = conservar_audio(
                    self.ruta_salida,
                    self.ruta_entrada,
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
        ventana = self._encuadre_suave.calcular(
            ancho,
            alto,
            caja,
            fraccion,
            margen,
            ratio=ratio_formato(self.formato),
            minimo_alto=minimo_alto_ventana(alto, self.formato),
        )
        x1, y1, ancho_ventana, alto_ventana = ventana

        return frame[y1:y1 + alto_ventana, x1:x1 + ancho_ventana]
