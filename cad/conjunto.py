# -*- coding: utf-8 -*-
"""Ensamblaje completo del robot recogepelotas.

Reúne los módulos de ``cad/`` en un único ``cq.Assembly`` con nombres de
pieza, listo para generar los planos de la etapa 3 y para que el compañero
de montaje identifique cada componente.

El chasis incluye el collar del acople rápido; el brazo incluye la brida y el
eje. La cámara y el SG90 se montan sobre la bandeja de electrónica.

Uso (PowerShell)::

    uv run python cad/conjunto.py

El ensamblaje no exporta archivos todavía: la exportación STL/STEP/DXF y el
PDF técnico son la etapa 3.
"""

from __future__ import annotations

import cadquery as cq

try:  # Ejecución como paquete: ``python -m cad.conjunto``
    from . import params as P
    from . import brazo as BRAZO_MOD
    from . import camara as CAMARA_MOD
    from . import chasis as CHASIS_MOD
    from . import pinza as PINZA_MOD
    from .geometria import compuesto, dimensiones, rotar_y_inclinar
except ImportError:  # Ejecución directa: ``python cad/conjunto.py``
    import params as P
    import brazo as BRAZO_MOD
    import camara as CAMARA_MOD
    import chasis as CHASIS_MOD
    import pinza as PINZA_MOD
    from geometria import compuesto, dimensiones, rotar_y_inclinar


POSES_VALIDAS = tuple(P.POSES)
MODOS_VALIDOS = CHASIS_MOD.MODOS

PENDIENTES = CAMARA_MOD.PENDIENTES + (
    "Verificar en banco que el brazo y la pinza no interfieren con el soporte "
    "de cámara al girar la torreta ±90° en todas las poses.",
    "Comprobar el apriete del acople rápido y el juego radial de 0,2 mm con "
    "las piezas impresas.",
    "Confirmar que los dos tornillos M3 del soporte de cámara no tocan la "
    "electrónica de la bandeja.",
)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def _pose(nombre_pose: str) -> tuple[P.Pose, dict]:
    clave = nombre_pose.upper()
    if clave not in P.POSES:
        raise ValueError(
            f"Pose desconocida: {nombre_pose}. Válidas: {', '.join(POSES_VALIDAS)}"
        )
    pose = P.POSES[clave]
    seleccion = BRAZO_MOD.seleccionar_pose(pose)
    if seleccion is None:
        raise ValueError(f"La pose {clave} no tiene solución dentro de los límites")
    return pose, seleccion


def _inclinacion(inclinacion_camara: float | None) -> float:
    if inclinacion_camara is None:
        return CAMARA_MOD.angulo_nominal()
    return float(inclinacion_camara)


def _pinza_en_pose(
    q1: float,
    q2: float,
    q3: float,
    phi: float = 0.0,
) -> cq.Assembly:
    """Pinza con sus piezas nombradas, colocada en la muñeca."""
    ensamblaje = cq.Assembly(name="pinza")
    muneca = BRAZO_MOD.punto_muneca(q1, q2, phi)
    tool = q1 + q2 + q3
    piezas = (
        ("palma", PINZA_MOD.palma(), cq.Color(0.2, 0.55, 0.75)),
        ("mordazas", PINZA_MOD.mordazas(), cq.Color(0.15, 0.35, 0.65)),
        ("servo_mg90s", PINZA_MOD.servo(), cq.Color(0.6, 0.15, 0.15)),
    )
    for nombre, pieza, color in piezas:
        ensamblaje.add(
            rotar_y_inclinar(pieza, tool, phi, muneca),
            name=nombre,
            color=color,
        )
    return ensamblaje


def _pelota(centro: tuple[float, float, float]) -> cq.Workplane:
    """Esfera de referencia para comprobar el agarre (no es una pieza)."""
    return cq.Workplane("XY").sphere(P.PELOTA.radio).translate(centro)


# ---------------------------------------------------------------------------
# Ensamblaje
# ---------------------------------------------------------------------------


