import queue
import threading

class HiloCaptura(threading.Thread):
    def __init__(self, camera, detector, cada=10):
        super().__init__(daemon=True)
        self.camera = camera
        self.detector = detector
        self.cada = cada
        self.cola = queue.Queue(maxsize=1)
        self._parar = threading.Event()

    def run(self):
        contador = 0
        caja = None
        while not self._parar.is_set():
            frame = self.camera.leer()
            if frame is None:
                continue
            contador += 1
            if contador % self.cada == 0:
                caja = self.detector.detectar(frame)
            self._publicar((frame, caja))

    def _publicar(self, dato):
        try:
            self.cola.put_nowait(dato)
        except queue.Full:
            self.cola.get_nowait()
            self.cola.put_nowait(dato)

    def detener(self): 
        self._parar.set()