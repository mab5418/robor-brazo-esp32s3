# -*- coding: utf-8 -*-
"""Soporte de cámara OV3660 con inclinación por micro servo SG90.

El soporte se apoya en la bandeja de electrónica, delante del módulo de
control, y se fija con un labio en el borde frontal más dos tornillos M3.
La cámara gira alrededor de un eje paralelo a ``Y``; el SG90 va montado a un
lado del soporte y mueve la placa por un enlace que se calibrará en banco.

Cotas
-----
Todas las medidas se derivan de :mod:`cad.params`:

* ancho y espesor del módulo de cámara de ``COMPONENTES``;
* pared de impresión, tolerancia de impresión y diámetro de tornillo M3 de
  ``CHASIS``;
* separación y diámetro de los *standoffs* de ``BANDEJA``;
* envolvente del micro servo de ``PINZA``, usada **provisionalmente** para el
  SG90 porque el SG90 real no está medido.

Pendiente de prueba física
--------------------------
No se inventan el FOV real, la posición de la lente, los taladros del módulo
OV3660 ni la envolvente exacta del SG90. Esos datos están en
:data:`PENDIENTES` y deben medirse antes de cerrar la pose de visión.
"""

from __future__ import annotations

from math import atan2, degrees, hypot

import cadquery as cq

try:  # Ejecución como paquete: ``python -m cad.camara``
    from . import params as P
    from . import brazo as BRAZO_MOD
    from .geometria import caja, cilindro_y, cilindro_z, compuesto, dimensiones
except ImportError:  # Ejecución directa: ``python cad/camara.py``
    import params as P
    import brazo as BRAZO_MOD
    from geometria import caja, cilindro_y, cilindro_z, compuesto, dimensiones


# ---------------------------------------------------------------------------
# Cotas derivadas
# ---------------------------------------------------------------------------


def _componente_camara() -> P.Componente:
    """Envolvente del módulo de cámara declarada en ``COMPONENTES``."""
    for componente in P.COMPONENTES:
        if "CAM" in componente.nombre.upper():
            return componente
    raise ValueError("No hay un componente de cámara en params.COMPONENTES")


COMPONENTE_CAMARA = _componente_camara()

#: Se usa la sección transversal del módulo, no su largo: el OV3660 real va
#: en placa separada y su longitud está pendiente de medir.
LADO_PLACA = COMPONENTE_CAMARA.ancho
ESPESOR_CAMARA = COMPONENTE_CAMARA.alto

PARED = P.CHASIS.espesor_pared_impresa
TOL = P.CHASIS.tolerancia_impresion
TORNILLO = P.CHASIS.motor_tornillo_diametro

#: Envolvente provisional del SG90 (la del MG90S de la pinza).
SERVO_LARGO = P.PINZA.servo_largo
SERVO_ANCHO = P.PINZA.servo_ancho
SERVO_ALTO = P.PINZA.servo_alto

#: Bandeja: la placa superior del chasis más el espesor de la bandeja.
Z_BANDEJA = P.CHASIS.altura_placa_superior + 2.0 * P.CHASIS.espesor_placa
X_FRENTE_BANDEJA = P.BANDEJA.x + P.BANDEJA.largo / 2.0

#: Placa de cámara de 30 mm de lado, centrada en la zona libre de la bandeja.
LARGO_BASE = LADO_PLACA
X_CENTRO = X_FRENTE_BANDEJA - LARGO_BASE / 2.0

#: Separación entre la cara interior de la mejilla y la cámara.
Y_MEJILLA = LADO_PLACA / 2.0 + TOL
Y_MEJILLA_EXTERIOR = Y_MEJILLA + PARED

#: El servo va al lado derecho (-Y), fuera de la mejilla y del OLED.
Y_SERVO = Y_MEJILLA_EXTERIOR + TOL + PARED + SERVO_ANCHO / 2.0
Y_BASE_MIN = -(Y_SERVO + SERVO_ANCHO / 2.0 + PARED)
Y_BASE_MAX = Y_MEJILLA_EXTERIOR
Y_BASE_CENTRO = (Y_BASE_MIN + Y_BASE_MAX) / 2.0
ANCHO_BASE = Y_BASE_MAX - Y_BASE_MIN

