# -*- coding: utf-8 -*-
"""Chasis diferencial de doble fabricación.

Dos variantes comparten las mismas cotas de :mod:`cad.params`:

* ``carton``: placas de trupan de 3 mm con encastres y paredes desmontables.
* ``impreso``: paredes de 2,4 mm sin encastres, pensadas para impresión 3D.

El chasis incluye los soportes de los dos motores TT 48:1, las ruedas de
Ø70 mm, la rueda loca delantera, la torreta del hombro a 110 mm y la bandeja
de electrónica. Las cotas de motor y componentes son envolventes de diseño.
"""

from __future__ import annotations

import cadquery as cq

try:
    from . import params as P
    from .geometria import caja, cilindro_y, cilindro_z, compuesto
except ImportError:
    import params as P
    from geometria import caja, cilindro_y, cilindro_z, compuesto

MODOS = ("carton", "impreso")


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------


def _espesor(modo: str) -> float:
    if modo == "carton":
        return P.CHASIS.espesor_placa
    if modo == "impreso":
        return P.CHASIS.espesor_pared_impresa
    raise ValueError(f"Modo de fabricación desconocido: {modo}")


def _z_base() -> float:
    return P.CHASIS.altura_placa_inferior


def _z_base_superior() -> float:
    return _z_base() + P.CHASIS.espesor_placa


def _z_techo() -> float:
    return P.CHASIS.altura_placa_superior


def _z_techo_superior() -> float:
    return _z_techo() + P.CHASIS.espesor_placa


def _x_encastres() -> tuple[float, ...]:
    """Cuatro posiciones de encastre por pared lateral, lejos del motor."""
    e = P.CHASIS.ancho_encastre
    mitad = P.CHASIS.largo / 2.0
    return (-mitad + e, -mitad + 3.0 * e, mitad - 3.0 * e, mitad - e)


def _y_encastres() -> tuple[float, ...]:
    e = P.CHASIS.ancho_encastre
    mitad = P.CHASIS.ancho / 2.0
    return (-mitad + e, -mitad + 3.0 * e, mitad - 3.0 * e, mitad - e)


# ---------------------------------------------------------------------------
# Placas y paredes
# ---------------------------------------------------------------------------


def placa_base(modo: str = "carton") -> cq.Workplane:
    """Placa inferior con ranuras para los encastres de las paredes."""
    e = P.CHASIS.espesor_placa
    z = _z_base() + e / 2.0
    placa = caja(P.CHASIS.largo, P.CHASIS.ancho, e, (0.0, 0.0, z))
    if modo == "carton":
        y_pared = P.CHASIS.ancho / 2.0 - _espesor(modo) / 2.0
        for signo in (1.0, -1.0):
            for x in _x_encastres():
                ranura = caja(
                    P.CHASIS.ancho_encastre,
                    _espesor(modo) + P.CHASIS.holgura_encastre,
                    e * 1.2,
                    (x, signo * y_pared, z),
                )
                placa = placa.cut(ranura)
        x_pared = P.CHASIS.largo / 2.0 - _espesor(modo) / 2.0
        for signo in (1.0, -1.0):
            for y in _y_encastres():
                ranura = caja(
                    _espesor(modo) + P.CHASIS.holgura_encastre,
                    P.CHASIS.ancho_encastre,
                    e * 1.2,
                    (signo * x_pared, y, z),
                )
                placa = placa.cut(ranura)
    return placa


