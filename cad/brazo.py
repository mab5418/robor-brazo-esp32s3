# -*- coding: utf-8 -*-
"""Brazo planar de dos eslabones con muñeca independiente.

Cinemática directa e inversa, geometría de los eslabones y colocación de la
pinza. El brazo se construye sobre ``+X`` y se orienta con
:func:`cad.geometria.rotar_y_inclinar`.

Convención de ángulos (grados):

* ``q1``: hombro, de +X hacia +Z.
* ``q2``: codo, negativo cuando el antebrazo baja; ``-145 <= q2 <= 0``.
* ``q3``: muñeca, relativa al antebrazo.
* ``phi``: giro de la torreta alrededor de Z.
"""

from __future__ import annotations

from math import acos, atan2, cos, degrees, hypot, radians, sin

import cadquery as cq

try:
    from . import params as P
    from . import pinza as PINZA_MOD
    from .geometria import caja, cilindro_y, compuesto, rotar_y_inclinar
except ImportError:
    import params as P
    import pinza as PINZA_MOD
    from geometria import caja, cilindro_y, compuesto, rotar_y_inclinar


# ---------------------------------------------------------------------------
# Cinemática
# ---------------------------------------------------------------------------


def _normaliza(angulo: float) -> float:
    """Lleva un ángulo a ``(-180, 180]``."""
    valor = (angulo + 180.0) % 360.0 - 180.0
    return 180.0 if valor == -180.0 else valor


def _dentro(valor: float, limites: tuple[float, float], eps: float = 1e-9) -> bool:
    return limites[0] - eps <= valor <= limites[1] + eps


def ik(pose: P.Pose) -> list[dict]:
    """Cinemática inversa analítica de dos eslabones.

    Devuelve las dos ramas (codo arriba y codo abajo) con ``q1``, ``q2`` y
    ``q3`` en grados. No filtra por límites; eso lo hace
    :func:`seleccionar_pose`.
    """
    l1 = P.BRAZO.eslabon_hombro_codo
    l2 = P.BRAZO.eslabon_codo_muneca
    dx = pose.x_hombro
    dz = pose.altura_muneca - P.BRAZO.altura_eje_hombro
    distancia = hypot(dx, dz)

    if distancia > l1 + l2 + 1e-7 or distancia < abs(l1 - l2) - 1e-7:
        return []

    coseno = (distancia * distancia - l1 * l1 - l2 * l2) / (2.0 * l1 * l2)
    coseno = max(-1.0, min(1.0, coseno))
    q2_abs = degrees(acos(coseno))

    ramas = []
    for q2 in (-q2_abs, q2_abs):
        q1 = degrees(
            atan2(dz, dx)
            - atan2(
                l2 * sin(radians(q2)),
                l1 + l2 * cos(radians(q2)),
            )
        )
        q3 = pose.angulo_pinza - (q1 + q2)
        ramas.append(
            {
                "q1": _normaliza(q1),
                "q2": _normaliza(q2),
                "q3": _normaliza(q3),
                "distancia": distancia,
            }
        )
    return ramas


def seleccionar_pose(pose: P.Pose) -> dict | None:
    """Elige la rama que respeta los límites articulares.

    Se prefiere el codo hacia abajo (``q2 <= 0``) y, si hay empate, la muñeca
    con menor giro.
    """
    candidatas = []
    for rama in ik(pose):
        if (
            _dentro(rama["q1"], P.BRAZO.limite_hombro)
            and _dentro(rama["q2"], P.BRAZO.limite_codo)
            and _dentro(rama["q3"], P.BRAZO.limite_muneca)
        ):
            candidatas.append(rama)
    if not candidatas:
        return None
    candidatas.sort(key=lambda r: (abs(r["q3"]), r["q2"]))
    seleccion = dict(candidatas[0])
    seleccion["pose"] = pose.nombre
    return seleccion


# ---------------------------------------------------------------------------
# Puntos notables
# ---------------------------------------------------------------------------


def punto_codo(q1: float, phi: float = 0.0) -> tuple[float, float, float]:
    """Coordenadas globales del codo."""
    l1 = P.BRAZO.eslabon_hombro_codo
    x = l1 * cos(radians(q1))
    z = P.BRAZO.altura_eje_hombro + l1 * sin(radians(q1))
    return (x * cos(radians(phi)), x * sin(radians(phi)), z)


