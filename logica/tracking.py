import math


class Rastreador:
    def __init__(
        self,
        suavizado=0.3,
        olvido=8,
        vel_suavizado=0.25,
        anticipacion=0.0,
        salto_maximo=120,
        umbral_quieto=2.0,
        adaptativo=False,
    ):
        self.suavizado = suavizado
        self.olvido = olvido
        self.vel_suavizado = vel_suavizado
        self.anticipacion = anticipacion
        self.salto_maximo = salto_maximo
        self.umbral_quieto = umbral_quieto
        self.adaptativo = adaptativo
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

        movimiento = 0.0
        if self._ultima is not None and not reaparece:
            instantanea = [n - u for n, u in zip(deteccion, self._ultima)]
            if max(abs(v) for v in instantanea) > self.salto_maximo:
                self._reenganchar(deteccion)
                return
            if max(abs(v) for v in instantanea) < self.umbral_quieto:
                self._velocidad = tuple(
                    v * 0.5 for v in self._velocidad
                )
                return
            movimiento = max(abs(v) for v in instantanea)
            self._velocidad = [
                anterior + (nueva - anterior) * self.vel_suavizado
                for anterior, nueva in zip(self._velocidad, instantanea)
            ]
        else:
            self._velocidad = (0.0, 0.0, 0.0, 0.0)

        self._ultima = [float(v) for v in deteccion]
        factor = self._factor(movimiento)
        self._caja = [
            anterior + (nueva - anterior) * factor
            for anterior, nueva in zip(self._caja, deteccion)
        ]

    def _factor(self, movimiento):
        if not self.adaptativo:
            return self.suavizado
        return min(0.8, self.suavizado + movimiento / 50.0)

    def reiniciar(self):
        self._caja = None
        self._ultima = None
        self._velocidad = (0.0, 0.0, 0.0, 0.0)
        self.fallos = 0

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
    def caja_flotante(self):
        if self._caja is None:
            return None
        predicha = [
            posicion + velocidad * self.anticipacion
            for posicion, velocidad in zip(self._caja, self._velocidad)
        ]
        return tuple(float(v) for v in predicha)

    @property
    def caja(self):
        caja = self.caja_flotante
        if caja is None:
            return None
        return tuple(int(round(v)) for v in caja)


ENCUADRES = {
    "Plano general": (1.0, 0.35),
    "Cuerpo completo": (1.0, 0.05),
    "Hasta rodillas": (0.85, 0.05),
    "Hasta medio muslo": (0.75, 0.05),
    "Hasta cintura": (0.65, 0.05),
}

FORMATOS = {
    "16:9": 16 / 9,
    "9:16": 9 / 16,
}

MAX_AMPLIACION_VERTICAL = 2.5


def ratio_formato(nombre):
    return FORMATOS.get(nombre, FORMATOS["16:9"])


def tamano_salida(alto_fuente, formato="16:9"):
    vertical = formato == "9:16"

    if alto_fuente >= 1080:
        return (1080, 1920) if vertical else (1920, 1080)

    return (720, 1280) if vertical else (1280, 720)


def minimo_alto_ventana(alto_fuente, formato="16:9"):
    if formato != "9:16":
        return 0.0

    _, alto_salida = tamano_salida(alto_fuente, formato)
    return min(
        float(alto_fuente),
        alto_salida / MAX_AMPLIACION_VERTICAL,
    )


def calcular_recorte(
    caja,
    ancho,
    alto,
    ratio=16 / 9,
    margen=0.35,
    fraccion_cuerpo=1.0,
    minimo_alto=0.0,
):
    x1, y1, x2, y2 = caja

    ancho_persona = x2 - x1
    alto_persona = y2 - y1

    alto_util = alto_persona * fraccion_cuerpo
    centro_x = (x1 + x2) / 2
    centro_y = y1 + alto_util / 2

    alto_ventana = max(alto_util * (1 + margen), minimo_alto)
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
        float(x),
        float(y),
        float(x + ancho_ventana),
        float(y + alto_ventana),
    )


class EncuadreSuave:
    def __init__(
        self,
        alpha_centro=0.12,
        alpha_tamano=0.03,
        umbral_centro=0.75,
        umbral_tamano=1.5,
        umbral_tamano_rel=0.015,
    ):
        self.alpha_centro = alpha_centro
        self.alpha_tamano = alpha_tamano
        self.umbral_centro = umbral_centro
        self.umbral_tamano = umbral_tamano
        self.umbral_tamano_rel = umbral_tamano_rel
        self._centro = None
        self._tamano = None
        self._crop = None

    def reiniciar(self):
        self._centro = None
        self._tamano = None
        self._crop = None

    def calcular(
        self,
        ancho,
        alto,
        caja,
        fraccion,
        margen,
        ratio=16 / 9,
        minimo_alto=0.0,
    ):
        if caja is None:
            return None

        x1, y1, x2, y2 = calcular_recorte(
            caja,
            ancho,
            alto,
            ratio=ratio,
            margen=margen,
            fraccion_cuerpo=fraccion,
            minimo_alto=minimo_alto,
        )
        centro_objetivo = ((x1 + x2) / 2.0, (y1 + y2) / 2.0)
        tamano_objetivo = (x2 - x1, y2 - y1)

        if self._centro is None:
            self._centro = centro_objetivo
            self._tamano = tamano_objetivo
        else:
            centro = []
            for actual, nuevo in zip(self._centro, centro_objetivo):
                if abs(nuevo - actual) < self.umbral_centro:
                    centro.append(actual)
                else:
                    centro.append(
                        actual + (nuevo - actual) * self.alpha_centro
                    )
            self._centro = tuple(centro)

            tamano = []
            for actual, nuevo in zip(self._tamano, tamano_objetivo):
                umbral = max(
                    self.umbral_tamano,
                    actual * self.umbral_tamano_rel,
                )
                if abs(nuevo - actual) <= umbral:
                    tamano.append(actual)
                else:
                    tamano.append(
                        actual + (nuevo - actual) * self.alpha_tamano
                    )
            self._tamano = tuple(tamano)

        ancho_ventana = max(16, min(int(round(self._tamano[0])), ancho))
        alto_ventana = max(16, min(int(round(self._tamano[1])), alto))

        x = int(round(self._centro[0] - ancho_ventana / 2.0))
        y = int(round(self._centro[1] - alto_ventana / 2.0))
        x = max(0, min(x, ancho - ancho_ventana))
        y = max(0, min(y, alto - alto_ventana))

        if self._crop is not None:
            px, py, pw, ph = self._crop
            if (
                abs(x - px) <= 1
                and abs(y - py) <= 1
                and abs(ancho_ventana - pw) <= 1
                and abs(alto_ventana - ph) <= 1
            ):
                return self._crop

        self._crop = (x, y, ancho_ventana, alto_ventana)
        return self._crop


