# -*- coding: utf-8 -*-
"""Pinza de dos mordazas para la pelota de Ø57 mm.

La pinza se modela en coordenadas locales:

* origen en la muñeca;
* ``+X`` es el eje de la herramienta, hacia el centro de la pelota;
* las mordazas se abren según ``Y`` y tienen espesor según ``Z``.

Las mordazas son un anillo de radio interior 30 mm y exterior 32,5 mm, con una
abertura frontal. Así la pelota entra por delante y queda retenida por los
flancos, mientras el conjunto pasa por el hueco de Ø70 mm con 2,5 mm de holgura
radial.
"""

from __future__ import annotations

import cadquery as cq

try:
    from . import params as P
    from .geometria import caja, cilindro_z, compuesto
except ImportError:
    import params as P
    from geometria import caja, cilindro_z, compuesto


def mordazas(apertura: float | None = None) -> cq.Workplane:
    """Anillo ranurado que abraza la pelota."""
    apertura = P.PINZA.apertura_agarre if apertura is None else apertura
    x_pelota = P.BRAZO.distancia_muneca_centro_pelota
    alto = P.PINZA.altura_mordaza
    anillo = cilindro_z(
        P.PINZA.radio_exterior_liberacion,
        alto,
        (x_pelota, 0.0, 0.0),
    )
    anillo = anillo.cut(
        cilindro_z(
            P.PINZA.radio_concavo,
            alto * 1.2,
            (x_pelota, 0.0, 0.0),
        )
    )
    # Abertura frontal: deja entrar la pelota desde +X.
    ranura = caja(
        P.PINZA.radio_exterior_liberacion + 2.0,
        apertura,
        alto * 1.4,
        (
            x_pelota + P.PINZA.radio_exterior_liberacion / 2.0 + 1.0,
            0.0,
            0.0,
        ),
    )
    return anillo.cut(ranura)


def palma() -> cq.Workplane:
    """Cuerpo que une la muñeca con las mordazas."""
    return caja(
        P.PINZA.largo_palma,
        P.PINZA.ancho_palma,
        P.PINZA.alto_palma,
        (P.PINZA.largo_palma / 2.0, 0.0, 0.0),
    )


def servo() -> cq.Workplane:
    """Envolvente del MG90S, montado sobre la palma."""
    return caja(
        P.PINZA.servo_largo,
        P.PINZA.servo_ancho,
        P.PINZA.servo_alto,
        (10.0, 0.0, P.PINZA.alto_palma / 2.0 + P.PINZA.servo_alto / 2.0 - 4.0),
    )


def construir_pinza(apertura: float | None = None) -> cq.Assembly:
    """Ensamblaje de la pinza con nombres de pieza."""
    ensamblaje = cq.Assembly(name="pinza")
    ensamblaje.add(palma(), name="palma", color=cq.Color(0.2, 0.55, 0.75))
    ensamblaje.add(
        mordazas(apertura),
        name="mordazas",
        color=cq.Color(0.15, 0.35, 0.65),
    )
    ensamblaje.add(servo(), name="servo_mg90s", color=cq.Color(0.6, 0.15, 0.15))
    return ensamblaje


def forma_pinza(apertura: float | None = None) -> cq.Compound:
    """Sólido compuesto de la pinza para validación."""
    return compuesto([palma(), mordazas(apertura), servo()])


def apertura_para(nombre: str) -> float:
    """Apertura nominal: ``agarre``, ``liberacion`` o ``completa``."""
    clave = nombre.lower()
    if clave == "agarre":
        return P.PINZA.apertura_agarre
    if clave == "liberacion":
        return P.PINZA.apertura_liberacion
    if clave == "completa":
        return P.PINZA.apertura_completa
    raise ValueError(f"Apertura desconocida: {nombre}")


def verificar_pinza() -> list[tuple[bool, str, str]]:
    """Comprueba apertura, despeje radial y agarre estático."""
    resultados: list[tuple[bool, str, str]] = []

    resultados.append(
        (
            P.PINZA.apertura_agarre >= P.PELOTA.diametro + 2.0 * P.PINZA.almohadilla,
            "Apertura de agarre",
            f"{P.PINZA.apertura_agarre:.1f} mm para Ø{P.PELOTA.diametro:.1f} mm "
            f"con almohadillas de {P.PINZA.almohadilla:.1f} mm",
        )
    )
    resultados.append(
        (
            P.PINZA.apertura_completa > P.PINZA.apertura_agarre,
            "Recorrido de apertura",
            f"de {P.PINZA.apertura_agarre:.1f} a {P.PINZA.apertura_completa:.1f} mm",
        )
    )
    resultados.append(
        (
            P.PINZA.apertura_liberacion > P.PELOTA.diametro,
            "Apertura de liberación",
            f"{P.PINZA.apertura_liberacion:.1f} mm frente a Ø{P.PELOTA.diametro:.1f} mm",
        )
    )
    holgura = P.ARCO.radio_hueco_superior - P.PINZA.radio_exterior_liberacion
    resultados.append(
        (
            holgura >= P.HOLGURA_MINIMA_PINZA,
            "Despeje radial en el hueco Ø70",
            f"{holgura:.1f} mm con radio exterior "
            f"{P.PINZA.radio_exterior_liberacion:.1f} mm; mínimo "
            f"{P.HOLGURA_MINIMA_PINZA:.1f} mm",
        )
    )
    contacto = P.PINZA.radio_concavo - P.PELOTA.radio
    resultados.append(
        (
            contacto >= 0.0,
            "Radio cóncavo de la mordaza",
            f"{contacto:.1f} mm de holgura entre radio cóncavo "
            f"{P.PINZA.radio_concavo:.1f} mm y pelota Ø{P.PELOTA.diametro:.1f} mm",
        )
    )

    # Estimación estática: par del servo / brazo de palanca = fuerza normal;
    # la fricción debe superar varias veces el peso de la pelota.
    fuerza_kg = P.SERVOS["pinza"].par_kgcm / (P.PINZA.brazo_servo / 10.0)
    rozamiento_kg = fuerza_kg * P.PINZA.coef_friccion
    peso_kg = P.PELOTA.masa_g / 1000.0
    relacion = rozamiento_kg / peso_kg if peso_kg else 0.0
    resultados.append(
        (
            relacion >= 2.0,
            "Agarre estático (estimación)",
            f"rozamiento {rozamiento_kg:.2f} kg frente a peso {peso_kg:.2f} kg "
            f"(relación {relacion:.1f}; mínimo 2.0). Estimación, no medición",
        )
    )
    return resultados


if __name__ == "__main__":
    for apertura in ("agarre", "liberacion", "completa"):
        bb = forma_pinza(apertura_para(apertura)).BoundingBox()
        print(
            f"Pinza '{apertura}': {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm"
        )
    print()
    for correcto, criterio, detalle in verificar_pinza():
        print(f"{'[ OK ]' if correcto else '[FALLA]'} {criterio}: {detalle}")