def punto_muneca(q1: float, q2: float, phi: float = 0.0) -> tuple[float, float, float]:
    """Coordenadas globales de la muñeca."""
    l1 = P.BRAZO.eslabon_hombro_codo
    l2 = P.BRAZO.eslabon_codo_muneca
    r = l1 * cos(radians(q1)) + l2 * cos(radians(q1 + q2))
    z = (
        P.BRAZO.altura_eje_hombro
        + l1 * sin(radians(q1))
        + l2 * sin(radians(q1 + q2))
    )
    return (r * cos(radians(phi)), r * sin(radians(phi)), z)


def punto_pelota(
    q1: float,
    q2: float,
    q3: float,
    phi: float = 0.0,
) -> tuple[float, float, float]:
    """Centro de la pelota sujetada por la pinza."""
    x, y, z = punto_muneca(q1, q2, phi)
    tool = q1 + q2 + q3
    d = P.BRAZO.distancia_muneca_centro_pelota
    return (
        x + d * cos(radians(tool)) * cos(radians(phi)),
        y + d * cos(radians(tool)) * sin(radians(phi)),
        z + d * sin(radians(tool)),
    )


# ---------------------------------------------------------------------------
# Geometría
# ---------------------------------------------------------------------------


def acople_hombro() -> cq.Workplane:
    """Brida y eje desmontables del brazo en el hombro.

    La brida entra en el collar del chasis con ``ACOPLE.juego`` de holgura.
    El eje pasa por el alojamiento del yugo con el mismo juego radial.
    """
    y = P.ACOPLE.y_acople
    z = P.BRAZO.altura_eje_hombro
    brida = cilindro_y(
        P.ACOPLE.brida_radio,
        P.ACOPLE.brida_espesor,
        (0.0, y, z),
    )
    eje = cilindro_y(
        P.ACOPLE.eje_diametro / 2.0,
        P.ACOPLE.longitud_eje,
        (0.0, P.ACOPLE.y_centro_eje, z),
    )
    return brida.union(eje)


def eslabon(
    longitud: float,
    radio: float,
    espesor: float,
    aligeramientos: bool = True,
) -> cq.Workplane:
    """Barra tipo cápsula con articulaciones en ``x = 0`` y ``x = longitud``."""
    barra = caja(longitud, espesor, 2.0 * radio, (longitud / 2.0, 0.0, 0.0))
    extremo_a = cilindro_y(radio, espesor, (0.0, 0.0, 0.0))
    extremo_b = cilindro_y(radio, espesor, (longitud, 0.0, 0.0))
    solido = barra.union(extremo_a).union(extremo_b)
    if aligeramientos and longitud > 3.0 * radio:
        for fraccion in (0.3, 0.5, 0.7):
            agujero = cilindro_y(
                radio * 0.28,
                espesor * 1.5,
                (longitud * fraccion, 0.0, 0.0),
            )
            solido = solido.cut(agujero)
    return solido


def _disco(radio: float, espesor: float, punto: tuple[float, float, float], phi: float) -> cq.Shape:
    disco = cilindro_y(radio, espesor, (0.0, 0.0, 0.0))
    disco = disco.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), phi)
    return disco.val().translate(punto)


