from ultralytics import YOLO

from logica.recursos import ruta_recurso
from logica.tracking import elegir_expositor


class Detector:
    def __init__(self, ruta_modelo=None, confianza=0.3, imgsz=640):
        if ruta_modelo is None:
            ruta_modelo = ruta_recurso("models", "yolo11n.pt")
        self.modelo = YOLO(ruta_modelo)
        self.confianza = confianza
        self.imgsz = imgsz

    def detectar_todas(self, frame, imgsz=None):
        resultados = self.modelo.predict(
            frame,
            conf=self.confianza,
            classes=[0],
            imgsz=imgsz or self.imgsz,
            verbose=False,
        )

        if not resultados:
            return []

        cajas = resultados[0].boxes
        if cajas is None or len(cajas) == 0:
            return []

        detecciones = []
        for caja in cajas:
            x1, y1, x2, y2 = caja.xyxy[0].tolist()
            confianza = 0.0
            if caja.conf is not None and len(caja.conf) > 0:
                confianza = float(caja.conf[0])
            detecciones.append(
                (int(x1), int(y1), int(x2), int(y2), confianza)
            )

        return detecciones

    def detectar(self, frame, referencia=None, estricto=False):
        return elegir_expositor(
            self.detectar_todas(frame),
            referencia,
            estricto=estricto,
        )
