import os
import queue
import threading
import time

import cv2

from logica.audio import GrabadorAudio, unir_audio
from logica.camera import detectar_area_util
from logica.grabador import Grabador, crear_ruta_grabacion
from logica.tracking import (
    ENCUADRES,
    FORMATOS,
    EncuadreSuave,
    Rastreador,
    elegir_expositor,
    elegir_por_punto,
    minimo_alto_ventana,
    ratio_formato,
    tamano_salida,
)


class HiloCaptura(threading.Thread):
    def __init__(self, camera, crear_detector, cada=10,
                encuadre="Hasta medio muslo", formato="16:9"):
        super().__init__(daemon=True)
        self.camera = camera
        self.crear_detector = crear_detector
        self.cada = cada
        self.detector = None
        self.error = None
        self.cola = queue.Queue(maxsize=1)
        self._parar = threading.Event()
        self.rastreador = Rastreador(
            adaptativo=True,
            anticipacion=0.5,
        )
        self.encuadre = encuadre
        self.formato = formato if formato in FORMATOS else "16:9"
        self.encuadre_suave = EncuadreSuave()
        self._area_util = None
        self._ultima_caja = None
        self.fps = 0.0
        self._frames = 0
        self._inicio_fps = None
        self.resolucion = None
        self._lock_grabacion = threading.Lock()
        self.grabador = None
        self.grabador_audio = None
        self.audio_activo = False
        self._ruta_final = None
        self._ruta_video_temp = None
        self._ruta_audio_temp = None

        self.modo_seleccion = False
        self.fijado = False
        self.seleccion_fallida = False
        self._punto_seleccion = None
        self._detecciones_actuales = []

    @property
    def modelo_listo(self):
        return self.detector is not None

    @property
    def grabando(self):
        with self._lock_grabacion:
            return self.grabador is not None

    def run(self):
        try:
            self.detector = self.crear_detector()
            self._inicio_fps = time.monotonic()
        except Exception as error:
            self.error = error
            return

        contador = 0
        while not self._parar.is_set():
            frame = self.camera.leer()
            if frame is None:
                continue
            if self.resolucion is None:
                alto, ancho = frame.shape[:2]
                self.resolucion = (ancho, alto)
            frame = self._quitar_bordes_negros(frame)
            contador += 1

            if self.modo_seleccion:
                self._procesar_seleccion(frame, contador)
                self._medir_fps()
                continue

            if contador % self.cada == 0:
                referencia = self.rastreador.caja or self._ultima_caja
                detecciones = self.detector.detectar_todas(frame)
                deteccion = elegir_expositor(
                    detecciones,
                    referencia,
                    estricto=self.fijado,
                )
                self.rastreador.actualizar(deteccion)

            caja = self.rastreador.caja_flotante
            if caja is not None:
                self._ultima_caja = caja
            elif self.fijado:
                caja = self._ultima_caja

            recorte, caja_rel = self._encuadrar(frame, caja)
            self._publicar((recorte, caja_rel))
            self._grabar(recorte)
            self._medir_fps()

    def _procesar_seleccion(self, frame, contador):
        if contador % self.cada == 0 or not self._detecciones_actuales:
            self._detecciones_actuales = self.detector.detectar_todas(
                frame,
                imgsz=960,
            )

        if self._punto_seleccion is not None:
            caja = elegir_por_punto(
                self._detecciones_actuales,
                self._punto_seleccion,
            )

            if caja is not None:
                self.rastreador.reiniciar()
                self.rastreador.actualizar(caja)
                self._ultima_caja = caja
                self.fijado = True
                self.modo_seleccion = False
                self.seleccion_fallida = False
            else:
                self.seleccion_fallida = True

            self._punto_seleccion = None

        vista = self._dibujar_detecciones(
            frame,
            self._detecciones_actuales,
        )
        self._publicar((vista, None))

    @staticmethod
    def _dibujar_detecciones(frame, detecciones):
        vista = frame.copy()
        escala = max(1.0, frame.shape[0] / 720.0)
        grosor = max(2, int(round(2 * escala)))
        fuente = 0.6 * escala

        for indice, deteccion in enumerate(detecciones, start=1):
            x1, y1, x2, y2 = deteccion[:4]
            cv2.rectangle(
                vista,
                (x1, y1),
                (x2, y2),
                (80, 200, 120),
                grosor,
            )
            cv2.putText(
                vista,
                str(indice),
                (x1 + int(4 * escala), max(y1 + int(18 * escala), int(18 * escala))),
                cv2.FONT_HERSHEY_SIMPLEX,
                fuente,
                (80, 200, 120),
                grosor,
            )

        cv2.putText(
            vista,
            "Haz clic sobre el expositor",
            (int(20 * escala), int(38 * escala)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9 * escala,
            (0, 215, 255),
            grosor,
        )
        return vista

    def _publicar(self, dato):
        try:
            self.cola.put_nowait(dato)
        except queue.Full:
            self.cola.get_nowait()
            self.cola.put_nowait(dato)

    def detener(self):
        self._parar.set()

    def iniciar_seleccion(self):
        self.modo_seleccion = True
        self.seleccion_fallida = False
        self._punto_seleccion = None
        self.encuadre_suave.reiniciar()

    def cancelar_seleccion(self):
        self.modo_seleccion = False
        self.seleccion_fallida = False
        self._punto_seleccion = None
        self._detecciones_actuales = []
        self.encuadre_suave.reiniciar()

    def seleccionar_en(self, punto):
        if not self.modo_seleccion:
            return
        self._punto_seleccion = (float(punto[0]), float(punto[1]))
        self.seleccion_fallida = False

    def cambiar_encuadre(self, nombre):
        if nombre in ENCUADRES:
            self.encuadre = nombre

    def cambiar_formato(self, formato):
        if formato in FORMATOS and formato != self.formato:
            self.formato = formato
            self.encuadre_suave.reiniciar()

    def iniciar_grabacion(self):
        with self._lock_grabacion:
            if self.grabador is not None or self.grabador_audio is not None:
                return None

            fps = round(self.fps) if 20 <= self.fps <= 120 else 30
            alto_fuente = self.resolucion[1] if self.resolucion else 720

            ancho_salida, alto_salida = tamano_salida(
                alto_fuente,
                self.formato,
            )

            ruta_final = crear_ruta_grabacion()
            ruta_video = ruta_final
            ruta_audio = None

            grabador_audio = GrabadorAudio(
                self._ruta_audio_temporal(ruta_final)
            )
            audio_iniciado = grabador_audio.iniciar()

            if audio_iniciado:
                ruta_video = self._ruta_video_temporal(ruta_final)
                ruta_audio = grabador_audio.ruta

            try:
                self.grabador = Grabador(
                    ruta_video,
                    ancho=ancho_salida,
                    alto=alto_salida,
                    fps=fps,
                    nitidez=0.3 if self.formato == "9:16" else 0.0,
                )
            except Exception as error:
                print(f"Error al iniciar la grabacion: {error}")
                if audio_iniciado:
                    grabador_audio.detener()
                    self._borrar(ruta_audio)
                self.grabador = None
                return None

            self.grabador_audio = (
                grabador_audio if audio_iniciado else None
            )
            self.audio_activo = audio_iniciado
            self._ruta_final = ruta_final
            self._ruta_video_temp = ruta_video if audio_iniciado else None
            self._ruta_audio_temp = ruta_audio

            if not audio_iniciado:
                print(f"Audio no disponible: {grabador_audio.error}")

            return ruta_final

    def detener_grabacion(self):
        with self._lock_grabacion:
            if self.grabador is None and self.grabador_audio is None:
                return

            if self.grabador is not None:
                self.grabador.cerrar()
                self.grabador = None

            if self.grabador_audio is not None:
                self.grabador_audio.detener()
                self.grabador_audio = None

            audio_activo = self.audio_activo
            ruta_final = self._ruta_final
            ruta_video = self._ruta_video_temp
            ruta_audio = self._ruta_audio_temp

            self.audio_activo = False
            self._ruta_final = None
            self._ruta_video_temp = None
            self._ruta_audio_temp = None

        if audio_activo and ruta_final and ruta_video and ruta_audio:
            ok = unir_audio(ruta_video, ruta_audio, ruta_final)
            if ok:
                self._borrar(ruta_video)
                self._borrar(ruta_audio)
            else:
                print("No se pudo unir el audio; se guarda sin audio")
                try:
                    os.replace(ruta_video, ruta_final)
                except OSError:
                    pass
                self._borrar(ruta_audio)

    def _grabar(self, frame):
        with self._lock_grabacion:
            if self.grabador is not None:
                self.grabador.escribir(frame)

    @staticmethod
    def _ruta_video_temporal(ruta_final):
        base, extension = os.path.splitext(ruta_final)
        return f"{base}_video{extension}"

    @staticmethod
    def _ruta_audio_temporal(ruta_final):
        base, _ = os.path.splitext(ruta_final)
        return f"{base}_audio.wav"

    @staticmethod
    def _borrar(ruta):
        try:
            if ruta and os.path.exists(ruta):
                os.remove(ruta)
        except OSError:
            pass

    def _quitar_bordes_negros(self, frame):
        if self._area_util is None:
            if frame.max() <= 40:
                return frame
            area = detectar_area_util(frame)
            if area is None:
                alto, ancho = frame.shape[:2]
                self._area_util = (0, alto, 0, ancho)
            else:
                self._area_util = area

        y1, y2, x1, x2 = self._area_util
        if (y1, y2, x1, x2) == (0, frame.shape[0], 0, frame.shape[1]):
            return frame

        return frame[y1:y2, x1:x2]

    def _encuadrar(self, frame, caja):
        if caja is None:
            self.encuadre_suave.reiniciar()
            return frame, None

        alto, ancho = frame.shape[:2]

        fraccion, margen = ENCUADRES.get(
            self.encuadre,
            ENCUADRES["Hasta medio muslo"],
        )
        ventana = self.encuadre_suave.calcular(
            ancho,
            alto,
            caja,
            fraccion,
            margen,
            ratio=ratio_formato(self.formato),
            minimo_alto=minimo_alto_ventana(alto, self.formato),
        )
        x1, y1, ancho_ventana, alto_ventana = ventana
        x2 = x1 + ancho_ventana
        y2 = y1 + alto_ventana

        recorte = frame[y1:y2, x1:x2]
        return recorte, (
            int(round(caja[0] - x1)),
            int(round(caja[1] - y1)),
            int(round(caja[2] - x1)),
            int(round(caja[3] - y1)),
        )

    def _medir_fps(self):
        self._frames += 1
        transcurrido = time.monotonic() - self._inicio_fps
        if transcurrido >= 1.0:
            self.fps = self._frames / transcurrido
            self._frames = 0
            self._inicio_fps = time.monotonic()