def forma_brazo(
    q1: float,
    q2: float,
    q3: float,
    phi: float = 0.0,
    incluir_servos: bool = True,
    incluir_pinza: bool = False,
    incluir_acople: bool = True,
    apertura: float | None = None,
) -> cq.Compound:
    """Sólido del brazo en una configuración articular.

    Si ``incluir_pinza`` es ``True``, la pinza se añade al mismo compuesto.
    Para estudiar colisiones por separado conviene dejarla fuera y usar
    :func:`forma_pinza_pose`. ``incluir_acople`` añade la brida y el eje del
    acople rápido; en el guardado el brazo se separa y no se incluye.
    """
    l1 = P.BRAZO.eslabon_hombro_codo
    l2 = P.BRAZO.eslabon_codo_muneca
    hombro = (0.0, 0.0, P.BRAZO.altura_eje_hombro)
    codo = punto_codo(q1, phi)
    muneca = punto_muneca(q1, q2, phi)

    brazo_local = eslabon(
        l1,
        P.BRAZO.radio_eslabon,
        P.BRAZO.espesor_eslabon,
    )
    antebrazo_local = eslabon(
        l2,
        P.BRAZO.radio_antebrazo,
        P.BRAZO.espesor_antebrazo,
    )
    brazo = rotar_y_inclinar(brazo_local, q1, phi, hombro)
    antebrazo = rotar_y_inclinar(antebrazo_local, q1 + q2, phi, codo)

    piezas: list[cq.Shape | cq.Workplane] = [
        brazo,
        antebrazo,
        _disco(P.BRAZO.radio_hombro, P.BRAZO.espesor_disco_hombro, hombro, phi),
        _disco(P.BRAZO.radio_codo, 16.0, codo, phi),
        _disco(P.BRAZO.radio_muneca, 14.0, muneca, phi),
    ]
    if incluir_acople and P.ACOPLE.activo:
        piezas.append(acople_hombro())

    if incluir_servos:
        # DS3225 montado en línea con el antebrazo (horquilla a ambos lados).
        servo_codo = caja(40.0, 20.0, 38.5, (22.0, 0.0, 0.0))
        piezas.append(rotar_y_inclinar(servo_codo, q1 + q2, phi, codo))
        # MG996R en la muñeca, orientado con la herramienta.
        servo_muneca = caja(40.0, 20.0, 40.0, (20.0, 0.0, 0.0))
        piezas.append(
            rotar_y_inclinar(servo_muneca, q1 + q2 + q3, phi, muneca)
        )

    if incluir_pinza:
        piezas.append(forma_pinza_pose(q1, q2, q3, phi, apertura))

    return compuesto(piezas)


def forma_pinza_pose(
    q1: float,
    q2: float,
    q3: float,
    phi: float = 0.0,
    apertura: float | None = None,
) -> cq.Shape:
    """Pinza colocada en la muñeca, con el eje de herramienta correcto."""
    muneca = punto_muneca(q1, q2, phi)
    tool = q1 + q2 + q3
    return rotar_y_inclinar(
        PINZA_MOD.forma_pinza(apertura),
        tool,
        phi,
        muneca,
    )


def construir_brazo(
    q1: float,
    q2: float,
    q3: float,
    phi: float = 0.0,
    incluir_pinza: bool = True,
    incluir_acople: bool = True,
) -> cq.Assembly:
    """Ensamblaje del brazo con nombres de pieza."""
    ensamblaje = cq.Assembly(name="brazo")
    hombro = (0.0, 0.0, P.BRAZO.altura_eje_hombro)
    codo = punto_codo(q1, phi)
    muneca = punto_muneca(q1, q2, phi)

    brazo_local = eslabon(
        P.BRAZO.eslabon_hombro_codo,
        P.BRAZO.radio_eslabon,
        P.BRAZO.espesor_eslabon,
    )
    antebrazo_local = eslabon(
        P.BRAZO.eslabon_codo_muneca,
        P.BRAZO.radio_antebrazo,
        P.BRAZO.espesor_antebrazo,
    )
    ensamblaje.add(
        rotar_y_inclinar(brazo_local, q1, phi, hombro),
        name="eslabon_hombro_codo",
        color=cq.Color(0.85, 0.55, 0.15),
    )
    ensamblaje.add(
        rotar_y_inclinar(antebrazo_local, q1 + q2, phi, codo),
        name="eslabon_codo_muneca",
        color=cq.Color(0.9, 0.65, 0.2),
    )
    ensamblaje.add(
        _disco(
            P.BRAZO.radio_hombro,
            P.BRAZO.espesor_disco_hombro,
            hombro,
            phi,
        ),
        name="disco_hombro",
        color=cq.Color(0.3, 0.3, 0.3),
    )
    ensamblaje.add(_disco(P.BRAZO.radio_codo, 16.0, codo, phi), name="disco_codo", color=cq.Color(0.3, 0.3, 0.3))
    ensamblaje.add(_disco(P.BRAZO.radio_muneca, 14.0, muneca, phi), name="disco_muneca", color=cq.Color(0.3, 0.3, 0.3))
    if incluir_acople and P.ACOPLE.activo:
        ensamblaje.add(
            acople_hombro(),
            name="acople_rapido",
            color=cq.Color(0.55, 0.55, 0.6),
        )
    if incluir_pinza:
        ensamblaje.add(
            forma_pinza_pose(q1, q2, q3, phi),
            name="pinza",
            color=cq.Color(0.15, 0.35, 0.65),
        )
    return ensamblaje