#: La base queda 0,25 mm sobre la bandeja y se fija con el labio frontal.
Z_BASE_INFERIOR = Z_BANDEJA + TOL
Z_BASE = Z_BASE_INFERIOR + PARED

#: Radio máximo del grupo cámara alrededor del pivote. Garantiza que la
#: cámara no choque con la base para cualquier inclinación.
RADIO_GIRO = hypot(PARED + ESPESOR_CAMARA, LADO_PLACA / 2.0)
Z_PIVOTE = Z_BASE + TOL + RADIO_GIRO
ALTO_MEJILLA = Z_PIVOTE - Z_BASE + TORNILLO

#: Tornillos de fijación a la bandeja, en la franja libre delante de la cámara.
X_TORNILLO = X_FRENTE_BANDEJA - P.BANDEJA.diametro_standoff / 2.0
Y_TORNILLOS = (
    -P.BANDEJA.separacion_standoffs / 4.0,
    P.BANDEJA.separacion_standoffs / 4.0,
)

PENDIENTES = (
    "FOV real, orientación y posición de la lente del módulo OV3660: no "
    "constan en cad/params.py; medir en prueba física antes de fijar la pose "
    "de visión.",
    "Envolvente real del SG90: se usa provisionalmente la del MG90S "
    "(PINZA.servo_largo/ancho/alto); sustituir por la medida real.",
    "Sujeción del módulo OV3660 (taladros, conector FFC y separación al "
    "soporte): pendiente de la pieza real.",
    "Enlace servo-cámara y topes de inclinación: definir y calibrar en banco; "
    "el CAD solo reserva el volumen.",
    "Verificar que la cámara no invade el barrido del brazo con q1 < 20° o "
    "giros de torreta fuera de las poses de misión; limitar en firmware.",
    "Taladrar la bandeja usando la base como plantilla para los dos tornillos "
    "M3; la bandeja del CAD no incluye esos agujeros.",
    "Definir el montaje del pasador de giro en la placa (fijo o con "
    "alojamiento) y su retención axial; el CAD los muestra coincidentes.",
)


# ---------------------------------------------------------------------------
# Piezas estáticas
# ---------------------------------------------------------------------------


def base_camara() -> cq.Workplane:
    """Placa de apoyo sobre la bandeja, con agujeros de los tornillos M3."""
    base = caja(
        LARGO_BASE,
        ANCHO_BASE,
        PARED,
        (X_CENTRO, Y_BASE_CENTRO, Z_BASE_INFERIOR + PARED / 2.0),
    )
    for y in Y_TORNILLOS:
        base = base.cut(
            cilindro_z(
                TORNILLO / 2.0 + TOL,
                PARED * 2.0,
                (X_TORNILLO, y, Z_BASE_INFERIOR + PARED / 2.0),
            )
        )
    return base


def labio_bandeja() -> cq.Workplane:
    """Labio que abraza la cara frontal de la bandeja.

    La placa superior del chasis queda por debajo de la bandeja; el labio
    empieza ``TOL`` por encima de su cara superior para no invadirla.
    """
    z_inferior = Z_BANDEJA - P.CHASIS.espesor_placa + TOL
    alto = Z_BASE - z_inferior
    return caja(
        PARED,
        ANCHO_BASE,
        alto,
        (X_FRENTE_BANDEJA + PARED / 2.0, Y_BASE_CENTRO, z_inferior + alto / 2.0),
    )


def pie_bandeja() -> cq.Workplane:
    """Pie con solape que une el labio frontal con la base."""
    pie = caja(
        PARED * 2.0,
        ANCHO_BASE,
        PARED,
        (X_FRENTE_BANDEJA, Y_BASE_CENTRO, Z_BASE_INFERIOR + PARED / 2.0),
    )
    for y in Y_TORNILLOS:
        pie = pie.cut(
            cilindro_z(
                TORNILLO / 2.0 + TOL,
                PARED * 2.0,
                (X_TORNILLO, y, Z_BASE_INFERIOR + PARED / 2.0),
            )
        )
    return pie


def mejilla(signo: float) -> cq.Workplane:
    """Mejilla lateral con el alojamiento del pasador de giro."""
    y = signo * (Y_MEJILLA + PARED / 2.0)
    placa = caja(
        SERVO_LARGO,
        PARED,
        ALTO_MEJILLA,
        (X_CENTRO, y, Z_BASE + ALTO_MEJILLA / 2.0),
    )
    return placa.cut(
        cilindro_y(
            TORNILLO / 2.0 + TOL,
            PARED * 1.5,
            (X_CENTRO, y, Z_PIVOTE),
        )
    )


