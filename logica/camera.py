import cv2
import numpy as np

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
    def __init__(self, indice=0):
        self.indice = indice
        self.captura = None
            
    def abrir(self):
        if self.captura is not None:
            return True

        self.captura = cv2.VideoCapture(self.indice, cv2.CAP_ANY)
        if not self.captura.isOpened():
            self.captura.release()
            self.captura = None
            return False

        return True
    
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

    @property
    def abierta(self):
        return self.captura is not None