import cv2
import numpy as np


RESOLUCIONES = (
    (2560, 1440),
    (1920, 1080),
    (1280, 720),
)


def detectar_area_util(frame, umbral=12):
    gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    filas = np.where(gris.max(axis=1) >= umbral)[0]
    columnas = np.where(gris.max(axis=0) >= umbral)[0]

    if len(filas) == 0 or len(columnas) == 0:
        return None

    y1, y2 = int(filas[0]), int(filas[-1]) + 1
    x1, x2 = int(columnas[0]), int(columnas[-1]) + 1

    alto, ancho = frame.shape[:2]
    if (y2 - y1) < alto * 0.5 or (x2 - x1) < ancho * 0.5:
        return None

    return (y1, y2, x1, x2)


class Camera:
    def __init__(self, indice=0, resoluciones=None):
        self.indice = indice
        self.resoluciones = resoluciones or RESOLUCIONES
        self.resolucion = None
        self.captura = None

    def abrir(self):
        if self.captura is not None:
            return True

        for ancho, alto in self.resoluciones:
            if self._abrir_en(ancho, alto):
                return True

        return self._abrir_en(None, None)

    def _abrir_en(self, ancho, alto):
        captura = cv2.VideoCapture(self.indice, cv2.CAP_ANY)
        if not captura.isOpened():
            captura.release()
            return False

        try:
            if ancho is not None and alto is not None:
                captura.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
                captura.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)

            frame = None
            for _ in range(10):
                ok, leido = captura.read()
                if ok and leido is not None and leido.size > 0:
                    frame = leido
                    break

            if frame is None:
                captura.release()
                return False

            self.resolucion = (frame.shape[1], frame.shape[0])
            self.captura = captura
            return True
        except cv2.error:
            captura.release()
            return False

    def leer(self):
        if self.captura is None:
            return None

        ok, frame = self.captura.read()
        if not ok or frame is None:
            return None

        return frame

    def cerrar(self):
        if self.captura is not None:
            self.captura.release()
            self.captura = None
            self.resolucion = None

    @property
    def abierta(self):
        return self.captura is not None
