class  Rastreador:
    def __init__(self, suavizado=0.4, olvido=8):
        self.suavizado = suavizado
        self.olvido = olvido
        self._caja = None
        self.fallos = 0

    def actualizar(self, deteccion):
        if deteccion is None:
            self.fallos += 1
            if self.fallos > self.olvido:
                self._caja = None
            return

        self.fallos = 0

        if self._caja is None:
            self._caja = [float(v) for v in deteccion]
            return
        
        self._caja = [
            anterior + (nueva - anterior) * self.suavizado
            for anterior, nueva in zip(self._caja, deteccion)
        ]

    @property
    def caja(self):
        if self._caja is None:
            return None
        return tuple(int(round(v)) for v in self._caja)

ENCUADRES = {
    "Plano general": (1.0, 0.35),
    "Cuerpo completo": (1.0, 0.05),
    "Hasta rodillas": (0.85, 0.05),
    "Hasta medio muslo": (0.75, 0.05),
    "Hasta cintura": (0.65, 0.05),
}

def calcular_recorte(caja, ancho, alto, ratio=16 / 9, margen=0.35, fraccion_cuerpo=1.0):
    x1, y1, x2, y2 = caja

    ancho_persona = x2 - x1
    alto_persona = y2 - y1

    alto_util = alto_persona * fraccion_cuerpo
    centro_x = (x1 + x2) / 2
    centro_y = y1 + alto_util / 2

    alto_ventana = alto_util * (1 + margen)
    ancho_ventana = alto_ventana * ratio
    ancho_ventana = max(ancho_ventana, ancho_persona * (1 + margen))
    alto_ventana = ancho_ventana / ratio

    if ancho_ventana > ancho:
        ancho_ventana = ancho
        alto_ventana = ancho / ratio
    if alto_ventana > alto:
        alto_ventana = alto
        ancho_ventana = alto * ratio

    x = max(0, min(centro_x - ancho_ventana / 2, ancho - ancho_ventana))
    y = max(0, min(centro_y - alto_ventana / 2, alto - alto_ventana))

    return (
        int(round(x)),
        int(round(y)),
        int(round(x + ancho_ventana)),
        int(round(y + alto_ventana)),
    )