def construir_conjunto(
    modo: str = "carton",
    nombre_pose: str = "TRANSPORTE",
    inclinacion_camara: float | None = None,
    incluir_pelota: bool = False,
) -> cq.Assembly:
    """Ensamblaje completo del robot con nombres de pieza.

    ``modo`` elige chasis de cartón-trupan (``carton``) o impreso (``impreso``).
    ``nombre_pose`` es una clave de ``params.POSES``. Si
    ``inclinacion_camara`` es ``None`` se usa la inclinación nominal que
    apunta a la pelota en RECOGIDA.
    """
    if modo not in MODOS_VALIDOS:
        raise ValueError(f"Modo desconocido: {modo}. Válidos: {', '.join(MODOS_VALIDOS)}")
    pose, seleccion = _pose(nombre_pose)
    q1, q2, q3 = seleccion["q1"], seleccion["q2"], seleccion["q3"]
    inclinacion = _inclinacion(inclinacion_camara)

    ensamblaje = cq.Assembly(name=f"robot_{modo}")
    ensamblaje.add(
        CHASIS_MOD.construir_chasis(modo),
        name="chasis",
    )
    ensamblaje.add(
        BRAZO_MOD.construir_brazo(
            q1,
            q2,
            q3,
            incluir_pinza=False,
            incluir_acople=True,
        ),
        name="brazo",
    )
    ensamblaje.add(_pinza_en_pose(q1, q2, q3), name="pinza")
    ensamblaje.add(
        CAMARA_MOD.construir_soporte_camara(inclinacion),
        name="soporte_camara",
    )
    if incluir_pelota:
        ensamblaje.add(
            _pelota(BRAZO_MOD.punto_pelota(q1, q2, q3)),
            name="pelota_referencia",
            color=cq.Color(0.15, 0.35, 0.85),
        )
    return ensamblaje


def forma_conjunto(
    modo: str = "carton",
    nombre_pose: str = "TRANSPORTE",
    inclinacion_camara: float | None = None,
    incluir_pelota: bool = False,
) -> cq.Compound:
    """Sólido compuesto del robot completo para medir y validar."""
    pose, seleccion = _pose(nombre_pose)
    q1, q2, q3 = seleccion["q1"], seleccion["q2"], seleccion["q3"]
    inclinacion = _inclinacion(inclinacion_camara)

    partes: list[cq.Workplane | cq.Shape | cq.Compound] = [
        CHASIS_MOD.forma_chasis(modo),
        BRAZO_MOD.forma_brazo(
            q1,
            q2,
            q3,
            incluir_pinza=False,
            incluir_acople=True,
        ),
        BRAZO_MOD.forma_pinza_pose(q1, q2, q3),
        CAMARA_MOD.forma_soporte(),
        CAMARA_MOD.forma_camara(inclinacion),
    ]
    if incluir_pelota:
        partes.append(_pelota(BRAZO_MOD.punto_pelota(q1, q2, q3)))
    return compuesto(partes)


def resumen_conjunto(
    modo: str = "carton",
    nombre_pose: str = "TRANSPORTE",
    inclinacion_camara: float | None = None,
) -> dict:
    """Datos del ensamblaje para el informe y la etapa de planos."""
    pose, seleccion = _pose(nombre_pose)
    inclinacion = _inclinacion(inclinacion_camara)
    conjunto = forma_conjunto(modo, nombre_pose, inclinacion)
    chasis = CHASIS_MOD.forma_chasis(modo)
    modulo_brazo = BRAZO_MOD.forma_brazo_plegado(
        incluir_pinza=True,
        incluir_acople=True,
    )
    modulo_camara = CAMARA_MOD.forma_soporte_camara(inclinacion)
    return {
        "modo": modo,
        "pose": pose.nombre,
        "q1": round(seleccion["q1"], 2),
        "q2": round(seleccion["q2"], 2),
        "q3": round(seleccion["q3"], 2),
        "inclinacion_camara_deg": round(inclinacion, 2),
        "dimensiones_mm": tuple(round(v, 1) for v in dimensiones(conjunto)),
        "volumen_mm3": round(float(conjunto.Volume()), 1),
        "modulos_mm": {
            "chasis": tuple(round(v, 1) for v in dimensiones(chasis)),
            "brazo_desmontado": tuple(round(v, 1) for v in dimensiones(modulo_brazo)),
            "camara": tuple(round(v, 1) for v in dimensiones(modulo_camara)),
        },
        "pendientes": list(PENDIENTES),
    }


if __name__ == "__main__":
    resumen = resumen_conjunto()
    print("Conjunto completo del robot")
    print(f"  Modo ................. {resumen['modo']}")
    print(
        f"  Pose ................. {resumen['pose']} "
        f"(q1={resumen['q1']:.2f}°, q2={resumen['q2']:.2f}°, "
        f"q3={resumen['q3']:.2f}°)"
    )
    print(
        f"  Inclinación cámara ... {resumen['inclinacion_camara_deg']:.2f}° "
        "hacia abajo"
    )
    print(
        "  Envolvente ........... "
        + " x ".join(f"{v:.1f}" for v in resumen["dimensiones_mm"])
        + " mm"
    )
    for nombre, dims in resumen["modulos_mm"].items():
        print(
            f"  {nombre:21s} " + " x ".join(f"{v:.1f}" for v in dims) + " mm"
        )
    print(f"  Volumen .............. {resumen['volumen_mm3']:.0f} mm³")
    print("\nPendiente de prueba física:")
    for pendiente in resumen["pendientes"]:
        print(f"  - {pendiente}")
