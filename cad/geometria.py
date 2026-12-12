# -*- coding: utf-8 -*-
"""Utilidades geométricas compartidas por los módulos CAD.

Todas las funciones trabajan en milímetros y con el sistema de coordenadas
del proyecto:

* ``+X``: adelante (hacia el arco).
* ``+Y``: izquierda.
* ``+Z``: arriba, con ``Z = 0`` en el suelo.
"""

from __future__ import annotations

from collections.abc import Iterable

import cadquery as cq


def caja(
    largo: float,
    ancho: float,
    alto: float,
    centro: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> cq.Workplane:
    """Caja centrada en ``centro`` con dimensiones X, Y y Z."""
    return cq.Workplane("XY").box(largo, ancho, alto).translate(centro)


def cilindro_x(
    radio: float,
    largo: float,
    centro: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> cq.Workplane:
    """Cilindro con eje paralelo a X, centrado en ``centro``."""
    return (
        cq.Workplane("YZ")
        .circle(radio)
        .extrude(largo / 2.0, both=True)
        .translate(centro)
    )


def cilindro_y(
    radio: float,
    largo: float,
    centro: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> cq.Workplane:
    """Cilindro con eje paralelo a Y, centrado en ``centro``."""
    return (
        cq.Workplane("XZ")
        .circle(radio)
        .extrude(largo / 2.0, both=True)
        .translate(centro)
    )


def cilindro_z(
    radio: float,
    alto: float,
    centro: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> cq.Workplane:
    """Cilindro con eje paralelo a Z, centrado en ``centro``."""
    return (
        cq.Workplane("XY")
        .circle(radio)
        .extrude(alto / 2.0, both=True)
        .translate(centro)
    )


def forma(elemento: cq.Workplane | cq.Shape | cq.Compound) -> cq.Shape:
    """Extrae la forma de un ``Workplane``, ``Shape`` o ``Compound``."""
    if isinstance(elemento, cq.Workplane):
        return elemento.val()
    return elemento


def compuesto(partes: Iterable[cq.Workplane | cq.Shape | cq.Compound]) -> cq.Compound:
    """Une varias formas en un compuesto para validación y medición."""
    return cq.Compound.makeCompound([forma(p) for p in partes])


def caja_envolvente(
    elemento: cq.Workplane | cq.Shape | cq.Compound,
) -> tuple[float, float, float, float, float, float]:
    """Devuelve ``(xmin, xmax, ymin, ymax, zmin, zmax)``."""
    bb = forma(elemento).BoundingBox()
    return (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)


def dimensiones(elemento: cq.Workplane | cq.Shape | cq.Compound) -> tuple[float, float, float]:
    """Dimensiones del *bounding box* alineado con los ejes."""
    x0, x1, y0, y1, z0, z1 = caja_envolvente(elemento)
    return (x1 - x0, y1 - y0, z1 - z0)


def cajas_se_solapan(
    a: cq.Workplane | cq.Shape | cq.Compound,
    b: cq.Workplane | cq.Shape | cq.Compound,
    margen: float = 0.0,
) -> bool:
    """Comprobación rápida de solape de *bounding boxes*."""
    ax0, ax1, ay0, ay1, az0, az1 = caja_envolvente(a)
    bx0, bx1, by0, by1, bz0, bz1 = caja_envolvente(b)
    return (
        ax0 - margen <= bx1
        and bx0 - margen <= ax1
        and ay0 - margen <= by1
        and by0 - margen <= ay1
        and az0 - margen <= bz1
        and bz0 - margen <= az1
    )


def colision(
    a: cq.Workplane | cq.Shape | cq.Compound,
    b: cq.Workplane | cq.Shape | cq.Compound,
    margen: float = 0.0,
) -> tuple[bool, float]:
    """Devuelve ``(hay_colision, volumen_intersecado)``.

    Primero descarta por *bounding box*; solo entonces ejecuta la intersección
    booleana de OpenCascade. Si la intersección falla se informa el solape de
    cajas como medida conservadora.
    """
    if not cajas_se_solapan(a, b, margen):
        return False, 0.0
    try:
        interseccion = forma(a).intersect(forma(b))
        volumen = float(interseccion.Volume())
    except Exception:  # pragma: no cover - depende de OpenCascade
        return True, 0.0
    return volumen > 1e-6, volumen


def rotar_y_inclinar(
    elemento: cq.Workplane | cq.Shape | cq.Compound,
    angulo_plano: float,
    giro_torreta: float,
    origen: tuple[float, float, float],
) -> cq.Shape:
    """Orienta un sólido construido sobre +X dentro del plano del brazo.

    ``angulo_plano`` es el ángulo desde +X hacia +Z. ``giro_torreta`` gira el
    plano alrededor de Z. El resultado se traslada a ``origen``.
    """
    sh = forma(elemento)
    sh = sh.rotate((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), -angulo_plano)
    sh = sh.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), giro_torreta)
    return sh.translate(origen)
