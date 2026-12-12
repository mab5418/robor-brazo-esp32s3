# -*- coding: utf-8 -*-
"""Pórtico de ensayo con los dos huecos del arco.

La placa se coloca en el plano YZ. Su cara delantera está en ``X = 0`` y el
pórtico se extiende hacia ``-X`` (detrás de la placa), de modo que el robot
pueda aproximarse desde ``-X`` y meter la pelota por el hueco.

Todas las cotas provienen de :mod:`cad.params`. Este módulo no forma parte del
robot: es el útil de validación de alcance, despeje y colisiones.
"""

from __future__ import annotations

import cadquery as cq

try:  # Ejecución como paquete: ``python -m cad.arco``
    from . import params as P
    from .geometria import caja, cilindro_x, compuesto
except ImportError:  # Ejecución directa: ``python cad/arco.py``
    import params as P
    from geometria import caja, cilindro_x, compuesto

NOMBRES_HUECOS = ("INFERIOR", "SUPERIOR")


def placa(espesor: float | None = None) -> cq.Workplane:
    """Placa vertical con los huecos de Ø100 y Ø70."""
    e = P.ARCO.espesor_placa if espesor is None else espesor
    z_centro = (P.ARCO.borde_inferior_placa + P.ARCO.borde_superior_placa) / 2.0
    solido = caja(e, P.ARCO.ancho_placa, P.ARCO.alto_placa, (0.0, 0.0, z_centro))
    for nombre in NOMBRES_HUECOS:
        taladro = cilindro_x(
            P.ARCO.radio_hueco(nombre),
            2.0 * e,
            (0.0, 0.0, P.ARCO.z_hueco(nombre)),
        )
        solido = solido.cut(taladro)
    return solido


def poste(y: float) -> cq.Workplane:
    """Poste lateral que soporta la placa."""
    e = P.ARCO.espesor_placa
    prof = P.ARCO.profundidad_poste
    x_centro = -(e + prof / 2.0)
    z_centro = P.ARCO.borde_superior_placa / 2.0
    return caja(
        prof,
        P.ARCO.ancho_poste,
        P.ARCO.borde_superior_placa,
        (x_centro, y, z_centro),
    )


def pata(y_poste: float, signo: float) -> cq.Workplane:
    """Pata en L que se abre hacia fuera y hacia atrás, fuera del pasillo."""
    e = P.ARCO.espesor_placa
    prof = P.ARCO.profundidad_poste
    borde_exterior = y_poste + signo * P.ARCO.ancho_poste / 2.0
    y_centro = borde_exterior + signo * P.ARCO.ancho_pata / 2.0
    z_centro = P.ARCO.altura_pata / 2.0
    x_posterior = -e - prof - P.ARCO.largo_pata / 2.0

    lateral = caja(
        prof,
        P.ARCO.ancho_pata,
        P.ARCO.altura_pata,
        (-e - prof / 2.0, y_centro, z_centro),
    )
    trasera = caja(
        P.ARCO.largo_pata,
        P.ARCO.ancho_pata,
        P.ARCO.altura_pata,
        (x_posterior, y_centro, z_centro),
    )
    return lateral.union(trasera)


def construir_arco() -> cq.Assembly:
    """Ensamblaje del pórtico con nombres de pieza para el informe."""
    ensamblaje = cq.Assembly(name="arco")
    ensamblaje.add(placa(), name="placa", color=cq.Color(0.78, 0.62, 0.42))
    for signo, sufijo in ((1.0, "izquierda"), (-1.0, "derecha")):
        y = signo * P.ARCO.y_postes
        ensamblaje.add(poste(y), name=f"poste_{sufijo}", color=cq.Color(0.55, 0.4, 0.25))
        ensamblaje.add(
            pata(y, signo),
            name=f"pata_{sufijo}",
            color=cq.Color(0.55, 0.4, 0.25),
        )
    return ensamblaje


def forma_arco() -> cq.Compound:
    """Sólido compuesto del pórtico para comprobaciones de colisión."""
    partes: list[cq.Workplane] = [placa()]
    for signo in (1.0, -1.0):
        y = signo * P.ARCO.y_postes
        partes.extend((poste(y), pata(y, signo)))
    return compuesto(partes)


def punto_hueco(nombre: str) -> tuple[float, float, float]:
    """Centro del hueco en coordenadas locales del arco."""
    return (0.0, 0.0, P.ARCO.z_hueco(nombre))


def despeje_pinza(nombre: str = "SUPERIOR") -> float:
    """Holgura radial entre la pinza y el borde del hueco."""
    return P.ARCO.radio_hueco(nombre) - P.PINZA.radio_exterior_liberacion


if __name__ == "__main__":
    ensamblaje = construir_arco()
    bb = ensamblaje.toCompound().BoundingBox()
    print("Arco de ensayo")
    print(f"  Placa ................ {P.ARCO.ancho_placa:.0f} x {P.ARCO.alto_placa:.0f} x {P.ARCO.espesor_placa:.0f} mm")
    print(f"  Hueco inferior ....... Ø{P.ARCO.hueco_inferior_diametro:.0f} a {P.ARCO.altura_centro_inferior:.0f} mm")
    print(f"  Hueco superior ....... Ø{P.ARCO.hueco_superior_diametro:.0f} a {P.ARCO.altura_centro_superior:.0f} mm")
    print(f"  Separación de bordes . {P.ARCO.separacion_bordes_huecos:.1f} mm")
    print(f"  Envolvente ........... {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
    print(f"  Despeje pinza Ø70 .... {despeje_pinza():.1f} mm")