def cuna_servo() -> cq.Workplane:
    """Marco que centra el SG90 sobre la base."""
    exterior = caja(
        SERVO_LARGO + 2.0 * PARED,
        SERVO_ANCHO + 2.0 * PARED,
        PARED,
        (X_CENTRO, -Y_SERVO, Z_BASE + PARED / 2.0),
    )
    interior = caja(
        SERVO_LARGO + 2.0 * TOL,
        SERVO_ANCHO + 2.0 * TOL,
        PARED * 2.0,
        (X_CENTRO, -Y_SERVO, Z_BASE + PARED / 2.0),
    )
    return exterior.cut(interior)


def servo_sg90() -> cq.Workplane:
    """Envolvente provisional del SG90 (pendiente de medir la pieza real)."""
    return caja(
        SERVO_LARGO,
        SERVO_ANCHO,
        SERVO_ALTO,
        (X_CENTRO, -Y_SERVO, Z_BASE + SERVO_ALTO / 2.0),
    )


def pasador_giro() -> cq.Workplane:
    """Pasador M3 que articula la placa de cámara entre las mejillas."""
    largo = 2.0 * (Y_MEJILLA_EXTERIOR + TOL)
    return cilindro_y(
        TORNILLO / 2.0,
        largo,
        (X_CENTRO, 0.0, Z_PIVOTE),
    )


def forma_soporte() -> cq.Compound:
    """Sólido estático del soporte, sin la cámara móvil ni el pasador."""
    return compuesto(
        (
            base_camara(),
            labio_bandeja(),
            pie_bandeja(),
            mejilla(1.0),
            mejilla(-1.0),
            cuna_servo(),
            servo_sg90(),
        )
    )


# ---------------------------------------------------------------------------
# Cámara móvil
# ---------------------------------------------------------------------------


def _rotar_camara(elemento: cq.Workplane, inclinacion: float) -> cq.Shape:
    """Gira la pieza alrededor del eje del pivote; positivo = hacia abajo."""
    forma = elemento.val()
    return forma.rotate(
        (X_CENTRO, 0.0, Z_PIVOTE),
        (X_CENTRO, 1.0, Z_PIVOTE),
        inclinacion,
    )


def placa_camara(inclinacion: float | None = None) -> cq.Shape:
    """Placa que soporta el módulo de cámara, ya inclinada."""
    angulo = angulo_nominal() if inclinacion is None else float(inclinacion)
    placa = caja(
        PARED,
        LADO_PLACA,
        LADO_PLACA,
        (X_CENTRO + PARED / 2.0, 0.0, Z_PIVOTE),
    )
    return _rotar_camara(placa, angulo)


def volumen_camara(inclinacion: float | None = None) -> cq.Shape:
    """Volumen reservado para el módulo OV3660, ya inclinado."""
    angulo = angulo_nominal() if inclinacion is None else float(inclinacion)
    modulo = caja(
        ESPESOR_CAMARA,
        LADO_PLACA,
        LADO_PLACA,
        (X_CENTRO + PARED + ESPESOR_CAMARA / 2.0, 0.0, Z_PIVOTE),
    )
    return _rotar_camara(modulo, angulo)


def forma_camara(inclinacion: float | None = None) -> cq.Compound:
    """Sólido móvil: placa más volumen reservado de la cámara."""
    return compuesto((placa_camara(inclinacion), volumen_camara(inclinacion)))


def forma_soporte_camara(inclinacion: float | None = None) -> cq.Compound:
    """Soporte completo: parte fija, cámara móvil y pasador."""
    return compuesto(
        (
            forma_soporte(),
            forma_camara(inclinacion),
            pasador_giro(),
        )
    )


# ---------------------------------------------------------------------------
# Orientación nominal
# ---------------------------------------------------------------------------


