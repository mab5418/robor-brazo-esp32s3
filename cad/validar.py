# -*- coding: utf-8 -*-
"""Validación cinemática, de colisiones y de plegado del robot.

Ejecución (PowerShell)::

    uv run python cad/validar.py

Genera:

* ``tests/resultados/validacion_cad.json``
* ``tests/resultados/validacion_cad.md``

Código de salida: ``0`` si no hay fallos críticos, ``1`` en caso contrario.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from datetime import datetime
from math import sqrt
from pathlib import Path

import cadquery as cq

try:
    from . import params as P
    from . import arco as ARCO_MOD
    from . import brazo as BRAZO_MOD
    from . import camara as CAMARA_MOD
    from . import chasis as CHASIS_MOD
    from . import conjunto as CONJUNTO_MOD
    from . import pinza as PINZA_MOD
    from .geometria import caja_envolvente, colision, compuesto, dimensiones
except ImportError:
    import params as P
    import arco as ARCO_MOD
    import brazo as BRAZO_MOD
    import camara as CAMARA_MOD
    import chasis as CHASIS_MOD
    import conjunto as CONJUNTO_MOD
    import pinza as PINZA_MOD
    from geometria import caja_envolvente, colision, compuesto, dimensiones

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "tests" / "resultados"

for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        try:
            _flujo.reconfigure(errors="replace")
        except (ValueError, OSError):  # pragma: no cover
            pass


@dataclass
class Resultado:
    categoria: str
    nombre: str
    correcto: bool
    detalle: str
    critico: bool = True
    datos: dict = field(default_factory=dict)

    def como_dict(self) -> dict:
        return {
            "categoria": self.categoria,
            "nombre": self.nombre,
            "correcto": self.correcto,
            "critico": self.critico,
            "detalle": self.detalle,
            "datos": self.datos,
        }


class Validador:
    def __init__(self) -> None:
        self.resultados: list[Resultado] = []
        self.colisiones: list[dict] = []
        self.poses: dict[str, dict] = {}
        self.plegado: dict[str, dict] = {}
        self.camara: dict = {}
        self.conjunto: dict = {}
        self.pendientes: list[dict] = []

    def agregar(
        self,
        categoria: str,
        nombre: str,
        correcto: bool,
        detalle: str,
        critico: bool = True,
        datos: dict | None = None,
    ) -> None:
        self.resultados.append(
            Resultado(categoria, nombre, correcto, detalle, critico, datos or {})
        )

    # -- Cinemática --------------------------------------------------------

    def validar_poses(self) -> None:
        for nombre, pose in P.POSES.items():
            datos = BRAZO_MOD.resumen_pose(pose)
            self.poses[nombre] = datos
            if not datos["valida"]:
                self.agregar(
                    "Cinemática",
                    f"Pose {nombre}",
                    False,
                    f"sin solución dentro de los límites articulares; "
                    f"distancia hombro-muñeca {datos['distancia']:.1f} mm",
                )
                continue

            distancia = datos["distancia"]
            self.agregar(
                "Cinemática",
                f"Alcance {nombre}",
                distancia <= P.BRAZO.alcance_maximo + 1e-6,
                f"{distancia:.1f} mm de {P.BRAZO.alcance_maximo:.0f} mm "
                f"(margen {P.BRAZO.alcance_maximo - distancia:.1f} mm)",
                datos=datos,
            )
            q1, q2, q3 = datos["q1"], datos["q2"], datos["q3"]
            dentro = (
                P.BRAZO.limite_hombro[0] <= q1 <= P.BRAZO.limite_hombro[1]
                and P.BRAZO.limite_codo[0] <= q2 <= P.BRAZO.limite_codo[1]
                and P.BRAZO.limite_muneca[0] <= q3 <= P.BRAZO.limite_muneca[1]
            )
            self.agregar(
                "Cinemática",
                f"Límites {nombre}",
                dentro,
                f"q1={q1:.1f}° en {P.BRAZO.limite_hombro}, "
                f"q2={q2:.1f}° en {P.BRAZO.limite_codo}, "
                f"q3={q3:.1f}° en {P.BRAZO.limite_muneca}",
            )
            tool = datos.get("tool_exacto", q1 + q2 + q3)
            error_tool = abs(((tool - pose.angulo_pinza + 180.0) % 360.0) - 180.0)
            self.agregar(
                "Cinemática",
                f"Orientación de pinza {nombre}",
                error_tool <= 1e-6,
                f"ángulo de herramienta {tool:.4f}° frente a "
                f"{pose.angulo_pinza:.2f}° (error {error_tool:.2e}°)",
            )

    def validar_recogida(self) -> None:
        pose = P.POSES["RECOGIDA"]
        datos = self.poses.get("RECOGIDA", {})
        if not datos.get("valida"):
            return
        z_pelota = datos["pelota"][2]
        penetracion = max(0.0, P.PELOTA.radio - z_pelota)
        self.agregar(
            "Geometría",
            "Pelota sobre el suelo",
            penetracion <= P.TOLERANCIA_SUELO,
            f"centro a {z_pelota:.1f} mm; radio {P.PELOTA.radio:.1f} mm; "
            f"penetración {penetracion:.1f} mm (tolerancia "
            f"{P.TOLERANCIA_SUELO:.1f} mm)",
            critico=False,
            datos={"z_centro": z_pelota, "penetracion": penetracion},
        )

    # -- Pinza -------------------------------------------------------------

    def validar_pinza(self) -> None:
        for correcto, criterio, detalle in PINZA_MOD.verificar_pinza():
            self.agregar("Pinza", criterio, correcto, detalle)

        # Envolvente radial real de las mordazas dentro del hueco: el borde
        # exterior está a 32,5 mm en el plano y la mordaza tiene altura finita.
        radio_3d = sqrt(
            P.PINZA.radio_exterior_liberacion ** 2
            + (P.PINZA.altura_mordaza / 2.0) ** 2
        )
        holgura = P.ARCO.radio_hueco_superior - radio_3d
        self.agregar(
            "Pinza",
            "Envolvente radial 3D en Ø70",
            holgura >= P.HOLGURA_MINIMA_PINZA,
            f"radio 3D {radio_3d:.2f} mm (32,5 mm de radio y "
            f"{P.PINZA.altura_mordaza / 2.0:.1f} mm de media altura); "
            f"holgura {holgura:.2f} mm",
            datos={"radio_3d": radio_3d, "holgura": holgura},
        )

    # -- Colisiones --------------------------------------------------------

    def _colision(
        self,
        contexto: str,
        a: cq.Shape | cq.Compound,
        b: cq.Shape | cq.Compound,
        detalle: str,
        critico: bool = True,
    ) -> None:
        hay, volumen = colision(a, b)
        self.colisiones.append(
            {
                "contexto": contexto,
                "detalle": detalle,
                "colision": hay,
                "volumen_mm3": round(volumen, 3),
            }
        )
        self.agregar(
            "Colisiones",
            f"{contexto}: {detalle}",
            not hay,
            "sin interferencia" if not hay else f"interferencia de {volumen:.1f} mm³",
            critico=critico,
            datos={"volumen_mm3": round(volumen, 3)},
        )

    def validar_colisiones(self) -> None:
        chasis = CHASIS_MOD.forma_chasis("carton")
        arco = ARCO_MOD.forma_arco()

        for nombre in ("HUECO_INFERIOR", "HUECO_SUPERIOR"):
            pose = P.POSES[nombre]
            seleccion = BRAZO_MOD.seleccionar_pose(pose)
            if seleccion is None:
                continue
            x_placa = pose.x_hombro + P.BRAZO.distancia_muneca_centro_pelota
            arco_pose = arco.translate((x_placa, 0.0, 0.0))
            brazo = BRAZO_MOD.forma_brazo(
                seleccion["q1"],
                seleccion["q2"],
                seleccion["q3"],
                incluir_pinza=False,
            )
            pinza = BRAZO_MOD.forma_pinza_pose(
                seleccion["q1"],
                seleccion["q2"],
                seleccion["q3"],
            )

            self._colision(
                nombre,
                chasis,
                arco_pose,
                "chasis contra pórtico",
            )
            self._colision(
                nombre,
                brazo,
                arco_pose,
                "brazo contra pórtico",
            )
            self._colision(
                nombre,
                pinza,
                arco_pose,
                f"pinza contra placa en el hueco (centro X={x_placa:.0f} mm)",
            )
            self._colision(
                nombre,
                brazo,
                chasis,
                "brazo contra chasis",
            )
            self._colision(
                nombre,
                pinza,
                chasis,
                "pinza contra chasis",
            )

        # Interferencias internas del chasis que no deben existir.
        for signo, sufijo in ((1.0, "izquierda"), (-1.0, "derecha")):
            self._colision(
                "Chasis",
                CHASIS_MOD.rueda(signo),
                CHASIS_MOD.pared_lateral(signo, "carton"),
                f"rueda {sufijo} contra pared lateral",
            )
            self._colision(
                "Chasis",
                CHASIS_MOD.rueda(signo),
                CHASIS_MOD.soporte_motor(signo),
                f"rueda {sufijo} contra soporte de motor",
            )
        self._colision(
            "Chasis",
            CHASIS_MOD.torre_hombro(),
            CHASIS_MOD.bandeja_electronica(),
            "torreta contra bandeja de electrónica",
        )
        self._colision(
            "Chasis",
            CHASIS_MOD.bateria_y_protoboard(),
            CHASIS_MOD.motor(1.0),
            "batería/protoboard contra motor izquierdo",
        )
        self._colision(
            "Chasis",
            CHASIS_MOD.bateria_y_protoboard(),
            CHASIS_MOD.motor(-1.0),
            "batería/protoboard contra motor derecho",
        )

    # -- Acople rápido -----------------------------------------------------

    def validar_acople(self) -> None:
        acople = P.ACOPLE
        self.agregar(
            "Acople rápido",
            "Interfaz de desmontaje del brazo",
            acople.activo,
            f"brida Ø{2.0 * acople.brida_radio:.0f} mm dentro de collar "
            f"Ø{2.0 * acople.brida_radio_exterior:.0f} mm; eje "
            f"Ø{acople.eje_diametro:.1f} mm; pasador Ø"
            f"{acople.pasador_diametro:.1f} mm; juego radial "
            f"{acople.juego:.1f} mm",
            datos={
                "brida_radio": acople.brida_radio,
                "brida_radio_exterior": acople.brida_radio_exterior,
                "brida_espesor": acople.brida_espesor,
                "eje_diametro": round(acople.eje_diametro, 2),
                "pasador_diametro": acople.pasador_diametro,
                "juego": acople.juego,
            },
        )
        pared_collar = acople.brida_radio_exterior - acople.brida_radio
        self.agregar(
            "Acople rápido",
            "Pared del collar",
            pared_collar >= P.BRAZO.eje_hombro_radio,
            f"{pared_collar:.1f} mm de pared; mínimo "
            f"{P.BRAZO.eje_hombro_radio:.1f} mm (radio del alojamiento)",
        )
        holgura_eje = P.BRAZO.eje_hombro_radio - acople.eje_diametro / 2.0
        self.agregar(
            "Acople rápido",
            "Holgura del eje en el alojamiento",
            holgura_eje >= acople.juego - 1e-9,
            f"{holgura_eje:.2f} mm radiales; juego exigido "
            f"{acople.juego:.1f} mm",
        )

    # -- Plegado -----------------------------------------------------------

    def validar_plegado(self) -> None:
        chasis = CHASIS_MOD.forma_chasis("carton")
        dims_chasis = dimensiones(chasis)
        mayor_chasis = max(dims_chasis)
        cumple_chasis = mayor_chasis <= P.PLEGADO.cubo + P.PLEGADO.tolerancia
        self.plegado["chasis_guardado"] = {
            "dimensiones": tuple(round(v, 1) for v in dims_chasis),
            "mayor": round(mayor_chasis, 1),
            "limite": P.PLEGADO.cubo,
            "cumple": cumple_chasis,
            "deficit": round(max(0.0, mayor_chasis - P.PLEGADO.cubo), 1),
            "guardado": True,
        }
        self.agregar(
            "Plegado",
            "Chasis guardado (configuración aprobada)",
            cumple_chasis,
            f"{dims_chasis[0]:.1f} x {dims_chasis[1]:.1f} x "
            f"{dims_chasis[2]:.1f} mm; mayor {mayor_chasis:.1f} mm de "
            f"{P.PLEGADO.cubo:.0f} mm. Configuración: "
            f"{P.PLEGADO.configuracion}",
            datos=self.plegado["chasis_guardado"],
        )

        # El brazo montado se reporta como información, no como guardado.
        brazo = BRAZO_MOD.forma_brazo_plegado(
            incluir_pinza=False,
            incluir_acople=False,
        )
        robot = compuesto([chasis, brazo])
        dims = dimensiones(robot)
        mayor = max(dims)
        self.plegado["brazo_montado"] = {
            "dimensiones": tuple(round(v, 1) for v in dims),
            "mayor": round(mayor, 1),
            "limite": P.PLEGADO.cubo,
            "cumple": mayor <= P.PLEGADO.cubo + P.PLEGADO.tolerancia,
            "deficit": round(max(0.0, mayor - P.PLEGADO.cubo), 1),
            "guardado": False,
        }
        self.agregar(
            "Plegado",
            "Brazo montado (informativo, no es guardado)",
            True,
            f"{dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm; "
            f"mayor {mayor:.1f} mm. No es la configuración de guardado: "
            f"el brazo se desmonta y se guarda como módulo separado",
            critico=False,
            datos=self.plegado["brazo_montado"],
        )
        self._colision(
            "Plegado",
            brazo,
            chasis,
            "brazo plegado contra chasis (montaje informativo)",
        )

        brazo_con_pinza = BRAZO_MOD.forma_brazo_plegado(
            incluir_pinza=True,
            incluir_acople=False,
        )
        robot_con_pinza = compuesto([chasis, brazo_con_pinza])
        dims_con = dimensiones(robot_con_pinza)
        mayor_con = max(dims_con)
        self.plegado["brazo_montado_con_pinza"] = {
            "dimensiones": tuple(round(v, 1) for v in dims_con),
            "mayor": round(mayor_con, 1),
            "limite": P.PLEGADO.cubo,
            "cumple": mayor_con <= P.PLEGADO.cubo + P.PLEGADO.tolerancia,
            "deficit": round(max(0.0, mayor_con - P.PLEGADO.cubo), 1),
            "guardado": False,
        }
        self.agregar(
            "Plegado",
            "Brazo montado con pinza (informativo, no es guardado)",
            True,
            f"{dims_con[0]:.1f} x {dims_con[1]:.1f} x {dims_con[2]:.1f} mm; "
            f"mayor {mayor_con:.1f} mm. La pinza queda dentro de la "
            f"envolvente del brazo",
            critico=False,
            datos=self.plegado["brazo_montado_con_pinza"],
        )
        self._colision(
            "Plegado",
            brazo_con_pinza,
            chasis,
            "brazo plegado con pinza contra chasis (montaje informativo)",
            critico=False,
        )

        # Módulo de brazo desmontado, con su brida de acople y pinza.
        modulo = BRAZO_MOD.forma_brazo_plegado(
            incluir_pinza=True,
            incluir_acople=True,
        )
        dims_modulo = dimensiones(modulo)
        self.agregar(
            "Acople rápido",
            "Módulo de brazo desmontado",
            True,
            f"{dims_modulo[0]:.1f} x {dims_modulo[1]:.1f} x "
            f"{dims_modulo[2]:.1f} mm; se guarda separado del chasis, "
            f"sin límite de cubo",
            critico=False,
            datos={
                "dimensiones": tuple(round(v, 1) for v in dims_modulo),
                "mayor": round(max(dims_modulo), 1),
            },
        )

    # -- Cámara ------------------------------------------------------------

    def validar_camara(self) -> None:
        chasis = CHASIS_MOD.forma_chasis("carton")
        soporte = CAMARA_MOD.forma_soporte()
        movil = CAMARA_MOD.forma_camara()
        completa = CAMARA_MOD.forma_soporte_camara()

        dims_chasis = dimensiones(chasis)
        dims_camara = dimensiones(completa)
        x0c, x1c, y0c, y1c, _, z1c = caja_envolvente(chasis)
        x0m, x1m, y0m, y1m, z0m, z1m = caja_envolvente(completa)

        dentro_x = x0m >= x0c - 1e-6 and x1m <= x1c + 1e-6
        dentro_y = y0m >= y0c - 1e-6 and y1m <= y1c + 1e-6
        self.agregar(
            "Cámara",
            "Soporte dentro del chasis",
            dentro_x and dentro_y,
            f"X {x0m:.1f}..{x1m:.1f} dentro de {x0c:.1f}..{x1c:.1f}; "
            f"Y {y0m:.1f}..{y1m:.1f} dentro de {y0c:.1f}..{y1c:.1f}",
            datos={
                "x": (round(x0m, 1), round(x1m, 1)),
                "y": (round(y0m, 1), round(y1m, 1)),
            },
        )
        self.agregar(
            "Cámara",
            "Altura del soporte",
            z1m <= P.CHASIS.alto_total_sin_brazo + P.PLEGADO.tolerancia,
            f"cota superior {z1m:.1f} mm; altura del chasis "
            f"{P.CHASIS.alto_total_sin_brazo:.1f} mm",
            datos={"z_max": round(z1m, 1)},
        )
        self.agregar(
            "Cámara",
            "Sin aumento de la envolvente del chasis",
            z1m <= z1c + P.PLEGADO.tolerancia
            and x1m <= x1c + P.PLEGADO.tolerancia,
            f"cámara {x0m:.1f}..{x1m:.1f} x {z0m:.1f}..{z1m:.1f} mm; "
            f"chasis {x0c:.1f}..{x1c:.1f} x 0..{z1c:.1f} mm",
            datos={"z_chasis": round(z1c, 1), "z_camara": round(z1m, 1)},
        )
        mayor = max(dims_camara)
        self.agregar(
            "Cámara",
            "Envolvente del soporte",
            mayor <= P.PLEGADO.cubo + P.PLEGADO.tolerancia,
            f"{dims_camara[0]:.1f} x {dims_camara[1]:.1f} x "
            f"{dims_camara[2]:.1f} mm; mayor {mayor:.1f} mm de "
            f"{P.PLEGADO.cubo:.0f} mm",
            datos={"dimensiones": tuple(round(v, 1) for v in dims_camara)},
        )
        angulo = CAMARA_MOD.angulo_nominal()
        self.agregar(
            "Cámara",
            "Alineación nominal con la pelota",
            0.0 < angulo < 90.0,
            f"{angulo:.2f}° hacia abajo desde el pivote; objetivo: centro de "
            f"la pelota en RECOGIDA. Estimación de diseño, no calibración",
            datos={"angulo_deg": round(angulo, 2)},
        )

        self.camara = CAMARA_MOD.resumen_camara()
        self.camara.update(
            {
                "dimensiones_mm": tuple(round(v, 1) for v in dims_camara),
                "altura_max_mm": round(z1m, 1),
                "dentro_chasis": bool(dentro_x and dentro_y),
            }
        )
        for pendiente in CAMARA_MOD.PENDIENTES:
            self.pendientes.append({"categoria": "Cámara", "detalle": pendiente})

        self._colision(
            "Cámara",
            soporte,
            chasis,
            "soporte de cámara contra chasis",
        )
        self._colision(
            "Cámara",
            movil,
            chasis,
            "cámara inclinada contra chasis",
        )
        self._colision(
            "Cámara",
            movil,
            soporte,
            "cámara inclinada contra soporte",
        )

        for nombre, pose in P.POSES.items():
            seleccion = BRAZO_MOD.seleccionar_pose(pose)
            if seleccion is None:
                continue
            brazo = BRAZO_MOD.forma_brazo(
                seleccion["q1"],
                seleccion["q2"],
                seleccion["q3"],
                incluir_pinza=False,
            )
            pinza = BRAZO_MOD.forma_pinza_pose(
                seleccion["q1"],
                seleccion["q2"],
                seleccion["q3"],
            )
            self._colision(
                "Cámara",
                movil,
                brazo,
                f"cámara contra brazo en {nombre}",
            )
            self._colision(
                "Cámara",
                soporte,
                brazo,
                f"soporte contra brazo en {nombre}",
            )
            self._colision(
                "Cámara",
                movil,
                pinza,
                f"cámara contra pinza en {nombre}",
            )

        arco = ARCO_MOD.forma_arco()
        for nombre in ("HUECO_INFERIOR", "HUECO_SUPERIOR"):
            pose = P.POSES[nombre]
            x_placa = pose.x_hombro + P.BRAZO.distancia_muneca_centro_pelota
            arco_pose = arco.translate((x_placa, 0.0, 0.0))
            self._colision(
                "Cámara",
                movil,
                arco_pose,
                f"cámara contra pórtico en {nombre}",
            )

    # -- Conjunto completo -------------------------------------------------

    def validar_conjunto(self) -> None:
        ensamblaje = CONJUNTO_MOD.construir_conjunto()
        compuesto_conjunto = CONJUNTO_MOD.forma_conjunto()
        dims = dimensiones(compuesto_conjunto)
        volumen = float(compuesto_conjunto.Volume())
        self.agregar(
            "Conjunto",
            "Sólido del ensamblaje completo",
            volumen > 0.0,
            f"{dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm; "
            f"volumen {volumen:.0f} mm³",
            datos={
                "dimensiones": tuple(round(v, 1) for v in dims),
                "volumen_mm3": round(volumen, 1),
            },
        )

        nombres = set(ensamblaje.objects)
        for nombre in ("chasis", "brazo", "pinza", "soporte_camara"):
            self.agregar(
                "Conjunto",
                f"Subconjunto {nombre}",
                nombre in nombres,
                f"{'presente' if nombre in nombres else 'ausente'} en el "
                f"ensamblaje",
            )

        self.conjunto = CONJUNTO_MOD.resumen_conjunto()
        self.conjunto["volumen_mm3"] = round(volumen, 1)
        self.conjunto["nombres"] = sorted(nombres)

        self._colision(
            "Conjunto",
            BRAZO_MOD.acople_hombro(),
            CHASIS_MOD.yugo_hombro(),
            "brida del acople dentro del collar",
        )

        chasis = CHASIS_MOD.forma_chasis("carton")
        movil = CAMARA_MOD.forma_camara()
        for nombre, pose in P.POSES.items():
            seleccion = BRAZO_MOD.seleccionar_pose(pose)
            if seleccion is None:
                continue
            brazo = BRAZO_MOD.forma_brazo(
                seleccion["q1"],
                seleccion["q2"],
                seleccion["q3"],
                incluir_pinza=False,
            )
            pinza = BRAZO_MOD.forma_pinza_pose(
                seleccion["q1"],
                seleccion["q2"],
                seleccion["q3"],
            )
            self._colision(
                "Conjunto",
                brazo,
                chasis,
                f"brazo contra chasis en {nombre}",
            )
            self._colision(
                "Conjunto",
                pinza,
                chasis,
                f"pinza contra chasis en {nombre}",
            )
            self._colision(
                "Conjunto",
                pinza,
                movil,
                f"pinza contra cámara en {nombre}",
            )

        for pendiente in CONJUNTO_MOD.PENDIENTES:
            if pendiente not in CAMARA_MOD.PENDIENTES:
                self.pendientes.append(
                    {"categoria": "Conjunto", "detalle": pendiente}
                )

    # -- Parámetros --------------------------------------------------------

    def validar_parametros(self) -> None:
        for correcto, criterio, detalle in P.comprobar_coherencia():
            self.agregar("Parámetros", criterio, correcto, detalle)

    # -- Informe -----------------------------------------------------------

    def ejecutar(self) -> dict:
        self.validar_parametros()
        self.validar_poses()
        self.validar_recogida()
        self.validar_pinza()
        self.validar_colisiones()
        self.validar_acople()
        self.validar_plegado()
        self.validar_camara()
        self.validar_conjunto()

        criticos = [r for r in self.resultados if r.critico]
        fallos = [r for r in criticos if not r.correcto]
        avisos = [r for r in self.resultados if not r.critico and not r.correcto]
        resumen = {
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "total": len(self.resultados),
            "criticos": len(criticos),
            "fallos_criticos": len(fallos),
            "avisos": len(avisos),
            "pendientes": len(self.pendientes),
            "listo": not fallos,
        }
        return {
            "resumen": resumen,
            "poses": self.poses,
            "plegado": self.plegado,
            "camara": self.camara,
            "conjunto": self.conjunto,
            "pendientes": self.pendientes,
            "colisiones": self.colisiones,
            "resultados": [r.como_dict() for r in self.resultados],
        }


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------


def escribir_json(informe: dict) -> Path:
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    ruta = RESULTADOS / "validacion_cad.json"
    ruta.write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding="utf-8")
    return ruta


def escribir_markdown(informe: dict) -> Path:
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    ruta = RESULTADOS / "validacion_cad.md"
    lineas = [
        "# Validación CAD — Robot recogepelotas ESP32-S3",
        "",
        f"Fecha: {informe['resumen']['fecha']}",
        "",
        "## Resumen",
        "",
        f"- Comprobaciones: **{informe['resumen']['total']}**",
        f"- Fallos críticos: **{informe['resumen']['fallos_criticos']}**",
        f"- Avisos no críticos: **{informe['resumen']['avisos']}**",
        f"- Pendientes de verificación física: "
        f"**{informe['resumen']['pendientes']}**",
        f"- Estado: **{'LISTO' if informe['resumen']['listo'] else 'REVISAR'}**",
        "",
        "## Poses",
        "",
        "| Pose | q1 (°) | q2 (°) | q3 (°) | Distancia (mm) | Pelota (x, y, z) |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for nombre, datos in informe["poses"].items():
        if datos.get("valida"):
            pelota = ", ".join(f"{v:.1f}" for v in datos["pelota"])
            lineas.append(
                f"| {nombre} | {datos['q1']:.2f} | {datos['q2']:.2f} | "
                f"{datos['q3']:.2f} | {datos['distancia']:.1f} | {pelota} |"
            )
        else:
            lineas.append(f"| {nombre} | — | — | — | {datos['distancia']:.1f} | sin solución |")
    lineas.extend(
        [
            "",
            "## Plegado",
            "",
            "| Variante | Dimensiones (mm) | Mayor (mm) | Límite (mm) | Déficit (mm) | Cumple |",
            "|---|---|---:|---:|---:|---|",
        ]
    )
    for nombre, datos in informe["plegado"].items():
        dims = " x ".join(f"{v:.1f}" for v in datos["dimensiones"])
        deficit = datos.get("deficit", max(0.0, datos["mayor"] - datos["limite"]))
        guardado = datos.get("guardado", True)
        estado = "sí" if datos["cumple"] else ("no (informativo)" if not guardado else "no")
        lineas.append(
            f"| {nombre.replace('_', ' ')} | {dims} | {datos['mayor']:.1f} | "
            f"{datos['limite']:.0f} | {deficit:.1f} | {estado} |"
        )
    cam = informe["camara"]
    conj = informe["conjunto"]
    dim_cam = " × ".join(f"{v:.1f}" for v in cam["dimensiones_mm"])
    vol_cam = " × ".join(f"{v:.1f}" for v in cam["volumen_camara_mm"])
    servo_cam = " × ".join(f"{v:.1f}" for v in cam["servo_provisional_mm"])
    dim_conj = " × ".join(f"{v:.1f}" for v in conj["dimensiones_mm"])
    vol_max = max(
        (col["volumen_mm3"] for col in informe["colisiones"]),
        default=0.0,
    )

    lineas.extend(
        [
            "",
            "## Cámara",
            "",
            f"- Base: **{cam['base_mm'][0]:.1f} × {cam['base_mm'][1]:.1f} × "
            f"{cam['base_mm'][2]:.1f} mm** sobre la bandeja.",
            f"- Pivote: **({cam['pivote_mm'][0]:.1f}, "
            f"{cam['pivote_mm'][1]:.1f}, {cam['pivote_mm'][2]:.1f}) mm**.",
            f"- Inclinación nominal: **{cam['angulo_nominal_deg']:.2f}°** hacia "
            "abajo (estimación de diseño; pendiente calibrar con la lente).",
            f"- Envolvente completa: **{dim_cam} mm**; altura máxima "
            f"{cam['altura_max_mm']:.1f} mm.",
            f"- Volumen reservado para la cámara: **{vol_cam} mm** "
            "(sección transversal del módulo CAM).",
            f"- Servo provisional: **{servo_cam} mm** (envolvente del MG90S; "
            "el SG90 real está pendiente).",
            "",
            "## Conjunto completo",
            "",
            f"- Modo: **{conj['modo']}**; pose: **{conj['pose']}** "
            f"(q1={conj['q1']:.2f}°, q2={conj['q2']:.2f}°, "
            f"q3={conj['q3']:.2f}°).",
            f"- Inclinación de cámara: **{conj['inclinacion_camara_deg']:.2f}°**.",
            f"- Envolvente: **{dim_conj} mm**; volumen "
            f"{conj['volumen_mm3']:.0f} mm³.",
            "",
            "| Módulo | Dimensiones (mm) |",
            "|---|---|",
        ]
    )
    for nombre, dims in conj["modulos_mm"].items():
        lineas.append(
            f"| {nombre.replace('_', ' ')} | "
            + " × ".join(f"{v:.1f}" for v in dims)
            + " |"
        )
    lineas.extend(
        [
            "",
            "## Pendientes de verificación física",
            "",
            "| Categoría | Detalle |",
            "|---|---|",
        ]
    )
    for pendiente in informe["pendientes"]:
        detalle = pendiente["detalle"].replace("|", "/")
        lineas.append(f"| {pendiente['categoria']} | {detalle} |")
    lineas.extend(
        [
            "",
            "## Hallazgos",
            "",
            "- **Configuración de guardado aprobada (opción 1)**: chasis sin",
            "  brazo, 244,0 × 214,0 × 132,0 mm. El collar del acople añade",
            "  7 mm sobre los 125 mm anteriores; sigue cumpliendo el cubo de",
            "  250 mm.",
            "- **Brazo de 2 × 230 mm conservado**: se guarda como módulo",
            "  separado. Montado mide 258,2 × 258,5 × 257,3 mm; es un dato",
            "  informativo, no la configuración de guardado.",
            "- **Acople rápido**: brida Ø36 mm dentro de collar Ø44 mm, eje",
            "  Ø7,6 mm, pasador Ø3,2 mm y juego radial 0,2 mm. Se deriva de",
            "  cotas ya existentes (disco del hombro, horquilla, tornillo de",
            "  motor y holgura de encastre).",
            "- **Soporte de cámara**: base de 30 × 52,3 mm sobre la bandeja,",
            "  pivote a 89,7 mm y placa de 30 × 30 mm. La altura máxima queda",
            f"  en {cam['altura_max_mm']:.1f} mm, por debajo de los 132 mm del",
            "  chasis. No se inventaron FOV ni cotas del OV3660: figuran en",
            "  pendientes.",
            f"- **{len(informe['colisiones'])} comprobaciones de colisión**: "
            f"volumen máximo {vol_max:.1f} mm³.",
            "",
            "No se modificaron las cotas del Plan v4: 2 × 230 mm, hombro a",
            "110 mm, huecos a 430/540 mm, DS3225, MG90S, servo de 35 kg·cm,",
            "PCA9685 a 6 V y riel de 8-10 A.",
        ]
    )
    lineas.extend(
        [
            "",
            "## Colisiones",
            "",
            "| Contexto | Detalle | Resultado | Volumen (mm³) |",
            "|---|---|---|---:|",
        ]
    )
    for col in informe["colisiones"]:
        estado = "COLISIÓN" if col["colision"] else "sin interferencia"
        lineas.append(
            f"| {col['contexto']} | {col['detalle']} | {estado} | "
            f"{col['volumen_mm3']:.1f} |"
        )
    lineas.extend(
        [
            "",
            "## Comprobaciones",
            "",
            "| Categoría | Comprobación | Resultado | Detalle |",
            "|---|---|---|---|",
        ]
    )
    for resultado in informe["resultados"]:
        marca = "OK" if resultado["correcto"] else ("FALLA" if resultado["critico"] else "AVISO")
        detalle = resultado["detalle"].replace("|", "/")
        lineas.append(
            f"| {resultado['categoria']} | {resultado['nombre']} | {marca} | {detalle} |"
        )
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta


def main() -> int:
    validador = Validador()
    informe = validador.ejecutar()
    ruta_json = escribir_json(informe)
    ruta_md = escribir_markdown(informe)

    print("=" * 78)
    print("VALIDACIÓN CAD — Robot recogepelotas ESP32-S3")
    print("=" * 78)

    print("\nPoses")
    print("-" * 78)
    for nombre, datos in informe["poses"].items():
        if datos.get("valida"):
            print(
                f"[ OK ] {nombre:14s} q1={datos['q1']:7.2f} q2={datos['q2']:7.2f} "
                f"q3={datos['q3']:7.2f} d={datos['distancia']:.1f} mm "
                f"pelota=({datos['pelota'][0]:.1f}, {datos['pelota'][1]:.1f}, "
                f"{datos['pelota'][2]:.1f})"
            )
        else:
            print(f"[FALLA] {nombre:14s} sin solución (d={datos['distancia']:.1f} mm)")

    print("\nPlegado")
    print("-" * 78)
    for nombre, datos in informe["plegado"].items():
        dims = " x ".join(f"{v:.1f}" for v in datos["dimensiones"])
        deficit = datos.get("deficit", max(0.0, datos["mayor"] - datos["limite"]))
        guardado = datos.get("guardado", True)
        if datos["cumple"]:
            marca = "[ OK ]"
        elif guardado:
            marca = "[FALLA]"
        else:
            marca = "[INFO]"
        print(
            f"{marca} {nombre:24s} {dims} mm "
            f"(mayor {datos['mayor']:.1f} de {datos['limite']:.0f}; "
            f"déficit {deficit:.1f})"
        )

    print("\nCámara")
    print("-" * 78)
    cam = informe["camara"]
    print(
        f"[ OK ] Base de cámara: {cam['base_mm'][0]:.1f} x "
        f"{cam['base_mm'][1]:.1f} x {cam['base_mm'][2]:.1f} mm; pivote "
        f"({cam['pivote_mm'][0]:.1f}, {cam['pivote_mm'][1]:.1f}, "
        f"{cam['pivote_mm'][2]:.1f}) mm"
    )
    print(
        f"[ OK ] Inclinación nominal: {cam['angulo_nominal_deg']:.2f}° hacia "
        f"abajo; altura máxima {cam['altura_max_mm']:.1f} mm"
    )

    print("\nConjunto")
    print("-" * 78)
    conj = informe["conjunto"]
    print(
        f"[ OK ] {conj['modo']} / {conj['pose']}: "
        + " x ".join(f"{v:.1f}" for v in conj["dimensiones_mm"])
        + f" mm; volumen {conj['volumen_mm3']:.0f} mm³"
    )
    for nombre, dims in conj["modulos_mm"].items():
        print(
            f"       {nombre:20s} " + " x ".join(f"{v:.1f}" for v in dims) + " mm"
        )

    print("\nColisiones")
    print("-" * 78)
    for col in informe["colisiones"]:
        marca = "[FALLA]" if col["colision"] else "[ OK ]"
        print(
            f"{marca} {col['contexto']}: {col['detalle']} "
            f"({col['volumen_mm3']:.1f} mm³)"
        )

    fallos = [r for r in informe["resultados"] if r["critico"] and not r["correcto"]]
    avisos = [r for r in informe["resultados"] if not r["critico"] and not r["correcto"]]
    print("\nResumen")
    print("-" * 78)
    print(f"Comprobaciones: {informe['resumen']['total']}")
    print(f"Fallos críticos: {len(fallos)}")
    print(f"Avisos: {len(avisos)}")
    print(f"Pendientes de verificación física: {informe['resumen']['pendientes']}")
    for aviso in avisos:
        print(f"  [AVISO] {aviso['nombre']}: {aviso['detalle']}")
    for pendiente in informe["pendientes"]:
        print(f"  [PENDIENTE] {pendiente['categoria']}: {pendiente['detalle']}")
    print(f"\nJSON: {ruta_json}")
    print(f"Markdown: {ruta_md}")

    if fallos:
        print("\nFallos críticos:")
        for fallo in fallos:
            print(f"  [FALLA] {fallo['categoria']} / {fallo['nombre']}: {fallo['detalle']}")
        return 1
    print("\nValidación CAD completada sin fallos críticos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