def placa_superior(modo: str = "carton") -> cq.Workplane:
    """Placa superior con ranuras, hueco de torreta y paso de cables."""
    e = P.CHASIS.espesor_placa
    z = _z_techo() + e / 2.0
    placa = caja(P.CHASIS.largo, P.CHASIS.ancho, e, (0.0, 0.0, z))
    if modo == "carton":
        y_pared = P.CHASIS.ancho / 2.0 - _espesor(modo) / 2.0
        for signo in (1.0, -1.0):
            for x in _x_encastres():
                ranura = caja(
                    P.CHASIS.ancho_encastre,
                    _espesor(modo) + P.CHASIS.holgura_encastre,
                    e * 1.2,
                    (x, signo * y_pared, z),
                )
                placa = placa.cut(ranura)
        x_pared = P.CHASIS.largo / 2.0 - _espesor(modo) / 2.0
        for signo in (1.0, -1.0):
            for y in _y_encastres():
                ranura = caja(
                    _espesor(modo) + P.CHASIS.holgura_encastre,
                    P.CHASIS.ancho_encastre,
                    e * 1.2,
                    (signo * x_pared, y, z),
                )
                placa = placa.cut(ranura)
    # Hueco central para la torreta del hombro.
    placa = placa.cut(
        cilindro_z(P.BRAZO.torre_radio + 1.0, e * 2.0, (0.0, 0.0, z))
    )
    # Paso de cables junto a la torreta.
    placa = placa.cut(cilindro_z(6.0, e * 2.0, (-30.0, 0.0, z)))
    return placa


def pared_lateral(signo: float, modo: str = "carton") -> cq.Workplane:
    """Pared lateral con encastres y ventana para el motor TT."""
    e = _espesor(modo)
    y = signo * (P.CHASIS.ancho / 2.0 - e / 2.0)
    z0 = _z_base_superior()
    z1 = _z_techo()
    pared = caja(
        P.CHASIS.largo,
        e,
        z1 - z0,
        (0.0, y, (z0 + z1) / 2.0),
    )
    if modo == "carton":
        for x in _x_encastres():
            inferior = caja(P.CHASIS.ancho_encastre, e, e, (x, y, _z_base() + e / 2.0))
            superior = caja(P.CHASIS.ancho_encastre, e, e, (x, y, _z_techo() + e / 2.0))
            pared = pared.union(inferior).union(superior)
    # Ventana para la envolvente del motor.
    z_motor = P.CHASIS.altura_eje_rueda
    ventana = caja(
        P.CHASIS.motor_largo + 2.0 * P.CHASIS.holgura_encastre,
        e * 3.0,
        P.CHASIS.motor_alto + 2.0 * P.CHASIS.holgura_encastre,
        (-P.CHASIS.motor_eje_offset_x, y, z_motor),
    )
    return pared.cut(ventana)


def pared_frontal(signo: float, modo: str = "carton") -> cq.Workplane:
    """Pared delantera o trasera con encastres."""
    e = _espesor(modo)
    x = signo * (P.CHASIS.largo / 2.0 - e / 2.0)
    z0 = _z_base_superior()
    z1 = _z_techo()
    pared = caja(
        e,
        P.CHASIS.ancho,
        z1 - z0,
        (x, 0.0, (z0 + z1) / 2.0),
    )
    if modo == "carton":
        for y in _y_encastres():
            inferior = caja(e, P.CHASIS.ancho_encastre, e, (x, y, _z_base() + e / 2.0))
            superior = caja(e, P.CHASIS.ancho_encastre, e, (x, y, _z_techo() + e / 2.0))
            pared = pared.union(inferior).union(superior)
    return pared


# ---------------------------------------------------------------------------
# Tracción
# ---------------------------------------------------------------------------


def motor(signo: float) -> cq.Workplane:
    """Envolvente del motor TT y su eje de salida."""
    y = signo * P.CHASIS.y_motor
    z = P.CHASIS.altura_eje_rueda
    cuerpo = caja(
        P.CHASIS.motor_largo,
        P.CHASIS.motor_ancho,
        P.CHASIS.motor_alto,
        (-P.CHASIS.motor_eje_offset_x, y, z),
    )
    y_eje = y + signo * (P.CHASIS.motor_ancho / 2.0 + P.CHASIS.motor_eje_largo / 2.0)
    eje = cilindro_y(
        P.CHASIS.motor_eje_diametro / 2.0,
        P.CHASIS.motor_eje_largo,
        (0.0, y_eje, z),
    )
    return cuerpo.union(eje)


