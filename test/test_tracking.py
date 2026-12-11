import math

from logica.tracking import (
    ENCUADRES,
    EncuadreSuave,
    Rastreador,
    calcular_recorte,
    elegir_expositor,
    elegir_por_punto,
    ratio_formato,
    tamano_salida,
)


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


def test_recorte_vertical_es_9_16():
    x1, y1, x2, y2 = calcular_recorte(
        (260, 80, 380, 500),
        640,
        480,
        ratio=9 / 16,
    )
    assert x1 >= 0 and y1 >= 0
    assert x2 <= 640 and y2 <= 480
    assert abs((x2 - x1) / (y2 - y1) - 9 / 16) < 0.02


def test_tamano_salida_vertical():
    assert ratio_formato("9:16") == 9 / 16
    assert tamano_salida(1440, "9:16") == (1080, 1920)
    assert tamano_salida(720, "9:16") == (720, 1280)
    assert tamano_salida(1440, "16:9") == (1920, 1080)


def test_elegir_expositor_mantiene_al_mismo():
    referencia = (100, 100, 200, 400)
    detecciones = [
        (110, 105, 210, 405, 0.9),
        (300, 100, 400, 400, 0.8),
    ]
    assert elegir_expositor(detecciones, referencia) == (110, 105, 210, 405)


def test_elegir_expositor_sin_referencia_elige_el_mas_grande():
    detecciones = [
        (0, 0, 50, 50, 0.9),
        (100, 100, 300, 400, 0.8),
    ]
    assert elegir_expositor(detecciones) == (100, 100, 300, 400)


def test_elegir_expositor_rechaza_salto_raro():
    referencia = (100, 100, 200, 400)
    detecciones = [(1000, 100, 1100, 400, 0.9)]
    assert elegir_expositor(detecciones, referencia) is None


def test_elegir_por_punto_elige_la_persona_bajo_el_clic():
    detecciones = [
        (0, 0, 100, 200, 0.9),
        (300, 50, 400, 250, 0.8),
    ]
    assert elegir_por_punto(detecciones, (350, 100)) == (300, 50, 400, 250)


def test_elegir_por_punto_ignora_clic_lejano():
    detecciones = [(0, 0, 100, 200, 0.9)]
    assert elegir_por_punto(detecciones, (900, 900)) is None


def test_estricto_no_salta_a_otra_persona():
    referencia = (100, 100, 200, 400)
    detecciones = [(600, 100, 700, 400, 0.9)]
    assert elegir_expositor(detecciones, referencia, estricto=True) is None


def test_ruido_pequeno_no_mueve_la_caja():
    r = Rastreador()
    r.actualizar((100, 100, 200, 300))
    for _ in range(20):
        r.actualizar((101, 99, 201, 301))
    assert r.caja == (100, 100, 200, 300)


def test_encuadre_suave_ignora_temblor():
    enc = EncuadreSuave()
    fraccion, margen = ENCUADRES["Hasta medio muslo"]
    rects = []
    for i in range(300):
        dx = round(3 * math.sin(i * 1.7))
        dy = round(2 * math.cos(i * 2.3))
        caja = (480 + dx, 80 + dy, 580 + dx, 320 + dy)
        rects.append(enc.calcular(1280, 720, caja, fraccion, margen))

    movimiento = sum(
        sum(abs(a - b) for a, b in zip(uno, otro))
        for uno, otro in zip(rects, rects[1:])
    )
    assert movimiento <= 20


def test_encuadre_suave_sigue_a_la_persona():
    enc = EncuadreSuave()
    fraccion, margen = ENCUADRES["Hasta medio muslo"]

    for i in range(180):
        dx = 200 * i / 179
        enc.calcular(
            1280,
            720,
            (480 + dx, 80, 580 + dx, 320),
            fraccion,
            margen,
        )

    x, _, ancho, _ = enc.calcular(
        1280,
        720,
        (680, 80, 780, 320),
        fraccion,
        margen,
    )
    centro = x + ancho / 2
    assert abs(centro - 730) < 25

