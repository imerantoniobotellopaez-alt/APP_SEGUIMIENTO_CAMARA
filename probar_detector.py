import time
import cv2
from logica.camera import Camera
from logica.detector import Detector

cam = Camera()
if not cam.abrir():
    raise SystemExit("no se pudo abrir la camara")

time.sleep(1.0)

frame = None
for _ in range(30):
    frame = cam.leer()

if frame is None:
    cam.cerrar()
    raise SystemExit("No se recibio ningun frame")

cv2.imwrite("frame_prueba.jpg", frame)

detector = Detector(confianza=0.25)
resultados = detector.modelo.predict(frame, conf=0.25, verbose=False)
cajas = resultados[0].boxes

print("detecciones:", len(cajas))

for caja in cajas:
    clase = int(caja.cls[0])
    conf = float(caja.conf[0])
    x1, y1, x2, y2 = caja.xyxy[0].tolist()
    print(
        f"clase={clase} conf={conf:.2f}"
        f"caja=({x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f})"
    )

cv2.imwrite("deteccion_prueba.jpg", resultados[0].plot())
cam.cerrar()
print("guardados frame_prueba.jpg y deteccion_prueba.jpg")