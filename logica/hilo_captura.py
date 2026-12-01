import queue
import threading
from logica.tracking import Rastreador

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

    @property
    def modelo_listo(self):
        return self.detector is not None

    def run(self):
        try:
            self.detector = self.crear_detector()
        except Exception as error:
            self.error = error
            return


        contador = 0
        while not self._parar.is_set():
            frame = self.camera.leer()
            if frame is None:
                continue
            contador += 1
            if contador % self.cada == 0:
                self.rastreador.actualizar(self.detector.detectar(frame))
            self._publicar((frame, self.rastreador.caja))

    def _publicar(self, dato):
        try:
            self.cola.put_nowait(dato)
        except queue.Full:
            self.cola.get_nowait()
            self.cola.put_nowait(dato)

    def detener(self): 
        self._parar.set()