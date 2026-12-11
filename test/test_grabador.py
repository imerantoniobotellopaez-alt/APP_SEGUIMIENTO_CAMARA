import cv2
import numpy as np

from logica.grabador import realzar_nitidez


def _nitidez(imagen):
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(gris, cv2.CV_64F).var()


def test_realzar_nitidez_aumenta_detalle():
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    frame[::4, ::4] = 255
    suave = cv2.GaussianBlur(frame, (0, 0), 1.5)

    realzado = realzar_nitidez(suave, 0.5)

    assert _nitidez(realzado) > _nitidez(suave)


def test_realzar_nitidez_desactivado_no_cambia():
    frame = np.zeros((60, 80, 3), dtype=np.uint8)
    assert realzar_nitidez(frame, 0.0) is frame
