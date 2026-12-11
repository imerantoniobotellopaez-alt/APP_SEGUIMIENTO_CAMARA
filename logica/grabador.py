import os
from datetime import datetime

import cv2
import numpy as np 


def realzar_nitidez(frame, intensidad=0.4, radio=1.0):
    if intensidad <= 0:
        return frame

    desenfoque = cv2.GaussianBlur(frame, (0, 0), radio)
    return cv2.addWeighted(
        frame,
        1.0 + intensidad,
        desenfoque,
        -intensidad,
        0,
    )


class Grabador:
    def __init__(self, ruta, ancho=1280, alto=720, fps=30, nitidez=0.0):
        self.ruta = ruta
        self.ancho = ancho
        self.alto = alto
        self.nitidez = nitidez
        self._writer = cv2.VideoWriter(
            ruta,
            cv2.VideoWriter_fourcc(*'mp4v'),
            fps,
            (ancho, alto),
        )

        if not self._writer.isOpened():
            self._writer = None
            raise RuntimeError(f"No se pudo crear el video: {ruta}")

    def _recortar_a_ratio(self, frame):
        alto, ancho = frame.shape[:2]
        ratio = self.ancho / self.alto

        if ancho / alto > ratio:
            nuevo_ancho = int(round(alto*ratio))
            x = (ancho - nuevo_ancho) // 2
            return frame[:, x:x + nuevo_ancho]

        if ancho / alto < ratio:
            nuevo_alto = int(round(ancho / ratio))
            y = (alto - nuevo_alto) // 2
            return frame[y:y + nuevo_alto, :]
        
        return frame

    def escribir(self, frame):
        if self._writer is None:
            return

        frame = self._recortar_a_ratio(frame)
        ampliando = frame.shape[1] < self.ancho
        interpolacion = (
            cv2.INTER_AREA if not ampliando else cv2.INTER_LANCZOS4
        )

        if frame.shape[1] != self.ancho or frame.shape[0] != self.alto:
            frame = cv2.resize(
                frame,
                (self.ancho, self.alto),
                interpolation=interpolacion,
            )

        if ampliando and self.nitidez > 0:
            frame = realzar_nitidez(frame, self.nitidez)

        frame = np.ascontiguousarray(frame)
        self._writer.write(frame)

    def cerrar(self):
        if self._writer is not None:
            self._writer.release()
            self._writer = None

def crear_ruta_grabacion(carpeta="grabaciones"):
    os.makedirs(carpeta, exist_ok=True)
    nombre = datetime.now().strftime("grabacion_%Y%m%d_%H%M%S.mp4")
    return os.path.join(carpeta, nombre)