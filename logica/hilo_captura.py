import queue
import threading
import time
from logica.tracking import Rastreador, calcular_recorte, ENCUADRES
from logica.grabador import Grabador, crear_ruta_grabacion
from logica.camera import detectar_area_util

class HiloCaptura(threading.Thread):
    def __init__(self, camera, crear_detector, cada=10,
                encuadre="Hasta medio muslo"):
        super().__init__(daemon=True)
        self.camera = camera
        self.crear_detector = crear_detector
        self.cada = cada
        self.detector = None
        self.error = None
        self.cola = queue.Queue(maxsize=1)
        self._parar = threading.Event()
        self.rastreador = Rastreador()
        self.encuadre_centro = 0.18
        self.encuadre = encuadre
        self.encuadre_tamaño = 0.05
        self._area_util = None
        self._recorte = None
        self.fps = 0.0
        self._frames = 0
        self._inicio_fps = None
        self.resolucion = None
        self._lock_grabacion = threading.Lock()
        self.grabador = None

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
            if contador % self.cada == 0:
                self.rastreador.actualizar(self.detector.detectar(frame))
            recorte, caja = self._encuadrar(frame, self.rastreador.caja)
            self._publicar((recorte, caja))
            self._grabar(recorte)
            self._medir_fps()

    def _publicar(self, dato):
        try:
            self.cola.put_nowait(dato)
        except queue.Full:
            self.cola.get_nowait()
            self.cola.put_nowait(dato)

    def detener(self): 
        self._parar.set()
    
    def cambiar_encuadre(self, nombre):
        if nombre in ENCUADRES:
            self.encuadre = nombre

    def iniciar_grabacion(self):
        with self._lock_grabacion:
            if self.grabador is not None:
                return None
            
            fps = round(self.fps) if self.fps >= 1 else 30
            alto_fuente = self.resolucion[1] if self.resolucion else 720

            if alto_fuente >= 1080:
                ancho_salida, alto_salida = 1920, 1080
            else:
                ancho_salida, alto_salida = 1280, 720

            try:
                self.grabador = Grabador(
                    crear_ruta_grabacion(), 
                    ancho=ancho_salida,
                    alto=alto_salida,
                    fps=fps,
                )
            except Exception as error:
                print(f"Error al iniciar la grabacion: {error}")
                self.grabador = None
                return None
            
            return self.grabador.ruta

    def detener_grabacion(self):
        with self._lock_grabacion:
            if self.grabador is None:
                return
            self.grabador.cerrar()
            self.grabador = None

    def _grabar(self, frame):
        with self._lock_grabacion:
            if self.grabador is not None:
                self.grabador.escribir(frame)

    def _quitar_bordes_negros(self, frame):
        if self._area_util is None and frame.max() > 40:
            self._area_util = detectar_area_util(frame)

        if self._area_util is None:
            return frame

        y1, y2, x1, x2 = self._area_util
        return frame[y1:y2, x1:x2]
    
    def _encuadrar(self, frame, caja):
        if caja is None:
            self._recorte = None
            return frame, None

        alto, ancho = frame.shape[:2]
        
        fraccion, margen = ENCUADRES.get(
            self.encuadre,
            ENCUADRES["Hasta medio muslo"],
        )
        x1, y1, x2, y2 = calcular_recorte(
            caja,
            ancho,
            alto,
            margen=margen,
            fraccion_cuerpo=fraccion,
        )
        
        centro_objetivo = ((x1 + x2) / 2, (y1 + y2) / 2)
        tamaño_objetivo = (x2 - x1, y2 - y1)

        if self._recorte is None:
            centro = centro_objetivo
            tamaño = tamaño_objetivo
        else:
            centro_actual, tamaño_actual = self._recorte
            centro = tuple(
                actual + (nuevo - actual) * self.encuadre_centro
                for actual, nuevo in zip(centro_actual, centro_objetivo)
            )
            tamaño = tuple(
                actual + (nuevo - actual) * self.encuadre_tamaño
                for actual, nuevo in zip(tamaño_actual, tamaño_objetivo)
            )

        self._recorte = (centro , tamaño)
        ancho_ventana = min(int(round(tamaño[0])), ancho)
        alto_ventana = min(int(round(tamaño[1])), alto)

        x1 = int(round(centro[0] - ancho_ventana / 2))
        y1 = int(round(centro[1] - alto_ventana / 2))
        x1 = max(0, min(x1, ancho - ancho_ventana))
        y1 = max(0, min(y1, alto - alto_ventana))

        x2 = x1 + ancho_ventana
        y2 = y1 + alto_ventana

        recorte = frame[y1:y2, x1:x2]
        return recorte, (caja[0] - x1, caja[1] - y1, caja[2] - x1, caja[3] - y1)
    
    def _medir_fps(self):
        self._frames += 1
        transcurrido = time.monotonic() - self._inicio_fps
        if transcurrido >= 1.0:
            self.fps = self._frames / transcurrido
            self._frames = 0
            self._inicio_fps = time.monotonic()