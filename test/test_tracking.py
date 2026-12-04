from logica.tracking import Rastreador, calcular_recorte

class Rastreador:
    def __init__(self, suavizado=0.4, olvido=8,
                vel_suavizado=0.5, anticipacion=1.0, salto_maximo=120):
        self.suavizado = suavizado
        self.olvido = olvido
        self.vel_suavizado = vel_suavizado
        self.anticipacion = anticipacion
        self.salto_maximo = salto_maximo
        self._caja = None
        self._ultima = None
        self._velocidad = (0.0, 0.0, 0.0, 0.0)
        self.fallos = 0

    def actualizar(self, deteccion):
        if deteccion is None:
            self.fallos += 1
            if self.fallos > self.olvido:
                self._olvidar()
            return

        reaparece = self.fallos > 0
        self.fallos = 0

        if self._caja is None:
            self._caja = [float(v) for v in deteccion]
            self._ultima = [float(v) for v in deteccion]
            return

        if self._ultima is not None and not reaparece:
            instantanea = [n - u for n, u in zip(deteccion, self._ultima)]
            if max(abs(v) for v in instantanea) > self.salto_maximo:
                self._reenganchar(deteccion)
                return
            self._velocidad = [
                anterior + (nueva - anterior) * self.vel_suavizado
                for anterior, nueva in zip(self._velocidad, instantanea)
            ]
        else: 
            self._velocidad = (0.0, 0.0, 0.0, 0.0)

        self._ultima = [float(v) for v in deteccion]
        self._caja = [
            anterior + (nueva - anterior) * self.suavizado
            for anterior, nueva in zip(self._caja, deteccion)
        ]

    def _reenganchar(self, deteccion):
        caja = [float(v) for v in deteccion]
        self._caja = caja
        self._ultima = caja
        self._velocidad = (0.0, 0.0, 0.0, 0.0)
    
    def _olvidar(self):
        self._caja = None
        self._ultima = None
        self._velocidad = (0.0, 0.0, 0.0, 0.0)
    
    @property
    def caja(self):
        if self._caja is None:
            return None
        predicha = [
            posicion + velocidad * self.anticipacion
            for posicion, velocidad in zip(self._caja, self._velocidad)
        ]
        return tuple(int(round(v)) for v in predicha)
    

def test_primera_deteccion_es_exacta():
    r = Rastreador(suavizado=0.5)
    r.actualizar((0, 0, 100, 100))
    assert r.caja == (0, 0, 100, 100)

def test_suavizado_a_la_mitad():
    r = Rastreador(suavizado=0.5, anticipacion=0.0)
    r.actualizar((0, 0, 100, 100))
    r.actualizar((0, 0, 200, 200))
    assert r.caja == (0, 0, 150, 150)

def test_olvida_tras_fallos():
    r = Rastreador(olvido=2)
    r.actualizar((10, 10, 20, 20))
    r.actualizar(None)
    r.actualizar(None)
    assert r.caja is not None
    r.actualizar(None)
    assert r.caja is None

def test_anticipacion_adelanta_la_caja():
    sin = Rastreador(suavizado=0.4, vel_suavizado=1.0, anticipacion=0.0)
    con = Rastreador(suavizado=0.4, vel_suavizado=1.0, anticipacion=1.0)

    for x in range(100, 160, 10):
        deteccion = (x, 0, x + 50, 50)
        sin.actualizar(deteccion)
        con.actualizar(deteccion)

    assert sin.caja[0] == 136
    assert con.caja[0] == 146

def test_quieto_no_predice():
    r = Rastreador()
    for _ in range(5):
        r.actualizar((100, 100, 200, 200))
    assert r.caja == (100, 100, 200, 200)

def test_salto_grande_reengancha():
    r = Rastreador()
    r.actualizar((0, 0, 50, 50))
    r.actualizar((500, 300, 600, 400))
    assert r.caja == (500, 300, 600, 400)

def test_recorte_centrado_es_16_9():
    x1, y1, x2, y2 = calcular_recorte((280, 140, 360, 340), 640, 480)
    assert x1 >= 0 and y1 >= 0 
    assert x2 <= 640 and y2 <= 480
    assert abs((x2 - x1) / (y2 - y1) - 16 / 9) < 0.02

def test_recorte_se_pega_al_borde_izquierdo():
    x1, y1, x2, y2 = calcular_recorte((0, 100, 60, 400), 640, 480)
    assert x1 == 0
    assert x2 == 640
    assert y2 - y1 == 360