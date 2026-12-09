import queue
import threading
import time
from logica.tracking import Rastreador, calcular_recorte


class HiloCaptura(threading.Thread):
    def __init__(self, camera, crear_detector, cada=10):
        super().__init__(daemon=True)
        self.camera = camera
        self.crear_detector = crear_detector
        self.cada = cada
        self.detector = None
        self.error = None
        self.cola = queue.Queue(maxsize=1)
        self._parar = threading.Event()
        self.rastreador = Rastreador()
        self.encuadre_suavizado = 0.12
        self._recorte = None
        self.fps = 0.0
        self._frames = 0
        self._inicio_fps = None
        self.resolucion = None

    @property
    def modelo_listo(self):
        return self.detector is not None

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
            contador += 1
            if contador % self.cada == 0:
                self.rastreador.actualizar(self.detector.detectar(frame))
            recorte, caja = self._encuadrar(frame, self.rastreador.caja)
            self._publicar((recorte, caja))
            self._medir_fps()

    def _publicar(self, dato):
        try:
            self.cola.put_nowait(dato)
        except queue.Full:
            self.cola.get_nowait()
            self.cola.put_nowait(dato)

    def detener(self): 
        self._parar.set()

    def _encuadrar(self, frame, caja):
        if caja is None:
            self._recorte = None
            return frame, None

        alto, ancho = frame.shape[:2]
        objetivo = calcular_recorte(caja, ancho, alto)

        if self._recorte is None:
            self._recorte = objetivo
        else:
            self._recorte = [
                actual + (nuevo - actual) * self.encuadre_suavizado
                for actual, nuevo in zip(self._recorte, objetivo)
            ]

        x1, y1, x2, y2 = [int(round(v)) for v in self._recorte]
        recorte = frame[y1:y2, x1:x2]
        return recorte, (caja[0] - x1, caja[1] - y1, caja[2] - x1, caja[3] - y1)
    
    def _medir_fps(self):
        self._frames += 1
        transcurrido = time.monotonic() - self._inicio_fps
        if transcurrido >= 1.0:
            self.fps = self._frames / transcurrido
            self._frames = 0
            self._inicio_fps = time.monotonic()