def soporte_motor(signo: float) -> cq.Workplane:
    """Cuna impresa que abraza el motor y deja pasar el eje."""
    margen = 2.0
    y = signo * P.CHASIS.y_motor
    z = P.CHASIS.altura_eje_rueda
    exterior = caja(
        P.CHASIS.motor_largo + 2.0 * margen,
        P.CHASIS.motor_ancho + 2.0 * margen,
        P.CHASIS.motor_alto + 2.0 * margen,
        (-P.CHASIS.motor_eje_offset_x, y, z),
    )
    interior = caja(
        P.CHASIS.motor_largo + 0.4,
        P.CHASIS.motor_ancho + 0.4,
        P.CHASIS.motor_alto + 0.4,
        (-P.CHASIS.motor_eje_offset_x, y, z),
    )
    cuna = exterior.cut(interior)
    # Agujero de eje en la cara exterior.
    y_cara = y + signo * (P.CHASIS.motor_ancho / 2.0 + margen / 2.0)
    cuna = cuna.cut(
        cilindro_y(
            P.CHASIS.motor_eje_diametro / 2.0 + 0.4,
            margen * 2.0,
            (0.0, y_cara, z),
        )
    )
    return cuna


def rueda(signo: float) -> cq.Workplane:
    """Rueda motriz (diámetro y ancho de ``CHASIS``) con cubo."""
    y = signo * P.CHASIS.y_rueda
    z = P.CHASIS.altura_eje_rueda
    neumatico = cilindro_y(
        P.CHASIS.radio_rueda,
        P.CHASIS.rueda_ancho,
        (0.0, y, z),
    )
    cubo = cilindro_y(
        P.CHASIS.rueda_diametro * 0.18,
        8.0,
        (0.0, y + signo * 4.0, z),
    )
    return neumatico.union(cubo)


def horquilla_rueda_loca() -> cq.Workplane:
    """Horquilla impresa de la rueda loca delantera."""
    x = P.CHASIS.rueda_loca_x
    z = P.CHASIS.rueda_loca_diametro / 2.0
    ancho_horquilla = P.CHASIS.rueda_loca_ancho + 4.0
    placas = []
    for signo in (1.0, -1.0):
        placas.append(
            caja(
                18.0,
                2.0,
                14.0,
                (x - 2.0, signo * ancho_horquilla / 2.0, z + 1.0),
            )
        )
    puente = caja(
        14.0,
        ancho_horquilla + 4.0,
        3.0,
        (P.CHASIS.largo / 2.0 + 4.0, 0.0, z + 8.0),
    )
    riser = caja(
        4.0,
        ancho_horquilla + 4.0,
        z + 8.0 - _z_base() + 1.5,
        (P.CHASIS.largo / 2.0 + 1.0, 0.0, (_z_base() + z + 8.0) / 2.0),
    )
    return placas[0].union(placas[1]).union(puente).union(riser)


def rueda_loca() -> cq.Workplane:
    """Rueda loca delantera con su horquilla impresa."""
    x = P.CHASIS.rueda_loca_x
    z = P.CHASIS.rueda_loca_diametro / 2.0
    rueda = cilindro_y(
        P.CHASIS.rueda_loca_diametro / 2.0,
        P.CHASIS.rueda_loca_ancho,
        (x, 0.0, z),
    )
    return rueda.union(horquilla_rueda_loca())


# ---------------------------------------------------------------------------
# Torreta del hombro y electrónica
# ---------------------------------------------------------------------------


def torre_hombro() -> cq.Workplane:
    """Torreta vertical que lleva el eje del hombro a 110 mm.

    La torreta termina 20 mm por debajo del eje; la horquilla ocupa ese tramo
    y deja libre el disco del hombro.
    """
    z0 = _z_techo_superior()
    z1 = P.BRAZO.altura_eje_hombro - P.BRAZO.yugo_alto
    altura = z1 - z0
    cilindro = cilindro_z(
        P.BRAZO.torre_radio,
        altura,
        (0.0, 0.0, z0 + altura / 2.0),
    )
    brida = cilindro_z(
        P.BRAZO.torre_radio + 4.0,
        3.0,
        (0.0, 0.0, z0 + 1.5),
    )
    return cilindro.union(brida)