def _iou(caja_a, caja_b):
    ax1, ay1, ax2, ay2 = caja_a
    bx1, by1, bx2, by2 = caja_b

    x1 = max(ax1, bx1)
    y1 = max(ay1, by1)
    x2 = min(ax2, bx2)
    y2 = min(ay2, by2)

    if x2 <= x1 or y2 <= y1:
        return 0.0

    interseccion = (x2 - x1) * (y2 - y1)
    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    union = area_a + area_b - interseccion

    if union <= 0:
        return 0.0

    return interseccion / union


def elegir_expositor(detecciones, referencia=None, estricto=False):
    if not detecciones:
        return None

    cajas = []
    for deteccion in detecciones:
        if len(deteccion) >= 5:
            x1, y1, x2, y2, confianza = deteccion
        else:
            x1, y1, x2, y2 = deteccion
            confianza = 0.0
        cajas.append(
            (
                int(x1),
                int(y1),
                int(x2),
                int(y2),
                float(confianza),
            )
        )

    if referencia is None:
        mejor = max(
            cajas,
            key=lambda caja: (caja[2] - caja[0]) * (caja[3] - caja[1]),
        )
        return mejor[:4]

    rx1, ry1, rx2, ry2 = referencia
    ancho_ref = max(1.0, rx2 - rx1)
    alto_ref = max(1.0, ry2 - ry1)
    centro_ref_x = (rx1 + rx2) / 2.0
    centro_ref_y = (ry1 + ry2) / 2.0
    area_ref = ancho_ref * alto_ref

    mejor = None
    mejor_puntaje = None

    for x1, y1, x2, y2, confianza in cajas:
        ancho = max(1.0, x2 - x1)
        alto = max(1.0, y2 - y1)
        centro_x = (x1 + x2) / 2.0
        centro_y = (y1 + y2) / 2.0

        iou = _iou((rx1, ry1, rx2, ry2), (x1, y1, x2, y2))
        distancia = math.hypot(
            centro_x - centro_ref_x,
            centro_y - centro_ref_y,
        ) / max(1.0, (ancho_ref + alto_ref) / 2.0)
        cambio_tamano = abs((ancho * alto) - area_ref) / max(1.0, area_ref)

        puntaje = (
            2.0 * iou
            - 0.5 * distancia
            - 0.3 * cambio_tamano
            + 0.1 * confianza
        )

        if mejor_puntaje is None or puntaje > mejor_puntaje:
            mejor_puntaje = puntaje
            mejor = (x1, y1, x2, y2, confianza)

    if mejor is None:
        return None

    centro_x = (mejor[0] + mejor[2]) / 2.0
    centro_y = (mejor[1] + mejor[3]) / 2.0
    distancia = math.hypot(
        centro_x - centro_ref_x,
        centro_y - centro_ref_y,
    ) / max(1.0, (ancho_ref + alto_ref) / 2.0)
    iou_mejor = _iou((rx1, ry1, rx2, ry2), mejor[:4])

    if estricto:
        if iou_mejor < 0.05 and distancia > 0.9:
            return None
    elif iou_mejor < 0.02 and distancia > 1.5:
        return None

    return mejor[:4]


def elegir_por_punto(detecciones, punto, margen=1.0):
    if not detecciones or punto is None:
        return None

    px, py = punto
    dentro = []

    for deteccion in detecciones:
        x1, y1, x2, y2 = deteccion[:4]
        if x1 <= px <= x2 and y1 <= py <= y2:
            area = max(1, (x2 - x1) * (y2 - y1))
            dentro.append((area, deteccion))

    if dentro:
        return min(dentro, key=lambda item: item[0])[1][:4]

    def distancia(deteccion):
        x1, y1, x2, y2 = deteccion[:4]
        return math.hypot(
            px - (x1 + x2) / 2.0,
            py - (y1 + y2) / 2.0,
        )

    mejor = min(detecciones, key=distancia)
    x1, y1, x2, y2 = mejor[:4]
    limite = max(60.0, (x2 - x1 + y2 - y1) / 2.0) * margen

    if distancia(mejor) <= limite:
        return mejor[:4]

    return None