def construir_brazo_pose(pose: P.Pose, incluir_pinza: bool = True) -> cq.Assembly | None:
    """Ensamblaje del brazo en una pose nombrada."""
    seleccion = seleccionar_pose(pose)
    if seleccion is None:
        return None
    return construir_brazo(
        seleccion["q1"],
        seleccion["q2"],
        seleccion["q3"],
        incluir_pinza=incluir_pinza,
    )


def forma_brazo_pose(pose: P.Pose, incluir_pinza: bool = False) -> cq.Compound | None:
    """Sólido del brazo en una pose nombrada."""
    seleccion = seleccionar_pose(pose)
    if seleccion is None:
        return None
    return forma_brazo(
        seleccion["q1"],
        seleccion["q2"],
        seleccion["q3"],
        incluir_pinza=incluir_pinza,
    )


def brazo_plegado(
    incluir_pinza: bool = False,
    incluir_acople: bool = False,
) -> cq.Assembly:
    """Brazo en la configuración de mínimo volumen medida.

    Por defecto no incluye el acople: en el guardado el brazo se separa del
    chasis y la brida queda como parte del módulo del brazo.
    """
    phi, q1, q2, q3 = P.BRAZO.angulos_plegado
    return construir_brazo(
        q1,
        q2,
        q3,
        phi,
        incluir_pinza=incluir_pinza,
        incluir_acople=incluir_acople,
    )


def forma_brazo_plegado(
    incluir_pinza: bool = False,
    incluir_acople: bool = False,
) -> cq.Compound:
    """Sólido del brazo plegado para medir el *bounding box*."""
    phi, q1, q2, q3 = P.BRAZO.angulos_plegado
    return forma_brazo(
        q1,
        q2,
        q3,
        phi,
        incluir_pinza=incluir_pinza,
        incluir_acople=incluir_acople,
    )


def resumen_pose(pose: P.Pose) -> dict:
    """Datos de cinemática de una pose, listos para el informe."""
    seleccion = seleccionar_pose(pose)
    if seleccion is None:
        return {
            "pose": pose.nombre,
            "valida": False,
            "distancia": round(
                hypot(
                    pose.x_hombro,
                    pose.altura_muneca - P.BRAZO.altura_eje_hombro,
                ),
                2,
            ),
            "ramas": ik(pose),
        }
    q1, q2, q3 = seleccion["q1"], seleccion["q2"], seleccion["q3"]
    codo = punto_codo(q1)
    muneca = punto_muneca(q1, q2)
    pelota = punto_pelota(q1, q2, q3)
    return {
        "pose": pose.nombre,
        "valida": True,
        "q1": round(q1, 2),
        "q2": round(q2, 2),
        "q3": round(q3, 2),
        "tool_exacto": q1 + q2 + q3,
        "distancia": round(seleccion["distancia"], 2),
        "codo": tuple(round(v, 2) for v in codo),
        "muneca": tuple(round(v, 2) for v in muneca),
        "pelota": tuple(round(v, 2) for v in pelota),
    }


if __name__ == "__main__":
    print("Poses del brazo")
    for nombre, pose in P.POSES.items():
        datos = resumen_pose(pose)
        if datos["valida"]:
            print(
                f"  {nombre:14s} q1={datos['q1']:7.2f} q2={datos['q2']:7.2f} "
                f"q3={datos['q3']:7.2f} d={datos['distancia']:.1f} mm"
            )
        else:
            print(f"  {nombre:14s} NO ALCANZABLE (d={datos['distancia']:.1f} mm)")
    bb = forma_brazo_plegado().BoundingBox()
    print(f"\nBrazo plegado: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm")
