from logica.tracking import Rastreador

def test_primera_deteccion_es_exacta():
    r = Rastreador(suavizado=0.5)
    r.actualizar((0, 0, 100, 100))
    assert r.caja == (0, 0, 100, 100)

def test_suavizado_a_la_mitad():
    r = Rastreador(suavizado=0.5)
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