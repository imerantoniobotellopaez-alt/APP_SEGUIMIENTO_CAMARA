import os
import sys


def ruta_recurso(*partes):
    base = getattr(sys, "_MEIPASS", None)
    if base is None:
        base = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
    return os.path.join(base, *partes)
