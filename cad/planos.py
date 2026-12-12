# -*- coding: utf-8 -*-
"""Primitivas para los planos de la etapa 3.

Dos responsabilidades:

* **Proyección 2D** de sólidos de CadQuery con eliminación de líneas ocultas
  (``HLRBRep_Algo`` de OpenCascade). Devuelve polilíneas en milímetros de
  modelo, sin escalar, para que el PDF pueda dibujarse a escala 1:1.
* **Dibujo técnico** sobre ``reportlab``: láminas con cajetín, vistas,
  cotas, tablas y texto. Todas las funciones de dibujo reciben milímetros y
  los convierten a puntos PDF.

No contiene cotas del proyecto: los valores llegan desde los módulos CAD y
desde :mod:`cad.params`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import hypot
from pathlib import Path

import cadquery as cq
from OCP.BRepLib import BRepLib
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas as pdfcanvas

MM = 72.0 / 25.4

#: Deflexión de discretización de curvas (mm). Suficiente para láser/plotter.
DEFLEXION = 0.12

TINTA = colors.Color(0.09, 0.09, 0.09)
GRIS = colors.Color(0.45, 0.45, 0.45)
GRIS_CLARO = colors.Color(0.80, 0.80, 0.80)
AZUL = colors.Color(0.10, 0.30, 0.55)
ROJO = colors.Color(0.65, 0.12, 0.10)
VERDE = colors.Color(0.12, 0.45, 0.25)
FONDO_CABECERA = colors.Color(0.93, 0.95, 0.97)


# ---------------------------------------------------------------------------
# Proyección 2D
# ---------------------------------------------------------------------------


@dataclass
class Vista:
    """Aristas proyectadas y su caja envolvente en milímetros de modelo."""

    visibles: list[list[tuple[float, float]]] = field(default_factory=list)
    ocultas: list[list[tuple[float, float]]] = field(default_factory=list)
    xmin: float = 0.0
    xmax: float = 0.0
    ymin: float = 0.0
    ymax: float = 0.0

    @property
    def ancho(self) -> float:
        return self.xmax - self.xmin

    @property
    def alto(self) -> float:
        return self.ymax - self.ymin


def _muestrear(
    arista: cq.Edge,
    deflexion: float,
    tridimensional: bool = False,
) -> list[tuple[float, ...]]:
    """Convierte una arista en una polilínea de 2 o 3 coordenadas."""
    curva = arista._geomAdaptor()
    inicio = curva.FirstParameter()
    fin = curva.LastParameter()
    puntos = GCPnts_QuasiUniformDeflection(curva, deflexion, inicio, fin)
    if not puntos.IsDone() or puntos.NbPoints() < 2:
        return []
    if tridimensional:
        return [
            (puntos.Value(i + 1).X(), puntos.Value(i + 1).Y(), puntos.Value(i + 1).Z())
            for i in range(puntos.NbPoints())
        ]
    return [
        (puntos.Value(i + 1).X(), puntos.Value(i + 1).Y())
        for i in range(puntos.NbPoints())
    ]


def _aristas(compuesto, deflexion: float) -> list[list[tuple[float, float]]]:
    BRepLib.BuildCurves3d_s(compuesto, 1e-6)
    lineas = []
    for arista in cq.Shape.cast(compuesto).Edges():
        puntos = _muestrear(arista, deflexion)
        if len(puntos) >= 2:
            lineas.append(puntos)
    return lineas


def proyectar(
    forma: cq.Workplane | cq.Shape | cq.Compound,
    direccion: tuple[float, float, float],
    x_direccion: tuple[float, float, float],
    deflexion: float = DEFLEXION,
) -> Vista:
    """Proyecta ``forma`` y devuelve visibles y ocultas en 2D (mm).

    ``direccion`` es la normal del plano de proyección y ``x_direccion`` el
    eje horizontal del dibujo. El eje vertical resulta de ``N x X``.
    """
    solido = forma.val() if isinstance(forma, cq.Workplane) else forma
    hlr = HLRBRep_Algo()
    hlr.Add(solido.wrapped)
    sistema = gp_Ax2(
        gp_Pnt(0.0, 0.0, 0.0),
        gp_Dir(*direccion),
        gp_Dir(*x_direccion),
    )
    hlr.Projector(HLRAlgo_Projector(sistema))
    hlr.Update()
    hlr.Hide()
    formas = HLRBRep_HLRToShape(hlr)

    visibles: list[list[tuple[float, float]]] = []
    for nombre in ("VCompound", "Rg1LineVCompound", "OutLineVCompound"):
        compuesto = getattr(formas, nombre)()
        if not compuesto.IsNull():
            visibles.extend(_aristas(compuesto, deflexion))

    ocultas: list[list[tuple[float, float]]] = []
    for nombre in ("HCompound", "OutLineHCompound"):
        compuesto = getattr(formas, nombre)()
        if not compuesto.IsNull():
            ocultas.extend(_aristas(compuesto, deflexion))

    todos = visibles + ocultas
    if not todos:
        return Vista()
    xs = [x for linea in todos for x, _ in linea]
    ys = [y for linea in todos for _, y in linea]
    return Vista(
        visibles=visibles,
        ocultas=ocultas,
        xmin=min(xs),
        xmax=max(xs),
        ymin=min(ys),
        ymax=max(ys),
    )


#: Vistas normalizadas del proyecto: ``(dirección, X del dibujo)``.
VISTAS = {
    "alzado": ((0.0, -1.0, 0.0), (1.0, 0.0, 0.0)),      # X horizontal, Z vertical
    "planta": ((0.0, 0.0, -1.0), (1.0, 0.0, 0.0)),      # X horizontal, Y hacia abajo
    "perfil": ((-1.0, 0.0, 0.0), (0.0, -1.0, 0.0)),     # Y horizontal, Z vertical
    "iso": ((1.0, -1.0, 1.0), (1.0, 1.0, 0.0)),
}


def proyectar_vista(
    forma: cq.Workplane | cq.Shape | cq.Compound,
    nombre: str,
) -> Vista:
    direccion, x_direccion = VISTAS[nombre]
    return proyectar(forma, direccion, x_direccion)


# ---------------------------------------------------------------------------
# Utilidades de texto
# ---------------------------------------------------------------------------


def limpiar(texto: str) -> str:
    """Sustituye caracteres fuera de WinAnsi por equivalentes imprimibles."""
    reemplazos = {
        "\u2192": "->",
        "\u2248": "~",
        "\u2264": "<=",
        "\u2265": ">=",
        "\u2212": "-",
        "\u2014": "-",
        "\u2013": "-",
        "\u2026": "...",
        "\u00a0": " ",
    }
    for origen, destino in reemplazos.items():
        texto = texto.replace(origen, destino)
    return texto


# ---------------------------------------------------------------------------
# Láminas y cajetín
# ---------------------------------------------------------------------------


@dataclass
class Area:
    """Zona útil de dibujo de una lámina, en milímetros."""

    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def ancho(self) -> float:
        return self.x1 - self.x0

    @property
    def alto(self) -> float:
        return self.y1 - self.y0


def abrir_lamina(
    c: pdfcanvas.Canvas,
    ancho: float,
    alto: float,
    titulo: str,
    subtitulo: str,
    numero: int,
    total: int,
    escala: str = "1:1",
) -> Area:
    """Configura una página nueva y dibuja borde y cabecera.

    ``ancho`` y ``alto`` en milímetros. La cabecera ocupa 26 mm; el pie, 12 mm.
    """
    c.setPageSize((ancho * MM, alto * MM))
    c.setLineWidth(0.45 * MM)
    c.setStrokeColor(TINTA)
    c.setFillColor(TINTA)
    c.rect(8 * MM, 8 * MM, (ancho - 16) * MM, (alto - 16) * MM, stroke=1, fill=0)

    # Cabecera.
    alto_cab = 26.0
    y_cab = alto - 8.0 - alto_cab
    c.setFillColor(FONDO_CABECERA)
    c.rect(8 * MM, y_cab * MM, (ancho - 16) * MM, alto_cab * MM, stroke=0, fill=1)
    c.setFillColor(TINTA)
    c.setLineWidth(0.4 * MM)
    c.line(8 * MM, y_cab * MM, (ancho - 8) * MM, y_cab * MM)

    # Bloque izquierdo: proyecto.
    c.setFont("Helvetica-Bold", 4.0 * MM)
    c.drawString(12 * MM, (y_cab + 14.5) * MM, limpiar("ROBOT RECOGEPELOTAS ESP32-S3"))
    c.setFont("Helvetica", 2.4 * MM)
    c.drawString(12 * MM, (y_cab + 9.5) * MM, limpiar("Brazo de 2 x 230 mm - camara OV3660 - traccion diferencial"))
    c.drawString(12 * MM, (y_cab + 5.5) * MM, limpiar("Diseno parametrico: cad/params.py (Plan v4 aprobado)"))

    # Bloque central: titulo de la lamina.
    x_cen = ancho / 2.0
    c.setFont("Helvetica-Bold", 4.4 * MM)
    c.drawCentredString(x_cen * MM, (y_cab + 14.0) * MM, limpiar(titulo))
    c.setFont("Helvetica", 2.5 * MM)
    c.drawCentredString(x_cen * MM, (y_cab + 8.0) * MM, limpiar(subtitulo))

    # Bloque derecho: escala y numero.
    c.setFont("Helvetica-Bold", 3.0 * MM)
    c.drawRightString((ancho - 12) * MM, (y_cab + 16.0) * MM, limpiar(escala))
    c.setFont("Helvetica", 3.0 * MM)
    c.drawRightString((ancho - 12) * MM, (y_cab + 10.5) * MM, f"LAMINA {numero:02d}/{total:02d}")
    c.setFont("Helvetica", 2.2 * MM)
    c.drawRightString((ancho - 12) * MM, (y_cab + 5.5) * MM, "Unidades: mm")

    # Pie de lamina.
    c.setFont("Helvetica", 2.0 * MM)
    c.setFillColor(GRIS)
    c.drawString(
        10 * MM,
        10.5 * MM,
        limpiar(
            "Dimensiones en milimetros. Escala 1:1 salvo indicacion expresa. "
            "Imprimir al 100%, sin ajustar a la pagina. Diseno sin verificar "
            "con hardware: ver pendientes fisicos."
        ),
    )
    c.setFillColor(TINTA)

    return Area(x0=12.0, y0=15.0, x1=ancho - 12.0, y1=y_cab - 4.0)


def cerrar_lamina(c: pdfcanvas.Canvas) -> None:
    c.showPage()


# ---------------------------------------------------------------------------
# Dibujo de vistas
# ---------------------------------------------------------------------------


@dataclass
class Dibujo:
    """Resultado de colocar una vista en la lámina."""

    x: float
    y: float
    ancho: float
    alto: float
    escala: float
    vista: Vista

    @property
    def x2(self) -> float:
        return self.x + self.ancho

    @property
    def y2(self) -> float:
        return self.y + self.alto


def dibujar_vista(
    c: pdfcanvas.Canvas,
    vista: Vista,
    x: float,
    y: float,
    escala: float = 1.0,
    etiqueta: str | None = None,
    ocultas: bool = False,
    grosor: float = 0.25,
    color: colors.Color = TINTA,
) -> Dibujo:
    """Dibuja ``vista`` con su esquina inferior izquierda en ``(x, y)`` mm."""
    if vista.ancho == 0.0 and vista.alto == 0.0:
        return Dibujo(x, y, 0.0, 0.0, escala, vista)

    def a_pagina(punto: tuple[float, float]) -> tuple[float, float]:
        px = x + (punto[0] - vista.xmin) * escala
        py = y + (punto[1] - vista.ymin) * escala
        return px * MM, py * MM

    c.setLineWidth(grosor * MM)
    c.setStrokeColor(color)
    if ocultas and vista.ocultas:
        c.setDash(1.4 * MM, 0.9 * MM)
        c.setStrokeColor(GRIS)
        for linea in vista.ocultas:
            ruta = c.beginPath()
            ruta.moveTo(*a_pagina(linea[0]))
            for punto in linea[1:]:
                ruta.lineTo(*a_pagina(punto))
            c.drawPath(ruta, stroke=1, fill=0)
        c.setDash()
        c.setStrokeColor(color)
        c.setLineWidth(grosor * MM)

    for linea in vista.visibles:
        ruta = c.beginPath()
        ruta.moveTo(*a_pagina(linea[0]))
        for punto in linea[1:]:
            ruta.lineTo(*a_pagina(punto))
        c.drawPath(ruta, stroke=1, fill=0)

    if etiqueta:
        c.setFont("Helvetica-Bold", 2.6 * MM)
        c.setFillColor(TINTA)
        c.drawCentredString(
            (x + vista.ancho * escala / 2.0) * MM,
            (y - 9.5) * MM,
            limpiar(etiqueta),
        )
    return Dibujo(x, y, vista.ancho * escala, vista.alto * escala, escala, vista)


def dibujar_escala(
    c: pdfcanvas.Canvas,
    x: float,
    y: float,
    dibujo: Dibujo,
    titulo: str,
) -> None:
    """Dibuja una vista ajustada a un rectángulo, indicando la escala real."""
    c.setFont("Helvetica", 2.2 * MM)
    texto = (
        f"{titulo}: {dibujo.vista.ancho:.1f} x {dibujo.vista.alto:.1f} mm "
        f"a escala {dibujo.escala:.2f}:1"
    )
    c.setFillColor(GRIS)
    c.drawString(x * MM, y * MM, limpiar(texto))
    c.setFillColor(TINTA)


# ---------------------------------------------------------------------------
# Cotas
# ---------------------------------------------------------------------------


def _flecha(c: pdfcanvas.Canvas, x: float, y: float, dx: float, dy: float) -> None:
    largo = 2.2
    ancho = 0.7
    normal = (-dy, dx)
    p1 = ((x - dx * largo + normal[0] * ancho) * MM,
          (y - dy * largo + normal[1] * ancho) * MM)
    p2 = ((x - dx * largo - normal[0] * ancho) * MM,
          (y - dy * largo - normal[1] * ancho) * MM)
    ruta = c.beginPath()
    ruta.moveTo(x * MM, y * MM)
    ruta.lineTo(*p1)
    ruta.lineTo(*p2)
    ruta.close()
    c.setFillColor(TINTA)
    c.drawPath(ruta, stroke=0, fill=1)


def _texto_cota(c: pdfcanvas.Canvas, x: float, y: float, texto: str) -> None:
    c.setFont("Helvetica", 2.3 * MM)
    ancho = c.stringWidth(limpiar(texto), "Helvetica", 2.3 * MM)
    c.setFillColor(colors.white)
    c.rect((x * MM) - ancho / 2.0 - 0.8, (y - 0.8) * MM, ancho + 1.6, 2.6 * MM,
           stroke=0, fill=1)
    c.setFillColor(TINTA)
    c.drawCentredString(x * MM, (y + 0.3) * MM, limpiar(texto))


def cota_h(
    c: pdfcanvas.Canvas,
    x1: float,
    x2: float,
    y: float,
    texto: str,
    extension: float = 2.0,
) -> None:
    """Cota horizontal entre ``x1`` y ``x2`` a la altura ``y`` (mm)."""
    if x2 < x1:
        x1, x2 = x2, x1
    c.setLineWidth(0.18 * MM)
    c.setStrokeColor(TINTA)
    c.line(x1 * MM, (y - extension) * MM, x1 * MM, (y + extension) * MM)
    c.line(x2 * MM, (y - extension) * MM, x2 * MM, (y + extension) * MM)
    if x2 - x1 > 6.0:
        c.line((x1 + 1.4) * MM, y * MM, (x2 - 1.4) * MM, y * MM)
        _flecha(c, x1, y, -1.0, 0.0)
        _flecha(c, x2, y, 1.0, 0.0)
        _texto_cota(c, (x1 + x2) / 2.0, y + 1.2, texto)


def cota_v(
    c: pdfcanvas.Canvas,
    y1: float,
    y2: float,
    x: float,
    texto: str,
    extension: float = 2.0,
) -> None:
    """Cota vertical entre ``y1`` y ``y2`` en la abscisa ``x`` (mm)."""
    if y2 < y1:
        y1, y2 = y2, y1
    c.setLineWidth(0.18 * MM)
    c.setStrokeColor(TINTA)
    c.line((x - extension) * MM, y1 * MM, (x + extension) * MM, y1 * MM)
    c.line((x - extension) * MM, y2 * MM, (x + extension) * MM, y2 * MM)
    if y2 - y1 > 6.0:
        c.line(x * MM, (y1 + 1.4) * MM, x * MM, (y2 - 1.4) * MM)
        _flecha(c, x, y1, 0.0, -1.0)
        _flecha(c, x, y2, 0.0, 1.0)
        c.saveState()
        c.translate((x - 1.0) * MM, ((y1 + y2) / 2.0) * MM)
        c.rotate(90)
        _texto_cota(c, 0.0, 0.0, texto)
        c.restoreState()


# ---------------------------------------------------------------------------
# Tablas y texto
# ---------------------------------------------------------------------------


def tabla(
    c: pdfcanvas.Canvas,
    x: float,
    y_sup: float,
    anchos: list[float],
    cabecera: list[str],
    filas: list[list[str]],
    alto: float = 6.0,
    fuente: float = 2.2,
    titulo: str | None = None,
) -> float:
    """Tabla sencilla con cabecera sombreada. Devuelve el borde inferior."""
    y_cuerpo = y_sup - (6.0 if titulo else 0.0)
    y = y_cuerpo
    if titulo:
        c.setFont("Helvetica-Bold", 2.8 * MM)
        c.setFillColor(TINTA)
        c.drawString(x * MM, (y_sup - 3.2) * MM, limpiar(titulo))

    total = sum(anchos)
    c.setLineWidth(0.18 * MM)
    c.setStrokeColor(GRIS)

    # Cabecera.
    c.setFillColor(FONDO_CABECERA)
    c.rect(x * MM, (y - alto) * MM, total * MM, alto * MM, stroke=0, fill=1)
    c.setFillColor(TINTA)
    c.setFont("Helvetica-Bold", fuente * MM)
    cursor = x
    for columna, titulo_col in zip(anchos, cabecera):
        c.drawString((cursor + 1.2) * MM, (y - alto + 1.7) * MM, limpiar(titulo_col))
        cursor += columna
    y -= alto

    for indice, fila in enumerate(filas):
        if indice % 2 == 1:
            c.setFillColor(colors.Color(0.975, 0.975, 0.975))
            c.rect(x * MM, (y - alto) * MM, total * MM, alto * MM, stroke=0, fill=1)
        c.setFillColor(TINTA)
        c.setFont("Helvetica", fuente * MM)
        cursor = x
        for columna, celda in zip(anchos, fila):
            disponible = columna - 2.0
            texto = limpiar(str(celda))
            while c.stringWidth(texto, "Helvetica", fuente * MM) > disponible * MM and len(texto) > 3:
                texto = texto[:-2]
            c.drawString((cursor + 1.2) * MM, (y - alto + 1.7) * MM, texto)
            cursor += columna
        y -= alto

    # Rejilla.
    alto_total = y_cuerpo - y
    c.setStrokeColor(GRIS_CLARO)
    c.rect(x * MM, y * MM, total * MM, alto_total * MM, stroke=1, fill=0)
    cursor = x
    for columna in anchos[:-1]:
        cursor += columna
        c.line(cursor * MM, y * MM, cursor * MM, y_cuerpo * MM)
    fila_y = y_cuerpo
    while fila_y > y + 0.01:
        c.line(x * MM, fila_y * MM, (x + total) * MM, fila_y * MM)
        fila_y -= alto
    c.setStrokeColor(TINTA)
    return y


def parrafo(
    c: pdfcanvas.Canvas,
    x: float,
    y_sup: float,
    ancho: float,
    texto: str,
    fuente: float = 2.6,
    interlineado: float = 4.2,
    negrita: bool = False,
    color: colors.Color = TINTA,
) -> float:
    """Escribe un párrafo con ajuste de línea. Devuelve la ``y`` final (mm)."""
    nombre = "Helvetica-Bold" if negrita else "Helvetica"
    c.setFont(nombre, fuente * MM)
    c.setFillColor(color)
    lineas = simpleSplit(limpiar(texto), nombre, fuente * MM, ancho * MM)
    y = y_sup
    for linea in lineas:
        c.drawString(x * MM, (y - fuente) * MM, linea)
        y -= interlineado
    c.setFillColor(TINTA)
    return y


def vineta(
    c: pdfcanvas.Canvas,
    x: float,
    y_sup: float,
    ancho: float,
    numero: int | str,
    texto: str,
    fuente: float = 2.5,
    interlineado: float = 3.9,
) -> float:
    """Párrafo con número o viñeta a la izquierda."""
    etiqueta = f"{numero}." if isinstance(numero, int) else numero
    c.setFont("Helvetica-Bold", fuente * MM)
    c.drawString(x * MM, (y_sup - fuente) * MM, limpiar(etiqueta))
    return parrafo(
        c,
        x + 6.0,
        y_sup,
        ancho - 6.0,
        texto,
        fuente=fuente,
        interlineado=interlineado,
    )


def barra_escala(
    c: pdfcanvas.Canvas,
    x: float,
    y: float,
    largo: float = 50.0,
    paso: float = 10.0,
) -> None:
    """Barra de comprobación de escala; dibuja ``largo`` milímetros reales."""
    c.setLineWidth(0.35 * MM)
    c.setStrokeColor(TINTA)
    c.line(x * MM, y * MM, (x + largo) * MM, y * MM)
    divisiones = int(round(largo / paso))
    for indice in range(divisiones + 1):
        xm = x + indice * paso
        alto = 2.6 if indice % 2 == 0 else 1.6
        c.line(xm * MM, y * MM, xm * MM, (y + alto) * MM)
    c.setFont("Helvetica", 2.2 * MM)
    c.drawString(x * MM, (y - 3.6) * MM, "0")
    c.drawRightString((x + largo) * MM, (y - 3.6) * MM, f"{largo:.0f} mm")
    c.setFont("Helvetica", 2.0 * MM)
    c.setFillColor(GRIS)
    c.drawString(x * MM, (y - 7.0) * MM,
                 limpiar("Barra de comprobacion: debe medir 50 mm en papel"))
    c.setFillColor(TINTA)


# ---------------------------------------------------------------------------
# DXF
# ---------------------------------------------------------------------------


def escribir_dxf_perfil(ruta: Path, contornos: list[list[tuple[float, float]]],
                        etiqueta: str, grosor_texto: float = 3.0) -> Path:
    """Escribe un DXF 2D con los contornos y una etiqueta, en milímetros."""
    import ezdxf

    documento = ezdxf.new("R2010", setup=True)
    documento.units = ezdxf.units.MM
    documento.header["$INSUNITS"] = 4
    msp = documento.modelspace()

    for nombre_capa, color in (("CORTE", 1), ("GRABADO", 5)):
        if nombre_capa not in documento.layers:
            documento.layers.add(nombre_capa, color=color)

    for contorno in contornos:
        puntos = [(x, y) for x, y in contorno]
        if len(puntos) >= 3:
            msp.add_lwpolyline(
                puntos,
                close=True,
                dxfattribs={"layer": "CORTE"},
            )

    if contornos:
        xs = [x for c in contornos for x, _ in c]
        ys = [y for c in contornos for _, y in c]
        msp.add_text(
            limpiar(etiqueta),
            height=grosor_texto,
            dxfattribs={"layer": "GRABADO"},
        ).set_placement((min(xs), min(ys) - 2.0 * grosor_texto))

    ruta.parent.mkdir(parents=True, exist_ok=True)
    documento.saveas(str(ruta))
    return ruta


def contornos_perfil(
    forma: cq.Workplane | cq.Shape,
    eje: str,
) -> list[list[tuple[float, float]]]:
    """Extrae el contorno de una placa plana perpendicular a ``eje``.

    Se elige la cara de mayor área perpendicular al eje (la cara exterior del
    corte) y se devuelven sus lazos exterior e interiores en 2D. El eje indica
    el sentido del espesor de la placa.
    """
    solido = forma.val() if isinstance(forma, cq.Workplane) else forma
    indice = {"X": 0, "Y": 1, "Z": 2}[eje.upper()]
    candidatas = []
    for cara in solido.Faces():
        normal = cara.normalAt()
        componentes = (abs(normal.x), abs(normal.y), abs(normal.z))
        if componentes[indice] > 0.999999:
            candidatas.append((cara.Area(), cara))
    if not candidatas:
        raise ValueError(f"No hay cara perpendicular al eje {eje}")
    candidatas.sort(key=lambda par: par[0], reverse=True)
    cara = candidatas[0][1]

    def a_2d(punto) -> tuple[float, float]:
        if indice == 2:
            return (punto[0], punto[1])
        if indice == 1:
            return (punto[0], punto[2])
        return (punto[1], punto[2])

    contornos: list[list[tuple[float, float]]] = []
    for lazo in (cara.outerWire(), *cara.innerWires()):
        segmentos: list[list[tuple[float, float]]] = []
        for arista in lazo.Edges():
            puntos = _muestrear(arista, DEFLEXION, tridimensional=True)
            if len(puntos) >= 2:
                segmentos.append([a_2d(p) for p in puntos])
        contornos.extend(_encadenar(segmentos))
    return contornos


def _encadenar(
    segmentos: list[list[tuple[float, float]]],
    tolerancia: float = 1e-3,
) -> list[list[tuple[float, float]]]:
    """Ordena y une segmentos por sus extremos; devuelve lazos cerrados."""
    pendientes = [list(segmento) for segmento in segmentos if len(segmento) >= 2]
    lazos: list[list[tuple[float, float]]] = []
    while pendientes:
        cadena = list(pendientes.pop(0))
        progreso = True
        while pendientes and progreso:
            progreso = False
            for indice, segmento in enumerate(pendientes):
                if _distancia(cadena[-1], segmento[0]) < tolerancia:
                    cadena.extend(segmento[1:])
                    pendientes.pop(indice)
                    progreso = True
                    break
                if _distancia(cadena[-1], segmento[-1]) < tolerancia:
                    cadena.extend(reversed(segmento[:-1]))
                    pendientes.pop(indice)
                    progreso = True
                    break
        lazos.append(cadena)
    return lazos


def _distancia(a: tuple[float, float], b: tuple[float, float]) -> float:
    return hypot(a[0] - b[0], a[1] - b[1])


__all__ = [
    "MM",
    "Vista",
    "VISTAS",
    "proyectar",
    "proyectar_vista",
    "abrir_lamina",
    "cerrar_lamina",
    "dibujar_vista",
    "dibujar_escala",
    "cota_h",
    "cota_v",
    "tabla",
    "parrafo",
    "vineta",
    "barra_escala",
    "contornos_perfil",
    "escribir_dxf_perfil",
    "Area",
    "Dibujo",
    "limpiar",
]