def angulo_nominal() -> float:
    """Inclinación que apunta al centro de la pelota en la pose RECOGIDA.

    Es una **estimación de diseño** calculada con la posición de la pelota que
    ya resuelve la cinemática. No sustituye a la calibración con la lente real.
    """
    datos = BRAZO_MOD.resumen_pose(P.POSES["RECOGIDA"])
    if not datos.get("valida"):
        raise ValueError("La pose RECOGIDA no tiene solución cinemática")
    _, _, z_pelota = datos["pelota"]
    dx = datos["pelota"][0] - X_CENTRO
    dz = Z_PIVOTE - z_pelota
    return degrees(atan2(dz, dx))


# ---------------------------------------------------------------------------
# Ensamblaje y resumen
# ---------------------------------------------------------------------------


def construir_soporte_camara(
    inclinacion: float | None = None,
) -> cq.Assembly:
    """Ensamblaje del soporte con nombres de pieza para planos."""
    ensamblaje = cq.Assembly(name="soporte_camara")
    ensamblaje.add(base_camara(), name="base_camara", color=cq.Color(0.2, 0.55, 0.75))
    ensamblaje.add(
        labio_bandeja(),
        name="labio_bandeja",
        color=cq.Color(0.2, 0.55, 0.75),
    )
    ensamblaje.add(
        pie_bandeja(),
        name="pie_bandeja",
        color=cq.Color(0.2, 0.55, 0.75),
    )
    ensamblaje.add(mejilla(1.0), name="mejilla_izquierda", color=cq.Color(0.25, 0.6, 0.8))
    ensamblaje.add(mejilla(-1.0), name="mejilla_derecha", color=cq.Color(0.25, 0.6, 0.8))
    ensamblaje.add(cuna_servo(), name="cuna_sg90", color=cq.Color(0.2, 0.55, 0.75))
    ensamblaje.add(servo_sg90(), name="servo_sg90", color=cq.Color(0.6, 0.15, 0.15))
    ensamblaje.add(
        pasador_giro(),
        name="pasador_giro",
        color=cq.Color(0.55, 0.55, 0.6),
    )

    movil = cq.Assembly(name="camara_movil")
    movil.add(placa_camara(inclinacion), name="placa_camara", color=cq.Color(0.9, 0.65, 0.2))
    movil.add(
        volumen_camara(inclinacion),
        name="volumen_camara_reservado",
        color=cq.Color(0.15, 0.35, 0.65),
    )
    ensamblaje.add(movil, name="camara_movil")
    return ensamblaje


def resumen_camara() -> dict:
    """Datos del soporte para informes y planos."""
    return {
        "base_mm": (
            round(LARGO_BASE, 2),
            round(ANCHO_BASE, 2),
            round(PARED, 2),
        ),
        "pivote_mm": (round(X_CENTRO, 2), 0.0, round(Z_PIVOTE, 2)),
        "angulo_nominal_deg": round(angulo_nominal(), 2),
        "placa_lado_mm": round(LADO_PLACA, 2),
        "volumen_camara_mm": (
            round(ESPESOR_CAMARA, 2),
            round(LADO_PLACA, 2),
            round(LADO_PLACA, 2),
        ),
        "servo_provisional_mm": (
            round(SERVO_LARGO, 2),
            round(SERVO_ANCHO, 2),
            round(SERVO_ALTO, 2),
        ),
        "pendientes": list(PENDIENTES),
    }


if __name__ == "__main__":
    soporte = forma_soporte()
    movil = forma_camara()
    completo = forma_soporte_camara()
    print("Soporte de cámara OV3660 + SG90")
    print(
        f"  Base ................. {LARGO_BASE:.1f} x {ANCHO_BASE:.1f} x "
        f"{PARED:.1f} mm"
    )
    print(
        f"  Pivote ............... ({X_CENTRO:.1f}, 0.0, {Z_PIVOTE:.1f}) mm"
    )
    print(f"  Inclinación nominal .. {angulo_nominal():.2f}° hacia abajo")
    print(
        "  Envolvente soporte ... "
        + " x ".join(f"{v:.1f}" for v in dimensiones(soporte))
        + " mm"
    )
    print(
        "  Envolvente cámara .... "
        + " x ".join(f"{v:.1f}" for v in dimensiones(movil))
        + " mm"
    )
    print(
        "  Envolvente completa .. "
        + " x ".join(f"{v:.1f}" for v in dimensiones(completo))
        + " mm"
    )
    print("\nPendiente de prueba física:")
    for pendiente in PENDIENTES:
        print(f"  - {pendiente}")
