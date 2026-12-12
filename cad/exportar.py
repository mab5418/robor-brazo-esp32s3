# -*- coding: utf-8 -*-
"""Exportación de la etapa 3: STL, STEP, DXF y PDF técnico a escala 1:1.

Genera, a partir de los módulos CAD ya validados:

* ``cad/export/piezas_3d/``: STL y STEP de las piezas impresas.
* ``cad/export/carton_3mm/``: DXF de las placas de trupan de 3,0 mm.
* ``cad/export/conjunto/``: STEP/STL de referencia del ensamblaje.
* ``cad/export/planos/``: PDF técnico multipágina a escala 1:1.
* ``tests/resultados/exportacion_cad.json`` y ``.md``: evidencia.

Reglas de honestidad del repositorio:

* No se añaden cotas nuevas: todo sale de :mod:`cad.params` y de la geometría
  ya validada en la etapa 2.
* Los 10 pendientes de verificación física se conservan y se imprimen en el
  PDF y en el informe.
* Los STL/STEP son geometría de referencia de diseño, no piezas certificadas.

Uso (PowerShell)::

    uv run python cad/exportar.py
    uv run python cad/exportar.py --sin-pdf    # solo STL/STEP/DXF
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import cadquery as cq
from reportlab.pdfgen import canvas as pdfcanvas

try:  # Ejecución como paquete: ``python -m cad.exportar``
    from . import params as P
    from . import brazo as BRAZO_MOD
    from . import camara as CAMARA_MOD
    from . import chasis as CHASIS_MOD
    from . import conjunto as CONJUNTO_MOD
    from . import pinza as PINZA_MOD
    from . import planos
    from .geometria import dimensiones
except ImportError:  # Ejecución directa: ``python cad/exportar.py``
    import params as P
    import brazo as BRAZO_MOD
    import camara as CAMARA_MOD
    import chasis as CHASIS_MOD
    import conjunto as CONJUNTO_MOD
    import pinza as PINZA_MOD
    import planos
    from geometria import dimensiones

RAIZ = Path(__file__).resolve().parent.parent
EXPORTACIONES = RAIZ / "cad" / "export"
DIR_PIEZAS = EXPORTACIONES / "piezas_3d"
DIR_CARTON = EXPORTACIONES / "carton_3mm"
DIR_CONJUNTO = EXPORTACIONES / "conjunto"
DIR_PLANOS = EXPORTACIONES / "planos"
RESULTADOS = RAIZ / "tests" / "resultados"

PDF = DIR_PLANOS / "robot_planos_1a1.pdf"

for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        try:
            _flujo.reconfigure(errors="replace")
        except (ValueError, OSError):  # pragma: no cover
            pass


# ---------------------------------------------------------------------------
# Catálogo de piezas
# ---------------------------------------------------------------------------


@dataclass
class Pieza:
    """Pieza fabricable y sus datos de plano."""

    clave: str
    nombre: str
    proceso: str          # "impresion" o "carton"
    forma: cq.Workplane | cq.Shape | cq.Compound
    material: str
    notas: str = ""
    eje_dxf: str = ""
    cantidad: int = 1
    archivos: list[str] = field(default_factory=list)
    dimensiones_mm: tuple[float, ...] = ()

    @property
    def dims_texto(self) -> str:
        return " x ".join(f"{v:.1f}" for v in self.dimensiones_mm)


def _forma(elemento: cq.Workplane | cq.Shape | cq.Compound) -> cq.Shape:
    return elemento.val() if isinstance(elemento, cq.Workplane) else elemento


def _union(partes: list[cq.Workplane | cq.Shape]) -> cq.Shape:
    """Fusiona sólidos que comparten volumen (pieza imprimible única)."""
    resultado = _forma(partes[0])
    for parte in partes[1:]:
        resultado = resultado.fuse(_forma(parte))
    return resultado.clean()


def _soporte_camara_impreso() -> cq.Shape:
    """Parte fija del soporte de cámara, sin el servo comprado."""
    return _union(
        [
            CAMARA_MOD.base_camara(),
            CAMARA_MOD.labio_bandeja(),
            CAMARA_MOD.pie_bandeja(),
            CAMARA_MOD.mejilla(1.0),
            CAMARA_MOD.mejilla(-1.0),
            CAMARA_MOD.cuna_servo(),
        ]
    )


def catalogo_impresion() -> list[Pieza]:
    """Piezas fabricables por impresión 3D (sin componentes comprados)."""
    material = "PLA/PETG (a confirmar por el fabricante)"
    return [
        Pieza(
            "soporte_motor_izquierdo",
            "Soporte de motor izquierdo",
            "impresion",
            CHASIS_MOD.soporte_motor(1.0),
            material,
            "Cuna del motor TT 48:1. Verificar con el motor real.",
        ),
        Pieza(
            "soporte_motor_derecho",
            "Soporte de motor derecho",
            "impresion",
            CHASIS_MOD.soporte_motor(-1.0),
            material,
            "Cuna del motor TT 48:1. Verificar con el motor real.",
        ),
        Pieza(
            "torre_hombro",
            "Torreta del hombro",
            "impresion",
            CHASIS_MOD.torre_hombro(),
            material,
            "Lleva el eje del hombro a 110 mm. Aloja el giro de torreta.",
        ),
        Pieza(
            "yugo_hombro",
            "Horquilla y collar del hombro",
            "impresion",
            CHASIS_MOD.yugo_hombro(),
            material,
            "Incluye el collar del acople rápido. Apriete pendiente.",
        ),
        Pieza(
            "horquilla_rueda_loca",
            "Horquilla de rueda loca",
            "impresion",
            CHASIS_MOD.horquilla_rueda_loca(),
            material,
            "Rueda loca comercial de 24 mm, no incluida en el STL.",
        ),
        Pieza(
            "soporte_camara",
            "Soporte fijo de cámara",
            "impresion",
            _soporte_camara_impreso(),
            material,
            "Base, labio, pie, mejillas y cuna del SG90. El servo no se imprime.",
        ),
        Pieza(
            "eslabon_hombro_codo",
            "Eslabón hombro-codo",
            "impresion",
            BRAZO_MOD.eslabon(
                P.BRAZO.eslabon_hombro_codo,
                P.BRAZO.radio_eslabon,
                P.BRAZO.espesor_eslabon,
            ),
            material,
            "Longitud 230 mm entre centros. Zona de agarre del servo en el codo.",
        ),
        Pieza(
            "eslabon_codo_muneca",
            "Eslabón codo-muñeca",
            "impresion",
            BRAZO_MOD.eslabon(
                P.BRAZO.eslabon_codo_muneca,
                P.BRAZO.radio_antebrazo,
                P.BRAZO.espesor_antebrazo,
            ),
            material,
            "Longitud 230 mm entre centros.",
        ),
        Pieza(
            "palma_pinza",
            "Palma de la pinza",
            "impresion",
            PINZA_MOD.palma(),
            material,
            "Une la muñeca con las mordazas. Aloja el MG90S.",
        ),
        Pieza(
            "mordazas_pinza",
            "Mordazas de la pinza",
            "impresion",
            PINZA_MOD.mordazas(),
            material,
            "Radio cóncavo para pelota Ø57 mm. Apertura nominal 59 mm.",
        ),
        Pieza(
            "placa_camara",
            "Placa móvil de cámara",
            "impresion",
            CAMARA_MOD.placa_camara(0.0),
            material,
            "Exportada sin inclinación para imprimir plana. Se articula en el pivote.",
        ),
        Pieza(
            "acople_hombro",
            "Brida y eje del acople rápido",
            "impresion",
            BRAZO_MOD.acople_hombro(),
            material,
            "Interfaz desmontable del brazo. Juego radial 0,2 mm pendiente de probar.",
        ),
    ]


def catalogo_carton() -> list[Pieza]:
    """Placas de trupan de 3,0 mm cortadas por DXF."""
    material = "Trupan 3,0 mm"
    return [
        Pieza(
            "placa_base",
            "Placa base",
            "carton",
            CHASIS_MOD.placa_base("carton"),
            material,
            "Ranuras de encastre y paso de paredes.",
            eje_dxf="Z",
        ),
        Pieza(
            "placa_superior",
            "Placa superior",
            "carton",
            CHASIS_MOD.placa_superior("carton"),
            material,
            "Hueco de torreta y paso de cables.",
            eje_dxf="Z",
        ),
        Pieza(
            "pared_lateral_izquierda",
            "Pared lateral izquierda",
            "carton",
            CHASIS_MOD.pared_lateral(1.0, "carton"),
            material,
            "Ventana para la envolvente del motor TT.",
            eje_dxf="Y",
        ),
        Pieza(
            "pared_lateral_derecha",
            "Pared lateral derecha",
            "carton",
            CHASIS_MOD.pared_lateral(-1.0, "carton"),
            material,
            "Ventana para la envolvente del motor TT.",
            eje_dxf="Y",
        ),
        Pieza(
            "pared_delantera",
            "Pared delantera",
            "carton",
            CHASIS_MOD.pared_frontal(1.0, "carton"),
            material,
            "Encastres inferiores y superiores.",
            eje_dxf="X",
        ),
        Pieza(
            "pared_trasera",
            "Pared trasera",
            "carton",
            CHASIS_MOD.pared_frontal(-1.0, "carton"),
            material,
            "Encastres inferiores y superiores.",
            eje_dxf="X",
        ),
        Pieza(
            "bandeja_placa",
            "Bandeja de electrónica (solo placa)",
            "carton",
            CHASIS_MOD.bandeja_placa(),
            material,
            "Sin las envolventes de componentes del modelo de colisiones.",
            eje_dxf="Z",
        ),
    ]


# ---------------------------------------------------------------------------
# Exportación
# ---------------------------------------------------------------------------


@dataclass
class Comprobacion:
    nombre: str
    correcto: bool
    detalle: str
    critico: bool = True

    def como_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "correcto": self.correcto,
            "critico": self.critico,
            "detalle": self.detalle,
        }


def _preparar_directorios() -> None:
    for carpeta in (DIR_PIEZAS, DIR_CARTON, DIR_CONJUNTO, DIR_PLANOS, RESULTADOS):
        carpeta.mkdir(parents=True, exist_ok=True)


def _exportar_stl_step(pieza: Pieza) -> list[Path]:
    base = DIR_PIEZAS / pieza.clave
    rutas = []
    stl = base.with_suffix(".stl")
    step = base.with_suffix(".step")
    cq.exporters.export(
        pieza.forma,
        str(stl),
        tolerance=0.05,
        angularTolerance=0.2,
    )
    cq.exporters.export(pieza.forma, str(step))
    rutas.extend((stl, step))
    pieza.archivos.extend([str(stl.relative_to(RAIZ)), str(step.relative_to(RAIZ))])
    pieza.dimensiones_mm = tuple(round(v, 2) for v in dimensiones(pieza.forma))
    return rutas


def _exportar_dxf(pieza: Pieza) -> Path:
    ruta = DIR_CARTON / f"{pieza.clave}.dxf"
    contornos = planos.contornos_perfil(pieza.forma, pieza.eje_dxf)
    planos.escribir_dxf_perfil(
        ruta,
        contornos,
        f"{pieza.nombre} - TRUPAN 3.0 mm - {pieza.clave}",
        3.0,
    )
    xs = [x for c in contornos for x, _ in c]
    ys = [y for c in contornos for _, y in c]
    pieza.dimensiones_mm = (
        round(max(xs) - min(xs), 2),
        round(max(ys) - min(ys), 2),
        round(P.CHASIS.espesor_placa, 2),
    )
    pieza.archivos.append(str(ruta.relative_to(RAIZ)))
    return ruta


def _exportar_dxf_conjunto(piezas: list[Pieza]) -> Path:
    """Lámina DXF con todas las placas separadas y etiquetadas (1:1)."""
    import ezdxf

    documentos = []
    for pieza in piezas:
        contornos = planos.contornos_perfil(pieza.forma, pieza.eje_dxf)
        xs = [x for c in contornos for x, _ in c]
        ys = [y for c in contornos for _, y in c]
        documentos.append((pieza, contornos, min(xs), max(xs), min(ys), max(ys)))

    # Empaquetado por filas, sin solapar; separación de 12 mm.
    separacion = 12.0
    limite = 560.0
    cursor_x = 0.0
    cursor_y = 0.0
    alto_fila = 0.0
    ubicados = []
    for pieza, contornos, x0, x1, y0, y1 in sorted(
        documentos, key=lambda d: (d[5] - d[4]), reverse=True
    ):
        ancho = x1 - x0
        alto = y1 - y0
        if cursor_x + ancho > limite and cursor_x > 0.0:
            cursor_x = 0.0
            cursor_y += alto_fila + separacion
            alto_fila = 0.0
        dx = cursor_x - x0
        dy = cursor_y - y0
        ubicados.append((pieza, contornos, dx, dy, ancho, alto))
        cursor_x += ancho + separacion
        alto_fila = max(alto_fila, alto)
    ancho_total = max(u[2] + u[4] for u in ubicados) + 20.0
    alto_total = cursor_y + alto_fila + 20.0

    documento = ezdxf.new("R2010", setup=True)
    documento.units = ezdxf.units.MM
    documento.header["$INSUNITS"] = 4
    for nombre_capa, color in (("CORTE", 1), ("GRABADO", 5), ("MARCO", 7)):
        if nombre_capa not in documento.layers:
            documento.layers.add(nombre_capa, color=color)
    msp = documento.modelspace()
    msp.add_lwpolyline(
        [(0.0, 0.0), (ancho_total, 0.0), (ancho_total, alto_total),
         (0.0, alto_total)],
        close=True,
        dxfattribs={"layer": "MARCO"},
    )
    msp.add_text(
        "ROBOT RECOGEPELOTAS - PLACAS DE TRUPAN 3.0 mm - ESCALA 1:1 - mm",
        height=4.0,
        dxfattribs={"layer": "GRABADO"},
    ).set_placement((4.0, alto_total - 8.0))
    for pieza, contornos, dx, dy, ancho, alto in ubicados:
        for contorno in contornos:
            msp.add_lwpolyline(
                [(x + dx, y + dy) for x, y in contorno],
                close=True,
                dxfattribs={"layer": "CORTE"},
            )
        msp.add_text(
            f"{pieza.nombre} ({pieza.clave}) e=3.0",
            height=2.6,
            dxfattribs={"layer": "GRABADO"},
        ).set_placement((dx + 0.0, dy + alto + 2.0))

    ruta = DIR_CARTON / "carton_trupan_3mm_conjunto.dxf"
    documento.saveas(str(ruta))
    return ruta


def exportar_conjuntos() -> list[Path]:
    """STEP/STL de referencia del robot, chasis y brazo desmontado."""
    rutas = []
    ensamblaje = CONJUNTO_MOD.construir_conjunto()
    step_robot = DIR_CONJUNTO / "robot_completo.step"
    ensamblaje.export(str(step_robot), "STEP")
    rutas.append(step_robot)

    stl_robot = DIR_CONJUNTO / "robot_completo.stl"
    cq.exporters.export(
        CONJUNTO_MOD.forma_conjunto(),
        str(stl_robot),
        tolerance=0.1,
        angularTolerance=0.3,
    )
    rutas.append(stl_robot)

    step_chasis = DIR_CONJUNTO / "chasis_carton.step"
    CHASIS_MOD.construir_chasis("carton").export(str(step_chasis), "STEP")
    rutas.append(step_chasis)

    step_brazo = DIR_CONJUNTO / "brazo_modulo.step"
    BRAZO_MOD.brazo_plegado(
        incluir_pinza=True,
        incluir_acople=True,
    ).export(str(step_brazo), "STEP")
    rutas.append(step_brazo)
    return rutas


# ---------------------------------------------------------------------------
# PDF técnico
# ---------------------------------------------------------------------------


def _celda_pieza(
    c: pdfcanvas.Canvas,
    pieza: Pieza,
    x: float,
    y_sup: float,
    ancho: float,
    alto: float,
    indice: int,
) -> None:
    """Dibuja una pieza en una celda con alzado y planta a escala 1:1."""
    planos.parrafo(
        c, x, y_sup, ancho, f"{indice}. {pieza.nombre}", fuente=2.7,
        interlineado=3.6, negrita=True,
    )
    c.setFont("Helvetica", 2.0 * planos.MM)
    c.setFillColor(planos.GRIS)
    c.drawString(
        x * planos.MM,
        (y_sup - 7.0) * planos.MM,
        planos.limpiar(f"{pieza.clave}  |  {pieza.material}"),
    )
    c.drawString(
        x * planos.MM,
        (y_sup - 11.0) * planos.MM,
        planos.limpiar(f"{pieza.dims_texto} mm"),
    )
    c.setFillColor(planos.TINTA)

    candidatas = [
        ("ALZADO (XZ)", planos.proyectar_vista(pieza.forma, "alzado")),
        ("PLANTA (XY)", planos.proyectar_vista(pieza.forma, "planta")),
        ("PERFIL (YZ)", planos.proyectar_vista(pieza.forma, "perfil")),
    ]
    candidatas.sort(key=lambda par: par[1].ancho * par[1].alto, reverse=True)
    elegidas = candidatas[:2]
    margen = 12.0
    max_ancho = ancho - margen - 4.0
    disponible = alto - 18.0
    escala = 1.0
    for _, vista in elegidas:
        if vista.ancho > max_ancho:
            escala = min(escala, max_ancho / vista.ancho)
    suma_altos = elegidas[0][1].alto + elegidas[1][1].alto
    altura_total = suma_altos * escala
    if altura_total + 12.0 > disponible:
        escala = min(escala, (disponible - 12.0) / suma_altos)
        altura_total = suma_altos * escala

    cursor = y_sup - 15.0
    cursor -= max(0.0, (disponible - altura_total - 10.0) / 2.0)

    for etiqueta, vista in elegidas:
        dibujo = planos.dibujar_vista(
            c, vista, x + margen, cursor - vista.alto * escala, escala,
            etiqueta=None, ocultas=False,
        )
        if escala >= 0.999 and vista.ancho > 8.0:
            planos.cota_h(
                c,
                dibujo.x,
                dibujo.x2,
                dibujo.y - 3.0,
                f"{vista.ancho:.1f}",
            )
        c.setFont("Helvetica", 2.1 * planos.MM)
        c.setFillColor(planos.GRIS)
        c.drawString(
            (x + margen) * planos.MM,
            (dibujo.y - 8.5) * planos.MM,
            planos.limpiar(
                f"{etiqueta}  {vista.ancho:.1f} x {vista.alto:.1f}"
            ),
        )
        c.setFillColor(planos.TINTA)
        cursor = dibujo.y - 12.0


def _celda_placa(
    c: pdfcanvas.Canvas,
    pieza: Pieza,
    x: float,
    y_sup: float,
    ancho: float,
    alto: float,
    indice: int,
) -> None:
    """Dibuja el contorno real de corte de una placa de trupan."""
    planos.parrafo(
        c, x, y_sup, ancho, f"{indice}. {pieza.nombre}", fuente=2.7,
        interlineado=3.6, negrita=True,
    )
    c.setFont("Helvetica", 2.0 * planos.MM)
    c.setFillColor(planos.GRIS)
    c.drawString(
        x * planos.MM,
        (y_sup - 7.0) * planos.MM,
        planos.limpiar(f"{pieza.clave}  |  {pieza.material}"),
    )
    c.setFillColor(planos.TINTA)

    contornos = planos.contornos_perfil(pieza.forma, pieza.eje_dxf)
    xs = [v for c_ in contornos for v, _ in c_]
    ys = [v for c_ in contornos for _, v in c_]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    ancho_p, alto_p = x1 - x0, y1 - y0
    c.setFont("Helvetica", 2.0 * planos.MM)
    c.setFillColor(planos.GRIS)
    c.drawString(
        x * planos.MM,
        (y_sup - 11.0) * planos.MM,
        planos.limpiar(
            f"{ancho_p:.1f} x {alto_p:.1f} x {P.CHASIS.espesor_placa:.1f} mm"
        ),
    )
    c.setFillColor(planos.TINTA)
    margen_izq = 12.0
    max_ancho = ancho - margen_izq - 6.0
    max_alto = alto - 22.0
    escala = min(1.0, max_ancho / ancho_p, max_alto / alto_p)
    x_vista = x + margen_izq
    y_vista = y_sup - alto + 8.0
    c.setLineWidth(0.3 * planos.MM)
    c.setStrokeColor(planos.TINTA)
    for contorno in contornos:
        ruta = c.beginPath()
        primero = True
        for px, py in contorno:
            vx = (x_vista + (px - x0) * escala) * planos.MM
            vy = (y_vista + (py - y0) * escala) * planos.MM
            if primero:
                ruta.moveTo(vx, vy)
                primero = False
            else:
                ruta.lineTo(vx, vy)
        c.drawPath(ruta, stroke=1, fill=0)

    if escala >= 0.999:
        planos.cota_h(c, x_vista, x_vista + ancho_p, y_vista - 4.0,
                      f"{ancho_p:.1f}")
        planos.cota_v(c, y_vista, y_vista + alto_p, x_vista - 4.0,
                      f"{alto_p:.1f}")


def _pagina_portada(c: pdfcanvas.Canvas, total: int) -> None:
    area = planos.abrir_lamina(
        c, 420, 297, "PORTADA Y COTAS APROBADAS",
        "Etapa 3 - planos de fabricacion y PDF tecnico", 1, total,
    )
    planos.parrafo(
        c, area.x0, area.y1, 185,
        "Robot recogepelotas ESP32-S3", fuente=6.4, interlineado=8.0,
        negrita=True,
    )
    planos.parrafo(
        c, area.x0, area.y1 - 12.0, 185,
        "Documento de fabricacion de la etapa 3. Reune las piezas impresas "
        "(STL/STEP), las placas de trupan de 3,0 mm (DXF) y las vistas 1:1 "
        "del conjunto. Todas las cotas provienen de cad/params.py y de la "
        "geometria validada en la etapa 2.",
        fuente=2.7, interlineado=4.4,
    )
    planos.parrafo(
        c, area.x0, area.y1 - 34.0, 185,
        "Aviso: este CAD no se ha contrastado con las piezas fisicas. Los 10 "
        "pendientes de verificacion siguen abiertos y se listan en la lamina "
        "10. No se deben imprimir ni cortar piezas definitivas sin revisarlos.",
        fuente=2.6, interlineado=4.2, negrita=True, color=planos.ROJO,
    )
    planos.parrafo(
        c, area.x0, area.y1 - 60.0, 185,
        "Los STL/STEP son geometria de referencia y no incluyen todos los "
        "alojamientos de servo, pasadores y roscas del montaje definitivo.",
        fuente=2.4, interlineado=3.8, negrita=True, color=planos.ROJO,
    )

    filas = [
        ["Pelota", f"Ø{P.PELOTA.diametro:.0f} mm, {P.PELOTA.masa_g:.0f} g"],
        ["Hueco inferior", f"Ø{P.ARCO.hueco_inferior_diametro:.0f} mm a {P.ARCO.altura_centro_inferior:.0f} mm"],
        ["Hueco superior", f"Ø{P.ARCO.hueco_superior_diametro:.0f} mm a {P.ARCO.altura_centro_superior:.0f} mm"],
        ["Brazo", f"{P.BRAZO.eslabon_hombro_codo:.0f} + {P.BRAZO.eslabon_codo_muneca:.0f} mm"],
        ["Eje del hombro", f"{P.BRAZO.altura_eje_hombro:.0f} mm"],
        ["Muñeca-centro pelota", f"{P.BRAZO.distancia_muneca_centro_pelota:.0f} mm"],
        ["Chasis (trupan)", f"{P.CHASIS.largo:.0f} x {P.CHASIS.ancho:.0f} x {P.CHASIS.espesor_placa:.1f} mm"],
        ["Ruedas", f"Ø{P.CHASIS.rueda_diametro:.0f} mm, TT 48:1"],
        ["Guardado", f"cubo {P.PLEGADO.cubo:.0f} mm (chasis sin brazo)"],
    ]
    planos.tabla(
        c, 220, area.y1, [42, 116],
        ["Cota aprobada", "Valor"],
        filas, alto=6.5, fuente=2.3,
        titulo="Plan v4 aprobado (cad/params.py)",
    )

    planos.parrafo(
        c, area.x0, area.y0 + 92, 185,
        "Contenido de la etapa 3", fuente=3.4, interlineado=5.0, negrita=True,
    )
    contenidos = [
        "19 piezas fabricables: 12 impresas (STL + STEP) y 7 placas de trupan de 3,0 mm (DXF).",
        "Ensamblaje completo, chasis y brazo desmontado en STEP; robot completo en STL.",
        "PDF multipagina: vistas del conjunto, chasis, brazo y piezas a escala 1:1.",
        "Cada pieza incluye nombre, proceso, material, dimensiones y notas de fabricacion.",
    ]
    y = area.y0 + 88
    for indice, texto in enumerate(contenidos, start=1):
        y = planos.vineta(c, area.x0, y, 185, indice, texto, fuente=2.5)
        y -= 1.5

    planos.parrafo(
        c, 220, area.y0 + 88, 180,
        "Trazabilidad", fuente=3.4, interlineado=5.0, negrita=True,
    )
    planos.parrafo(
        c, 220, area.y0 + 84, 180,
        "Fuente unica de cotas: cad/params.py. Validacion cinematica y de "
        "colisiones: cad/validar.py (100 comprobaciones, 0 fallos criticos en "
        "la ultima ejecucion). Exportacion y verificacion de archivos: "
        "cad/exportar.py. Evidencia: tests/resultados/.",
        fuente=2.5, interlineado=4.0,
    )
    planos.parrafo(
        c, 220, area.y0 + 58, 180,
        "Regenerar todo (PowerShell): uv run python cad/validar.py; "
        "uv run python cad/exportar.py",
        fuente=2.4, interlineado=4.0, negrita=True,
    )
    planos.parrafo(
        c, area.x0, 62, 185,
        "Comprobacion de escala", fuente=3.0, interlineado=4.4, negrita=True,
    )
    planos.barra_escala(c, area.x0, 52, 50.0)


def _pagina_conjunto_alzado(c: pdfcanvas.Canvas, total: int) -> None:
    area = planos.abrir_lamina(
        c, 594, 420, "CONJUNTO - ALZADO Y PERFIL",
        "Pose TRANSPORTE, chasis de carton, camara en inclinacion nominal", 2, total,
    )
    forma = CONJUNTO_MOD.forma_conjunto()
    alzado = planos.proyectar_vista(forma, "alzado")
    perfil = planos.proyectar_vista(forma, "perfil")

    x_alzado, y_vista = 26.0, 38.0
    d1 = planos.dibujar_vista(c, alzado, x_alzado, y_vista, 1.0,
                              "ALZADO (XZ) - escala 1:1", ocultas=False)
    planos.cota_h(c, d1.x, d1.x2, y_vista - 6.0, f"{alzado.ancho:.1f}")
    planos.cota_v(c, d1.y, d1.y2, x_alzado - 5.0, f"{alzado.alto:.1f}")

    x_perfil = d1.x2 + 32.0
    d2 = planos.dibujar_vista(c, perfil, x_perfil, y_vista, 1.0,
                              "PERFIL (YZ) - escala 1:1", ocultas=False)
    planos.cota_h(c, d2.x, d2.x2, y_vista - 6.0, f"{perfil.ancho:.1f}")
    planos.cota_v(c, d2.y, d2.y2, x_perfil - 5.0, f"{perfil.alto:.1f}")


def _pagina_conjunto_planta(c: pdfcanvas.Canvas, total: int) -> None:
    area = planos.abrir_lamina(
        c, 594, 420, "CONJUNTO - PLANTA E ISOMETRICA",
        "Vista superior 1:1 y perspectiva de referencia", 3, total,
    )
    forma = CONJUNTO_MOD.forma_conjunto()
    planta = planos.proyectar_vista(forma, "planta")
    d1 = planos.dibujar_vista(c, planta, 28.0, 110.0, 1.0,
                              "PLANTA (XY) - escala 1:1", ocultas=False)
    planos.cota_h(c, d1.x, d1.x2, d1.y - 7.0, f"{planta.ancho:.1f}")
    planos.cota_v(c, d1.y, d1.y2, d1.x - 5.0, f"{planta.alto:.1f}")
    planos.parrafo(
        c, 28.0, 96.0, 300,
        "En la planta, +X es el frente del robot y +Y queda hacia abajo en el "
        "dibujo. La inclinacion de camara es 26,64° hacia abajo; el FOV real "
        "del OV3660 esta pendiente de medir.",
        fuente=2.3, interlineado=3.8,
    )

    datos = CONJUNTO_MOD.resumen_conjunto()
    planos.tabla(
        c, 28.0, 375.0, [48, 40, 62],
        ["Modulo", "Dimensiones (mm)", "Observacion"],
        [
            ["Chasis", datos["modulos_mm"]["chasis"], "Se guarda sin brazo"],
            ["Brazo desmontado", datos["modulos_mm"]["brazo_desmontado"], "Modulo separado"],
            ["Soporte de camara", datos["modulos_mm"]["camara"], "Sobre la bandeja"],
            ["Conjunto montado", datos["dimensiones_mm"], f"Pose {datos['pose']}"],
        ],
        alto=6.2, fuente=2.2,
        titulo="Medidas del ensamblaje (estimacion de diseno)",
    )
    planos.parrafo(
        c, 250.0, 375.0, 120,
        "La pose TRANSPORTE es solo una configuracion de dibujo. El guardado "
        "aprobado es el chasis sin brazo (244 x 206 x 132 mm) y el brazo como "
        "modulo separado; el conjunto montado no cabe en el cubo de 250 mm.",
        fuente=2.3, interlineado=3.8,
    )
    planos.parrafo(
        c, 250.0, 350.0, 120,
        f"Pose: q1={datos['q1']:.2f}°, q2={datos['q2']:.2f}°, "
        f"q3={datos['q3']:.2f}°.",
        fuente=2.3, interlineado=3.8,
    )

    iso = planos.proyectar_vista(forma, "iso")
    ancho_disp, alto_disp = 175.0, 255.0
    escala_iso = min(ancho_disp / iso.ancho, alto_disp / iso.alto)
    d2 = planos.dibujar_vista(
        c, iso, 385.0, 55.0, escala_iso,
        "ISOMETRICA - sin escala (referencia)", ocultas=False,
    )
    planos.parrafo(
        c, 380.0, 40.0, 180,
        f"Escala aplicada solo para encajar la perspectiva: {escala_iso:.3f}:1. "
        "No usar esta vista para medir.",
        fuente=2.2, interlineado=3.6,
    )


def _pagina_chasis(c: pdfcanvas.Canvas, total: int) -> None:
    area = planos.abrir_lamina(
        c, 594, 420, "CHASIS DE TRUPAN - VISTAS 1:1",
        "Conjunto del chasis con ruedas, torreta y bandeja", 4, total,
    )
    forma = CHASIS_MOD.forma_chasis("carton")
    alzado = planos.proyectar_vista(forma, "alzado")
    planta = planos.proyectar_vista(forma, "planta")

    d1 = planos.dibujar_vista(c, alzado, 26.0, 240.0, 1.0,
                              "ALZADO (XZ) - escala 1:1", ocultas=False)
    planos.cota_h(c, d1.x, d1.x2, d1.y - 7.0, f"{alzado.ancho:.1f}")
    planos.cota_v(c, d1.y, d1.y2, d1.x - 5.0, f"{alzado.alto:.1f}")

    d2 = planos.dibujar_vista(c, planta, 300.0, 165.0, 1.0,
                              "PLANTA (XY) - escala 1:1", ocultas=False)
    planos.cota_h(c, d2.x, d2.x2, d2.y - 7.0, f"{planta.ancho:.1f}")
    planos.cota_v(c, d2.y, d2.y2, d2.x - 5.0, f"{planta.alto:.1f}")

    datos = P.resumen()
    filas = [
        ["Placas", "7 piezas de trupan 3,0 mm"],
        ["Chasis", f"{P.CHASIS.largo:.0f} x {P.CHASIS.ancho:.0f} mm"],
        ["Via de ruedas", f"{P.CHASIS.via_ruedas:.1f} mm"],
        ["Eje del hombro", f"{P.BRAZO.altura_eje_hombro:.0f} mm"],
        ["Guardado", f"{datos['chasis_largo_total_mm']:.0f} x {datos['chasis_ancho_total_mm']:.0f} x {P.CHASIS.alto_total_sin_brazo:.0f} mm"],
        ["Cubo", f"{P.PLEGADO.cubo:.0f} mm"],
    ]
    planos.tabla(
        c, 26.0, 226.0, [52, 90],
        ["Concepto", "Valor"],
        filas, alto=6.5, fuente=2.2,
        titulo="Datos del chasis aprobado",
    )
    planos.parrafo(
        c, 26.0, 168.0, 244,
        "Las placas se cortan con los DXF de cad/export/carton_3mm/. Los "
        "encastres ya incluyen la holgura de 0,2 mm de params.py. La bandeja "
        "de electronica se exporta solo como placa: las envolventes de los "
        "componentes no forman parte de la pieza.",
        fuente=2.3, interlineado=3.8,
    )
    planos.parrafo(
        c, 26.0, 146.0, 244,
        "Antes de cortar: comprobar el espesor real del trupan con calibre. "
        "El CAD usa 3,0 mm; una variacion cambia el apriete de los encastres.",
        fuente=2.3, interlineado=3.8, negrita=True, color=planos.ROJO,
    )
    planos.parrafo(
        c, 300.0, 148.0, 240,
        "El alzado incluye las ruedas y la rueda loca; la planta muestra los "
        "encastres de las cuatro paredes. Las cotas de la planta son las de "
        "las placas, no las del conjunto con ruedas.",
        fuente=2.3, interlineado=3.8,
    )


def _pagina_brazo(c: pdfcanvas.Canvas, total: int) -> None:
    area = planos.abrir_lamina(
        c, 594, 420, "BRAZO Y PINZA - MODULO PLEGADO 1:1",
        "Modulo desmontable con brida de acople y pinza", 5, total,
    )
    forma = BRAZO_MOD.forma_brazo_plegado(
        incluir_pinza=True,
        incluir_acople=True,
    )
    alzado = planos.proyectar_vista(forma, "alzado")
    perfil = planos.proyectar_vista(forma, "perfil")

    d1 = planos.dibujar_vista(c, alzado, 28.0, 205.0, 1.0,
                              "ALZADO (XZ) - escala 1:1", ocultas=False)
    planos.cota_h(c, d1.x, d1.x2, d1.y - 7.0, f"{alzado.ancho:.1f}")
    planos.cota_v(c, d1.y, d1.y2, d1.x - 5.0, f"{alzado.alto:.1f}")

    d2 = planos.dibujar_vista(c, perfil, 28.0, 25.0, 1.0,
                              "PERFIL (YZ) - escala 1:1", ocultas=False)
    planos.cota_h(c, d2.x, d2.x2, d2.y - 7.0, f"{perfil.ancho:.1f}")
    planos.cota_v(c, d2.y, d2.y2, d2.x - 5.0, f"{perfil.alto:.1f}")

    planos.tabla(
        c, 300.0, 330.0, [54, 44, 62],
        ["Elemento", "Cota", "Nota"],
        [
            ["Eslabon 1", "230 mm", "Hombro-codo"],
            ["Eslabon 2", "230 mm", "Codo-muneca"],
            ["Disco hombro", f"Ø{2 * P.BRAZO.radio_hombro:.0f} mm", "Brida de acople"],
            ["Disco codo", f"Ø{2 * P.BRAZO.radio_codo:.0f} mm", "Pasador"],
            ["Disco muneca", f"Ø{2 * P.BRAZO.radio_muneca:.0f} mm", "Pasador"],
            ["Pinza", f"{P.PINZA.apertura_agarre:.0f} mm", "Agarre nominal"],
        ],
        alto=6.6, fuente=2.2,
        titulo="Cotas del brazo",
    )
    planos.parrafo(
        c, 300.0, 250.0, 240,
        "Servos comprados: hombro 35 kg·cm, codo DS3225, muneca MG996R y "
        "pinza MG90S. No se exportan como piezas: sus envolventes son de "
        "reserva para colisiones.",
        fuente=2.4, interlineado=4.0,
    )
    planos.parrafo(
        c, 300.0, 226.0, 240,
        "El acople rapido (brida Ø36 mm, collar Ø44 mm, eje Ø7,6 mm) es la "
        "interfaz critica. El apriete y el juego de 0,2 mm deben probarse con "
        "las piezas impresas antes de fijar la tolerancia definitiva.",
        fuente=2.4, interlineado=4.0, negrita=True, color=planos.ROJO,
    )


def _pagina_piezas_a(c: pdfcanvas.Canvas, piezas: list[Pieza], total: int) -> None:
    area = planos.abrir_lamina(
        c, 594, 420, "PIEZAS IMPRESAS I - CHASIS, SOPORTES Y CAMARA",
        "Vistas principales a escala 1:1; cotas del modelo", 6, total,
    )
    seleccion = piezas[0:6]
    columnas, filas = 3, 2
    ancho_celda = area.ancho / columnas
    alto_celda = area.alto / filas
    for indice, pieza in enumerate(seleccion):
        col = indice % columnas
        fila = indice // columnas
        x = area.x0 + col * ancho_celda
        y_sup = area.y1 - fila * alto_celda
        _celda_pieza(c, pieza, x, y_sup, ancho_celda - 6.0, alto_celda, indice + 1)


def _pagina_piezas_b(c: pdfcanvas.Canvas, piezas: list[Pieza], total: int) -> None:
    area = planos.abrir_lamina(
        c, 594, 420, "PIEZAS IMPRESAS II - BRAZO, PINZA Y ACOPLE",
        "Vistas principales a escala 1:1; cotas del modelo", 7, total,
    )
    seleccion = piezas[6:12]
    columnas, filas = 2, 3
    ancho_celda = area.ancho / columnas
    alto_celda = area.alto / filas
    for indice, pieza in enumerate(seleccion):
        col = indice % columnas
        fila = indice // columnas
        x = area.x0 + col * ancho_celda
        y_sup = area.y1 - fila * alto_celda
        _celda_pieza(c, pieza, x, y_sup, ancho_celda - 8.0, alto_celda, indice + 1)


def _pagina_carton_a(c: pdfcanvas.Canvas, piezas: list[Pieza], total: int) -> None:
    area = planos.abrir_lamina(
        c, 594, 420, "TRUPAN 3,0 mm - PLACAS BASE Y LATERALES",
        "Contornos reales de corte a escala 1:1", 8, total,
    )
    seleccion = [piezas[0], piezas[1], piezas[2], piezas[3]]
    columnas, filas = 2, 2
    ancho_celda = area.ancho / columnas
    alto_celda = area.alto / filas
    for indice, pieza in enumerate(seleccion):
        col = indice % columnas
        fila = indice // columnas
        x = area.x0 + col * ancho_celda
        y_sup = area.y1 - fila * alto_celda
        _celda_placa(c, pieza, x, y_sup, ancho_celda - 8.0, alto_celda, indice + 1)


def _pagina_carton_b(c: pdfcanvas.Canvas, piezas: list[Pieza], total: int) -> None:
    area = planos.abrir_lamina(
        c, 594, 420, "TRUPAN 3,0 mm - BANDEJA Y PAREDES",
        "Contornos reales de corte a escala 1:1", 9, total,
    )
    seleccion = [piezas[6], piezas[4], piezas[5]]
    for indice, pieza in enumerate(seleccion):
        _celda_placa(
            c, pieza,
            area.x0 + indice * (area.ancho / 3.0),
            area.y1,
            area.ancho / 3.0 - 6.0,
            area.alto * 0.55,
            indice + 1,
        )
    planos.parrafo(
        c, area.x0, area.y0 + 160, 190,
        "Notas de corte", fuente=3.2, interlineado=4.8, negrita=True,
    )
    notas = [
        "Material: trupan de 3,0 mm (P.CHASIS.espesor_placa). Medir el espesor real antes de cortar.",
        "Los DXF incluyen la holgura de encastre de 0,2 mm definida en params.py.",
        "La bandeja se corta solo como placa: no incluye las cajas de los componentes electrónicos.",
        "Los contornos son polilíneas cerradas; el laser o CNC debe seguir la capa CORTE del DXF.",
        "La bandeja no lleva taladros para el soporte de cámara: usar la base como plantilla (pendiente 6).",
    ]
    y = area.y0 + 156
    for indice, texto in enumerate(notas, start=1):
        y = planos.vineta(c, area.x0, y, 190, indice, texto, fuente=2.5)
        y -= 1.2

    filas = [
        [pieza.nombre, "1", f"{pieza.dimensiones_mm[0]:.1f} x {pieza.dimensiones_mm[1]:.1f}"]
        for pieza in piezas
    ]
    planos.tabla(
        c, 215, 150, [78, 12, 60],
        ["Placa", "Cant.", "Dimensiones (mm)"],
        filas, alto=6.0, fuente=2.1,
        titulo="Lista de corte (trupan 3,0 mm)",
    )


def _pagina_notas(c: pdfcanvas.Canvas, pendientes: list[str], total: int) -> None:
    area = planos.abrir_lamina(
        c, 420, 297, "FABRICACION, MONTAJE Y PENDIENTES",
        "Leer antes de imprimir, cortar o montar", 10, total,
    )
    planos.parrafo(
        c, area.x0, area.y1, 190,
        "1. Orden de fabricacion", fuente=3.3, interlineado=4.8, negrita=True,
    )
    orden = [
        "Imprimir este PDF al 100%, sin ajustar a la pagina, para conservar la escala 1:1.",
        "Cortar las 7 placas de trupan con los DXF de carton_3mm.",
        "Imprimir las 12 piezas de piezas_3d y comprobar tolerancias de encaje.",
        "Montar el chasis, motores, ruedas y bandeja; verificar el giro libre.",
        "Montar la torreta y el yugo; probar el acople rapido del brazo.",
        "Montar el soporte de camara y el SG90; calibrar la inclinacion en banco.",
        "Montar el brazo, la pinza y los servos; ajustar topes y recorridos.",
    ]
    y = area.y1 - 4
    for indice, texto in enumerate(orden, start=1):
        y = planos.vineta(c, area.x0, y, 190, indice, texto, fuente=2.5)
        y -= 1.0

    planos.parrafo(
        c, area.x0, y - 4, 190,
        "2. Archivos generados", fuente=3.3, interlineado=4.8, negrita=True,
    )
    archivos = [
        "piezas_3d/: 12 piezas en STL y STEP.",
        "carton_3mm/: 7 DXF por pieza y una lamina conjunta.",
        "conjunto/: STEP del robot, chasis y brazo; STL del robot completo.",
        "planos/: este PDF de 10 laminas.",
    ]
    y = y - 8
    for indice, texto in enumerate(archivos, start=1):
        y = planos.vineta(c, area.x0, y, 190, indice, texto, fuente=2.5)
        y -= 0.8

    planos.parrafo(
        c, area.x0, y - 4, 190,
        "3. Regenerar y verificar", fuente=3.3, interlineado=4.8, negrita=True,
    )
    planos.parrafo(
        c, area.x0, y - 8, 190,
        "uv run python cad/validar.py",
        fuente=2.4, interlineado=4.0,
    )
    planos.parrafo(
        c, area.x0, y - 12, 190,
        "uv run python cad/exportar.py",
        fuente=2.4, interlineado=4.0,
    )
    planos.parrafo(
        c, area.x0, y - 16, 190,
        "uv run python setup_check.py",
        fuente=2.4, interlineado=4.0,
    )

    planos.parrafo(
        c, 215, area.y1, 190,
        "4. Pendientes de verificacion fisica", fuente=3.3, interlineado=4.8,
        negrita=True, color=planos.ROJO,
    )
    y_pend = area.y1 - 6
    for indice, texto in enumerate(pendientes, start=1):
        y_pend = planos.vineta(
            c, 215, y_pend, 190, indice, texto, fuente=2.35, interlineado=3.5
        )
        y_pend -= 1.0

    planos.parrafo(
        c, area.x0, 152, 190,
        "5. Resumen de archivos", fuente=3.3, interlineado=4.8, negrita=True,
    )
    planos.tabla(
        c, area.x0, 148, [42, 30, 118],
        ["Formato", "Cantidad", "Uso"],
        [
            ["STL", "12", "Impresion 3D"],
            ["STEP", "12 + 3", "Edicion CAD y conjuntos"],
            ["DXF", "7 + 1", "Corte de trupan 3,0 mm"],
            ["PDF", "1 (10 laminas)", "Planos 1:1 y montaje"],
        ],
        alto=6.0, fuente=2.2,
    )

    planos.parrafo(
        c, 215, 152, 190,
        "6. Checklist de recepcion", fuente=3.3, interlineado=4.8,
        negrita=True,
    )
    control = [
        "Medir el espesor real de las placas y anotarlo en docs/pruebas.md.",
        "Comprobar que las 7 placas encajan sin forzar y que la torreta gira.",
        "Verificar el apriete del acople y el juego radial de 0,2 mm.",
        "Medir el FOV y la posicion de la lente del OV3660 antes de fijar la camara.",
        "Registrar cada medicion y cada fallo en tests/resultados/.",
    ]
    y_control = 148
    for indice, texto in enumerate(control, start=1):
        y_control = planos.vineta(
            c, 215, y_control, 190, indice, texto, fuente=2.35, interlineado=3.5
        )
        y_control -= 1.2

    planos.parrafo(
        c, area.x0, 96, 190,
        "7. Notas de impresion", fuente=3.3, interlineado=4.8, negrita=True,
    )
    impresion = [
        "Los STL estan en milimetros: no escalar al importarlos en el laminador.",
        "Orientar las piezas con la cara plana sobre la cama; el soporte de camara puede requerir soportes bajo el labio.",
        "La tolerancia de impresion declarada es 0,25 mm (CHASIS.tolerancia_impresion); ajustar segun la maquina.",
        "Los STL son geometria de referencia: no incluyen todos los alojamientos de servo, pasadores ni roscas; completar el detalle antes de imprimir.",
        "Verificar el encaje de pasadores y del acople antes de imprimir el juego completo.",
    ]
    y_imp = 92
    for indice, texto in enumerate(impresion, start=1):
        y_imp = planos.vineta(
            c, area.x0, y_imp, 190, indice, texto, fuente=2.35, interlineado=3.5
        )
        y_imp -= 1.0

    planos.parrafo(
        c, area.x0, area.y0 + 3, 393,
        "Los STL y STEP son geometria de referencia de diseno. No sustituyen "
        "la verificacion dimensional con las piezas reales ni certifican el "
        "conjunto. Este documento no se ha probado con hardware.",
        fuente=2.3, interlineado=3.6, negrita=True, color=planos.ROJO,
    )


def generar_pdf(impresas: list[Pieza], carton: list[Pieza]) -> Path:
    """Compone el PDF técnico de 10 láminas."""
    TOTAL = 10
    DIR_PLANOS.mkdir(parents=True, exist_ok=True)
    c = pdfcanvas.Canvas(str(PDF), pagesize=(420 * planos.MM, 297 * planos.MM))
    c.setTitle("Robot recogepelotas ESP32-S3 - Planos etapa 3")
    c.setAuthor("Proyecto robot-esp32s3")
    c.setSubject("Planos 1:1, piezas impresas, trupan y ensamblaje")

    _pagina_portada(c, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_conjunto_alzado(c, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_conjunto_planta(c, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_chasis(c, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_brazo(c, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_piezas_a(c, impresas, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_piezas_b(c, impresas, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_carton_a(c, carton, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_carton_b(c, carton, TOTAL)
    planos.cerrar_lamina(c)
    _pagina_notas(c, list(CAMARA_MOD.PENDIENTES) + list(CONJUNTO_MOD.PENDIENTES[7:]), TOTAL)
    planos.cerrar_lamina(c)
    c.save()
    return PDF


# ---------------------------------------------------------------------------
# Verificación
# ---------------------------------------------------------------------------


def _verificar_stl(ruta: Path) -> tuple[bool, str]:
    datos = ruta.read_bytes()
    if len(datos) < 84:
        return False, f"{len(datos)} bytes; demasiado pequeno"
    if datos[:5].lower() == b"solid" and b"facet" in datos[:2000].lower():
        return True, f"STL ASCII, {len(datos)} bytes"
    triangulos = int.from_bytes(datos[80:84], "little")
    esperado = 84 + 50 * triangulos
    if len(datos) == esperado and triangulos > 0:
        return True, f"STL binario, {triangulos} triangulos, {len(datos)} bytes"
    return False, f"tamano {len(datos)} no coincide con {triangulos} triangulos"


def _verificar_step(ruta: Path) -> tuple[bool, str]:
    with ruta.open("rb") as flujo:
        cabecera = flujo.read(40)
    correcto = b"ISO-10303-21" in cabecera
    return correcto, f"{'cabecera STEP valida' if correcto else 'cabecera STEP ausente'}; {ruta.stat().st_size} bytes"


def _verificar_dxf(ruta: Path) -> tuple[bool, str]:
    import ezdxf

    try:
        documento = ezdxf.readfile(str(ruta))
        entidades = len(documento.modelspace())
        return entidades > 0, f"{entidades} entidades, {ruta.stat().st_size} bytes"
    except Exception as error:  # pragma: no cover - depende de ezdxf
        return False, f"no se pudo leer: {error}"


def _verificar_pdf(ruta: Path, paginas: int) -> tuple[bool, str]:
    datos = ruta.read_bytes()
    detectadas = datos.count(b"/Type /Page") - datos.count(b"/Type /Pages")
    correcto = (
        datos.startswith(b"%PDF")
        and b"%%EOF" in datos[-2048:]
        and detectadas == paginas
    )
    return correcto, f"{detectadas} laminas detectadas de {paginas}; {len(datos)} bytes"


def _verificar_archivos(
    impresas: list[Pieza],
    carton: list[Pieza],
    conjuntos: list[Path],
    dxf_conjunto: Path,
) -> list[Comprobacion]:
    comprobaciones: list[Comprobacion] = []
    for pieza in impresas:
        for sufijo, verificador in ((".stl", _verificar_stl), (".step", _verificar_step)):
            ruta = DIR_PIEZAS / f"{pieza.clave}{sufijo}"
            if not ruta.exists():
                comprobaciones.append(
                    Comprobacion(f"{pieza.clave}{sufijo}", False, "no existe")
                )
                continue
            correcto, detalle = verificador(ruta)
            comprobaciones.append(
                Comprobacion(f"Pieza {pieza.clave}{sufijo}", correcto, detalle)
            )
    for pieza in carton:
        ruta = DIR_CARTON / f"{pieza.clave}.dxf"
        if not ruta.exists():
            comprobaciones.append(
                Comprobacion(f"{pieza.clave}.dxf", False, "no existe")
            )
            continue
        correcto, detalle = _verificar_dxf(ruta)
        comprobaciones.append(
            Comprobacion(f"Placa {pieza.clave}.dxf", correcto, detalle)
        )

    correcto, detalle = _verificar_dxf(dxf_conjunto)
    comprobaciones.append(
        Comprobacion("Lamina DXF conjunta", correcto, detalle)
    )
    for ruta in conjuntos:
        if ruta.suffix.lower() == ".step":
            correcto, detalle = _verificar_step(ruta)
        else:
            correcto, detalle = _verificar_stl(ruta)
        comprobaciones.append(
            Comprobacion(f"Conjunto {ruta.name}", correcto, detalle)
        )
    if PDF.exists():
        correcto, detalle = _verificar_pdf(PDF, 10)
    else:
        correcto, detalle = False, "no existe"
    comprobaciones.append(Comprobacion("PDF tecnico 1:1", correcto, detalle))
    return comprobaciones


# ---------------------------------------------------------------------------
# Informes
# ---------------------------------------------------------------------------


def _escribir_informes(
    impresas: list[Pieza],
    carton: list[Pieza],
    conjuntos: list[Path],
    dxf_conjunto: Path,
    comprobaciones: list[Comprobacion],
) -> dict:
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    archivos = []
    for pieza in impresas:
        for sufijo in (".stl", ".step"):
            ruta = DIR_PIEZAS / f"{pieza.clave}{sufijo}"
            if ruta.exists():
                archivos.append(
                    {
                        "clave": pieza.clave,
                        "nombre": pieza.nombre,
                        "proceso": pieza.proceso,
                        "formato": sufijo.lstrip(".").upper(),
                        "ruta": str(ruta.relative_to(RAIZ)),
                        "bytes": ruta.stat().st_size,
                        "dimensiones_mm": list(pieza.dimensiones_mm),
                        "material": pieza.material,
                        "notas": pieza.notas,
                    }
                )
    for pieza in carton:
        ruta = DIR_CARTON / f"{pieza.clave}.dxf"
        if ruta.exists():
            archivos.append(
                {
                    "clave": pieza.clave,
                    "nombre": pieza.nombre,
                    "proceso": pieza.proceso,
                    "formato": "DXF",
                    "ruta": str(ruta.relative_to(RAIZ)),
                    "bytes": ruta.stat().st_size,
                    "dimensiones_mm": list(pieza.dimensiones_mm),
                    "material": pieza.material,
                    "notas": pieza.notas,
                }
            )
    for ruta in (*conjuntos, dxf_conjunto, PDF):
        if ruta.exists():
            archivos.append(
                {
                    "clave": ruta.stem,
                    "nombre": ruta.name,
                    "proceso": "conjunto",
                    "formato": ruta.suffix.lstrip(".").upper(),
                    "ruta": str(ruta.relative_to(RAIZ)),
                    "bytes": ruta.stat().st_size,
                    "dimensiones_mm": [],
                    "material": "",
                    "notas": "Archivo de referencia del ensamblaje",
                }
            )

    fallos = [c for c in comprobaciones if c.critico and not c.correcto]
    pendientes = list(CAMARA_MOD.PENDIENTES) + list(CONJUNTO_MOD.PENDIENTES[7:])
    informe = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "resumen": {
            "piezas_impresas": len(impresas),
            "piezas_carton": len(carton),
            "archivos": len(archivos),
            "comprobaciones": len(comprobaciones),
            "fallos_criticos": len(fallos),
            "pdf_laminas": 10,
            "pendientes": len(pendientes),
            "listo": not fallos,
        },
        "archivos": archivos,
        "comprobaciones": [c.como_dict() for c in comprobaciones],
        "pendientes": pendientes,
    }
    ruta_json = RESULTADOS / "exportacion_cad.json"
    ruta_json.write_text(
        json.dumps(informe, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    lineas = [
        "# Exportación CAD — Etapa 3",
        "",
        f"Fecha: {informe['fecha']}",
        "",
        "## Resumen",
        "",
        f"- Piezas impresas (STL + STEP): **{len(impresas)}**",
        f"- Placas de trupan 3,0 mm (DXF): **{len(carton)}**",
        f"- Archivos generados: **{len(archivos)}**",
        f"- Comprobaciones: **{len(comprobaciones)}**",
        f"- Fallos críticos: **{len(fallos)}**",
        f"- Láminas del PDF: **10**",
        f"- Pendientes físicos conservados: **{len(pendientes)}**",
        f"- Estado: **{'LISTO' if not fallos else 'REVISAR'}**",
        "",
        "## Archivos",
        "",
        "| Proceso | Pieza | Formato | Archivo | Bytes | Dimensiones (mm) |",
        "|---|---|---|---|---:|---|",
    ]
    for archivo in archivos:
        dims = " x ".join(f"{v:.1f}" for v in archivo["dimensiones_mm"]) or "-"
        lineas.append(
            f"| {archivo['proceso']} | {archivo['nombre']} | "
            f"{archivo['formato']} | `{archivo['ruta']}` | "
            f"{archivo['bytes']} | {dims} |"
        )
    lineas.extend(
        [
            "",
            "## Comprobaciones",
            "",
            "| Comprobación | Resultado | Detalle |",
            "|---|---|---|",
        ]
    )
    for comprobacion in comprobaciones:
        estado = "OK" if comprobacion.correcto else "FALLA"
        lineas.append(
            f"| {comprobacion.nombre} | {estado} | {comprobacion.detalle} |"
        )
    lineas.extend(
        [
            "",
            "## Pendientes de verificación física",
            "",
            "Se conservan los pendientes de la etapa 2; no se ha inventado "
            "ninguna medida para cerrarlos.",
            "",
            "| # | Detalle |",
            "|---:|---|",
        ]
    )
    for indice, pendiente in enumerate(pendientes, start=1):
        lineas.append(f"| {indice} | {pendiente.replace('|', '/')} |")
    lineas.extend(
        [
            "",
            "## Honestidad técnica",
            "",
            "Los STL y STEP son geometría de referencia derivada de "
            "`cad/params.py`. No se han probado con hardware ni certifican "
            "tolerancias reales. No incluyen todos los alojamientos de servo, "
            "pasadores y roscas del montaje definitivo. El PDF se dibuja a "
            "escala 1:1 en las vistas ortográficas; la isométrica se ajusta y "
            "se rotula sin escala.",
            "",
        ]
    )
    (RESULTADOS / "exportacion_cad.md").write_text(
        "\n".join(lineas), encoding="utf-8"
    )
    return informe


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Exporta STL/STEP/DXF y el PDF técnico de la etapa 3."
    )
    parser.add_argument(
        "--sin-pdf",
        action="store_true",
        help="omite el PDF (solo STL/STEP/DXF)",
    )
    args = parser.parse_args(argv)

    _preparar_directorios()
    impresas = catalogo_impresion()
    carton = catalogo_carton()

    print("=" * 78)
    print("EXPORTACIÓN CAD — ETAPA 3")
    print("=" * 78)

    print("\nPiezas impresas (STL + STEP)")
    print("-" * 78)
    for pieza in impresas:
        _exportar_stl_step(pieza)
        print(
            f"[ OK ] {pieza.clave:30s} {pieza.dims_texto:22s} mm  "
            f"{len(pieza.archivos)} archivos"
        )

    print("\nPlacas de trupan 3,0 mm (DXF)")
    print("-" * 78)
    for pieza in carton:
        _exportar_dxf(pieza)
        print(
            f"[ OK ] {pieza.clave:30s} {pieza.dims_texto:22s} mm  "
            f"{len(pieza.archivos)} archivo"
        )
    dxf_conjunto = _exportar_dxf_conjunto(carton)
    print(f"[ OK ] {'carton_trupan_3mm_conjunto':30s} {'':22s}     DXF conjunto")

    print("\nConjuntos de referencia")
    print("-" * 78)
    conjuntos = exportar_conjuntos()
    for ruta in conjuntos:
        print(f"[ OK ] {ruta.relative_to(RAIZ)}  ({ruta.stat().st_size} bytes)")

    if not args.sin_pdf:
        print("\nPDF técnico")
        print("-" * 78)
        archivo_pdf = generar_pdf(impresas, carton)
        print(f"[ OK ] {archivo_pdf.relative_to(RAIZ)}  "
              f"({archivo_pdf.stat().st_size} bytes, 10 láminas)")
    else:
        print("\n[INFO] PDF omitido por --sin-pdf")

    comprobaciones = _verificar_archivos(
        impresas, carton, conjuntos, dxf_conjunto
    )
    informe = _escribir_informes(
        impresas, carton, conjuntos, dxf_conjunto, comprobaciones
    )

    fallos = [c for c in comprobaciones if c.critico and not c.correcto]
    print("\nVerificación")
    print("-" * 78)
    for comprobacion in comprobaciones:
        if not comprobacion.correcto:
            print(f"[FALLA] {comprobacion.nombre}: {comprobacion.detalle}")
    print(f"Comprobaciones: {len(comprobaciones)}")
    print(f"Fallos críticos: {len(fallos)}")
    print(f"Archivos: {informe['resumen']['archivos']}")
    print(f"Pendientes físicos: {informe['resumen']['pendientes']}")

    print("\nJSON: tests/resultados/exportacion_cad.json")
    print("MD:   tests/resultados/exportacion_cad.md")
    return 0 if not fallos else 1


if __name__ == "__main__":
    sys.exit(main())
