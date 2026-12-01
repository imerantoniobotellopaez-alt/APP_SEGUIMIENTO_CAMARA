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