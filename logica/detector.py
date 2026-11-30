from ultralytics import YOLO

class Detector:
    def __init__(self, ruta_modelo="models/yolo11n.pt", confianza=0.3):
        self.modelo = YOLO(ruta_modelo)
        self.confianza = confianza

    def detectar(self, frame):
        resultados = self.modelo.predict(
            frame,
            conf=self.confianza,
            classes=[0],
            verbose=False,
       )

        if not resultados:
            return None
        
        cajas = resultados[0].boxes
        if cajas is None or len(cajas) == 0:
            return None
        
        mejor = None
        mejor_area = 0

        for caja in cajas:
            x1, y1, x2, y2 = caja.xyxy[0].tolist()
            area = (x2 - x1) * (y2 - y1)

            if area > mejor_area:
                mejor_area = area
                mejor = (int(x1), int(y1), int(x2), int(y2))

        return mejor
    