def yugo_hombro() -> cq.Workplane:
    """Horquilla que sujeta el eje del hombro y el collar de apriete."""
    z = P.BRAZO.altura_eje_hombro
    y = P.BRAZO.yugo_ancho / 2.0
    alto = P.BRAZO.yugo_alto
    piezas = []
    for signo in (1.0, -1.0):
        placa = caja(
            30.0,
            P.BRAZO.yugo_espesor,
            alto,
            (0.0, signo * y, z - alto / 2.0),
        )
        placa = placa.cut(
            cilindro_y(
                P.BRAZO.eje_hombro_radio,
                10.0,
                (0.0, signo * y, z),
            )
        )
        piezas.append(placa)
    horquilla = piezas[0].union(piezas[1])

    # Collar de apriete del acople rápido, sobre la cara exterior derecha.
    y_collar = P.ACOPLE.y_acople
    collar = cilindro_y(
        P.ACOPLE.brida_radio_exterior,
        P.ACOPLE.brida_espesor,
        (0.0, y_collar, z),
    )
    collar = collar.cut(
        cilindro_y(
            P.ACOPLE.brida_radio + P.ACOPLE.juego,
            P.ACOPLE.brida_espesor * 1.2,
            (0.0, y_collar, z),
        )
    )
    z_taladro = z + (P.ACOPLE.brida_radio_exterior + P.ACOPLE.brida_radio) / 2.0
    collar = collar.cut(
        cilindro_z(
            P.ACOPLE.pasador_diametro / 2.0,
            P.ACOPLE.brida_radio_exterior - P.ACOPLE.brida_radio + 2.0,
            (0.0, y_collar, z_taladro),
        )
    )
    return horquilla.union(collar)


def servo_hombro() -> cq.Workplane:
    """Envolvente del servo digital de 35 kg·cm, fuera de la horquilla."""
    return caja(40.0, 20.0, 40.0, (-20.0, 45.0, 105.0))


def bandeja_electronica() -> cq.Workplane:
    """Placa de montaje con hueco para la torreta y envolventes de componentes."""
    z = _z_techo_superior()
    e = 3.0
    placa = caja(P.BANDEJA.largo, P.BANDEJA.ancho, e, (P.BANDEJA.x, P.BANDEJA.y, z + e / 2.0))
    placa = placa.cut(
        cilindro_z(P.BRAZO.torre_radio + 5.0, e * 2.0, (0.0, 0.0, z + e / 2.0))
    )
    # Cuatro agujeros de montaje.
    for x in (-P.BANDEJA.largo / 2.0 + 8.0, P.BANDEJA.largo / 2.0 - 8.0):
        for y in (-P.BANDEJA.ancho / 2.0 + 8.0, P.BANDEJA.ancho / 2.0 - 8.0):
            placa = placa.cut(
                cilindro_z(P.BANDEJA.diametro_standoff / 2.0, e * 2.0, (x, y, z + e / 2.0))
            )
    for componente in P.COMPONENTES:
        caja_componente = caja(
            componente.largo,
            componente.ancho,
            componente.alto,
            (
                componente.x,
                componente.y,
                z + e + componente.alto / 2.0,
            ),
        )
        placa = placa.union(caja_componente)
    return placa


def bandeja_placa() -> cq.Workplane:
    """Solo la placa de la bandeja, sin las envolventes de componentes.

    :func:`bandeja_electronica` une las envolventes de la electrónica para
    estudiar colisiones; esas cajas no forman parte de la pieza. Esta variante
    devuelve únicamente la placa con el hueco de la torreta y los cuatro
    agujeros de montaje, apta para corte en trupan o impresión.
    """
    z = _z_techo_superior()
    e = P.CHASIS.espesor_placa
    placa = caja(
        P.BANDEJA.largo,
        P.BANDEJA.ancho,
        e,
        (P.BANDEJA.x, P.BANDEJA.y, z + e / 2.0),
    )
    placa = placa.cut(
        cilindro_z(P.BRAZO.torre_radio + 5.0, e * 2.0, (0.0, 0.0, z + e / 2.0))
    )
    for x in (-P.BANDEJA.largo / 2.0 + 8.0, P.BANDEJA.largo / 2.0 - 8.0):
        for y in (-P.BANDEJA.ancho / 2.0 + 8.0, P.BANDEJA.ancho / 2.0 - 8.0):
            placa = placa.cut(
                cilindro_z(
                    P.BANDEJA.diametro_standoff / 2.0,
                    e * 2.0,
                    (x, y, z + e / 2.0),
                )
            )
    return placa


def bateria_y_protoboard() -> cq.Workplane:
    """Envolventes interiores de batería y protoboard de 830 puntos."""
    z = _z_base_superior()
    protoboard = caja(165.0, 55.0, 10.0, (0.0, 0.0, z + 5.0))
    bateria = caja(70.0, 36.0, 20.0, (-70.0, 0.0, z + 10.0 + 10.0))
    return protoboard.union(bateria)


# ---------------------------------------------------------------------------
# Ensamblaje
# ---------------------------------------------------------------------------


def construir_chasis(modo: str = "carton") -> cq.Assembly:
    """Ensamblaje completo del chasis en el modo de fabricación indicado."""
    if modo not in MODOS:
        raise ValueError(f"Modo de fabricación desconocido: {modo}")
    ensamblaje = cq.Assembly(name=f"chasis_{modo}")
    ensamblaje.add(placa_base(modo), name="placa_base", color=cq.Color(0.72, 0.55, 0.36))
    ensamblaje.add(placa_superior(modo), name="placa_superior", color=cq.Color(0.72, 0.55, 0.36))
    for signo, sufijo in ((1.0, "izquierda"), (-1.0, "derecha")):
        ensamblaje.add(
            pared_lateral(signo, modo),
            name=f"pared_lateral_{sufijo}",
            color=cq.Color(0.68, 0.52, 0.34),
        )
        ensamblaje.add(
            pared_frontal(signo, modo),
            name=f"pared_{'delantera' if signo > 0 else 'trasera'}",
            color=cq.Color(0.68, 0.52, 0.34),
        )
        ensamblaje.add(
            motor(signo),
            name=f"motor_{sufijo}",
            color=cq.Color(0.25, 0.25, 0.28),
        )
        ensamblaje.add(
            soporte_motor(signo),
            name=f"soporte_motor_{sufijo}",
            color=cq.Color(0.2, 0.55, 0.75),
        )
        ensamblaje.add(
            rueda(signo),
            name=f"rueda_{sufijo}",
            color=cq.Color(0.15, 0.15, 0.15),
        )
    ensamblaje.add(rueda_loca(), name="rueda_loca", color=cq.Color(0.2, 0.2, 0.2))
    ensamblaje.add(torre_hombro(), name="torre_hombro", color=cq.Color(0.2, 0.55, 0.75))
    ensamblaje.add(yugo_hombro(), name="yugo_hombro", color=cq.Color(0.2, 0.55, 0.75))
    ensamblaje.add(servo_hombro(), name="servo_hombro", color=cq.Color(0.15, 0.35, 0.65))
    ensamblaje.add(bandeja_electronica(), name="bandeja_electronica", color=cq.Color(0.2, 0.6, 0.4))
    ensamblaje.add(bateria_y_protoboard(), name="bateria_protoboard", color=cq.Color(0.35, 0.35, 0.4))
    return ensamblaje


def forma_chasis(modo: str = "carton") -> cq.Compound:
    """Sólido compuesto del chasis para validación de colisiones."""
    partes: list[cq.Workplane] = [
        placa_base(modo),
        placa_superior(modo),
        rueda_loca(),
        torre_hombro(),
        yugo_hombro(),
        servo_hombro(),
        bandeja_electronica(),
        bateria_y_protoboard(),
    ]
    for signo in (1.0, -1.0):
        partes.extend(
            (
                pared_lateral(signo, modo),
                pared_frontal(signo, modo),
                motor(signo),
                soporte_motor(signo),
                rueda(signo),
            )
        )
    return compuesto(partes)


if __name__ == "__main__":
    for modo in MODOS:
        ensamblaje = construir_chasis(modo)
        bb = ensamblaje.toCompound().BoundingBox()
        print(f"Chasis '{modo}':")
        print(f"  Envolvente ... {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
        print(f"  Placas ....... {P.CHASIS.largo:.0f} x {P.CHASIS.ancho:.0f} x {P.CHASIS.espesor_placa:.0f} mm")
        print(f"  Vía ruedas ... {P.CHASIS.via_ruedas:.0f} mm")
        print(f"  Hombro ....... {P.BRAZO.altura_eje_hombro:.0f} mm")
