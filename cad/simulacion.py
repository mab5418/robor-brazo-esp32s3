# -*- coding: utf-8 -*-
"""Simulación 3D del ensamblaje y de las poses modeladas.

Genera, sin añadir cotas ni componentes nuevos:

* ``cad/export/simulacion/pose_*.png``: el robot montado en cada pose de
  :data:`cad.params.POSES`. En las poses de depósito se añade el pórtico de
  ensayo en la posición que ya usa ``cad/validar.py``.
* ``cad/export/simulacion/chasis_guardado.png`` y
  ``brazo_modulo.png``: las dos configuraciones de guardado aprobadas
  (chasis sin brazo y brazo como módulo separado).
* ``cad/export/simulacion/secuencia_movimiento.gif``: interpolación articular
  entre poses. Es una **visualización**, no una trayectoria validada.
* ``cad/export/simulacion/index.html``: galería con enlaces a los STL, DXF,
  STEP y al PDF técnico de ``cad/export/``.
* ``tests/resultados/simulacion_cad.json`` y ``.md``: evidencia.

Reglas de honestidad del repositorio:

* Toda la geometría sale de ``cad/params.py`` y de los módulos ya validados.
  No se inventan medidas ni componentes.
* La animación interpola ``q1``, ``q2`` y ``q3`` entre poses; no comprueba
  colisiones ni dinámica. La torreta se deja en ``phi = 0`` porque las poses
  aprobadas no definen un ángulo de guiñada.
* Los 10 pendientes de verificación física se conservan y se listan.

Uso (PowerShell)::

    uv run python cad/simulacion.py
    uv run python cad/simulacion.py --sin-gif   # solo imágenes y galería
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime
from math import hypot
from pathlib import Path

import numpy as np
import pyvista as pv
from PIL import Image, ImageDraw, ImageFont

try:  # Ejecución como paquete: ``python -m cad.simulacion``
    from . import params as P
    from . import arco as ARCO_MOD
    from . import brazo as BRAZO_MOD
    from . import camara as CAMARA_MOD
    from . import chasis as CHASIS_MOD
    from . import conjunto as CONJUNTO_MOD
    from .geometria import forma
except ImportError:  # Ejecución directa: ``python cad/simulacion.py``
    import params as P
    import arco as ARCO_MOD
    import brazo as BRAZO_MOD
    import camara as CAMARA_MOD
    import chasis as CHASIS_MOD
    import conjunto as CONJUNTO_MOD
    from geometria import forma

RAIZ = Path(__file__).resolve().parent.parent
EXPORTACIONES = RAIZ / "cad" / "export"
SALIDA = EXPORTACIONES / "simulacion"
RESULTADOS = RAIZ / "tests" / "resultados"

POSES_SECUENCIA = ("RECOGIDA", "TRANSPORTE", "HUECO_INFERIOR", "HUECO_SUPERIOR")
POSES_CON_ARCO = ("HUECO_INFERIOR", "HUECO_SUPERIOR")
TOLERANCIA_MALLA = 0.8
TOLERANCIA_ANGULAR = 0.35
CUADROS_POR_TRAMO = 10
FPS = 8
TAMANO_ESTATICO = (1200, 900)
TAMANO_GIF = (800, 600)

COLORES = {
    "chasis": "#d8c3a5",
    "brazo": "#f07818",
    "pinza": "#1e6fb8",
    "camara": "#5da9d6",
    "arco": "#a9825a",
    "arco_borde": "#6b4f2f",
    "pelota": "#1f4fd8",
    "suelo": "#f2f2f2",
}

ETIQUETAS_PIEZAS = {
    "soporte_motor_izquierdo": "Soporte de motor izquierdo",
    "soporte_motor_derecho": "Soporte de motor derecho",
    "torre_hombro": "Torreta del hombro",
    "yugo_hombro": "Horquilla y collar del hombro",
    "horquilla_rueda_loca": "Horquilla de rueda loca",
    "soporte_camara": "Soporte fijo de cámara",
    "eslabon_hombro_codo": "Eslabón hombro-codo",
    "eslabon_codo_muneca": "Eslabón codo-muñeca",
    "palma_pinza": "Palma de la pinza",
    "mordazas_pinza": "Mordazas de la pinza",
    "placa_camara": "Placa móvil de cámara",
    "acople_hombro": "Brida y eje del acople rápido",
}

ETIQUETAS_PLACAS = {
    "placa_base": "Placa base",
    "placa_superior": "Placa superior",
    "pared_lateral_izquierda": "Pared lateral izquierda",
    "pared_lateral_derecha": "Pared lateral derecha",
    "pared_delantera": "Pared delantera",
    "pared_trasera": "Pared trasera",
    "bandeja_placa": "Bandeja de electrónica (solo placa)",
    "carton_trupan_3mm_conjunto": "Lámina conjunta de corte",
}


for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        try:
            _flujo.reconfigure(errors="replace")
        except (ValueError, OSError):  # pragma: no cover
            pass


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


# ---------------------------------------------------------------------------
# Geometría y escena
# ---------------------------------------------------------------------------


def _pose(nombre: str) -> tuple[P.Pose, dict]:
    clave = nombre.upper()
    if clave not in P.POSES:
        raise ValueError(
            f"Pose desconocida: {nombre}. Válidas: {', '.join(P.POSES)}"
        )
    pose = P.POSES[clave]
    seleccion = BRAZO_MOD.seleccionar_pose(pose)
    if seleccion is None:
        raise ValueError(f"La pose {clave} no tiene solución dentro de los límites")
    return pose, seleccion


def _malla(elemento) -> pv.PolyData:
    """Convierte un sólido de CadQuery en una malla de PyVista."""
    vertices, triangulos = forma(elemento).tessellate(
        TOLERANCIA_MALLA, TOLERANCIA_ANGULAR
    )
    if not triangulos:
        raise ValueError("La forma no generó triángulos")
    puntos = np.array([(v.x, v.y, v.z) for v in vertices], dtype=float)
    caras = np.hstack(
        (
            np.full((len(triangulos), 1), 3, dtype=int),
            np.array(triangulos, dtype=int),
        )
    ).ravel()
    return pv.PolyData(puntos, caras)


def _partes_pose(q1: float, q2: float, q3: float) -> dict[str, pv.PolyData]:
    inclinacion = CAMARA_MOD.angulo_nominal()
    return {
        "chasis": _malla(CHASIS_MOD.forma_chasis("carton")),
        "brazo": _malla(
            BRAZO_MOD.forma_brazo(
                q1, q2, q3, incluir_pinza=False, incluir_acople=True
            )
        ),
        "pinza": _malla(BRAZO_MOD.forma_pinza_pose(q1, q2, q3)),
        "camara": _malla(CAMARA_MOD.forma_soporte_camara(inclinacion)),
        "pelota": pv.Sphere(
            radius=P.PELOTA.radio,
            center=BRAZO_MOD.punto_pelota(q1, q2, q3),
            theta_resolution=48,
            phi_resolution=48,
        ),
    }


def _suelo(plotter: pv.Plotter) -> None:
    plotter.add_mesh(
        pv.Plane(
            center=(60.0, 0.0, -0.6),
            direction=(0.0, 0.0, 1.0),
            i_size=1100.0,
            j_size=820.0,
        ),
        color=COLORES["suelo"],
        lighting=False,
        opacity=0.85,
    )


def _agregar_robot(plotter: pv.Plotter, partes: dict[str, pv.PolyData]) -> None:
    plotter.add_mesh(
        partes["chasis"],
        color=COLORES["chasis"],
        smooth_shading=True,
        ambient=0.35,
        diffuse=0.75,
        specular=0.1,
    )
    plotter.add_mesh(
        partes["brazo"],
        color=COLORES["brazo"],
        smooth_shading=True,
        ambient=0.3,
        diffuse=0.8,
        specular=0.2,
    )
    plotter.add_mesh(
        partes["pinza"],
        color=COLORES["pinza"],
        smooth_shading=True,
        ambient=0.3,
        diffuse=0.8,
        specular=0.2,
    )
    plotter.add_mesh(
        partes["camara"],
        color=COLORES["camara"],
        smooth_shading=True,
        ambient=0.3,
        diffuse=0.8,
        specular=0.2,
    )
    plotter.add_mesh(
        partes["pelota"],
        color=COLORES["pelota"],
        smooth_shading=True,
        ambient=0.25,
        diffuse=0.8,
        specular=0.35,
    )


def _agregar_arco(plotter: pv.Plotter, pose: P.Pose) -> None:
    arco = _malla(ARCO_MOD.forma_arco())
    x_placa = pose.x_hombro + P.BRAZO.distancia_muneca_centro_pelota
    arco = arco.translate((x_placa, 0.0, 0.0), inplace=False)
    bordes = arco.extract_feature_edges(
        feature_angle=25.0,
        boundary_edges=True,
        non_manifold_edges=False,
        feature_edges=True,
        manifold_edges=False,
    )
    plotter.add_mesh(
        arco,
        color=COLORES["arco"],
        opacity=0.22,
        smooth_shading=True,
    )
    plotter.add_mesh(bordes, color=COLORES["arco_borde"], line_width=1.0)


def _texto(plotter: pv.Plotter, titulo: str, subtitulo: str) -> None:
    plotter.add_text(
        f"{titulo}\n{subtitulo}",
        position="upper_left",
        font_size=10,
        color="#111111",
    )
    plotter.add_text(
        "Geometria de referencia - no validada con hardware",
        position="lower_right",
        font_size=7,
        color="#b00020",
    )


def _camara_poses(plotter: pv.Plotter) -> None:
    """Cámara fija para que las cuatro poses se puedan comparar."""
    plotter.camera_position = [(900.0, -1100.0, 800.0), (80.0, 0.0, 300.0), (0.0, 0.0, 1.0)]
    plotter.camera.enable_parallel_projection()
    plotter.camera.parallel_scale = 330.0


def _camara_modulo(plotter: pv.Plotter) -> None:
    plotter.view_isometric()
    plotter.reset_camera()
    plotter.camera.enable_parallel_projection()
    plotter.camera.zoom(1.25)


def _datos_pose(nombre: str) -> dict:
    pose, seleccion = _pose(nombre)
    q1, q2, q3 = seleccion["q1"], seleccion["q2"], seleccion["q3"]
    muneca = BRAZO_MOD.punto_muneca(q1, q2)
    pelota = BRAZO_MOD.punto_pelota(q1, q2, q3)
    return {
        "nombre": pose.nombre,
        "q1": round(q1, 2),
        "q2": round(q2, 2),
        "q3": round(q3, 2),
        "tool": round(q1 + q2 + q3, 2),
        "distancia_mm": round(
            hypot(pose.x_hombro, pose.altura_muneca - P.BRAZO.altura_eje_hombro),
            2,
        ),
        "muneca_mm": tuple(round(v, 1) for v in muneca),
        "pelota_mm": tuple(round(v, 1) for v in pelota),
        "x_hombro_mm": pose.x_hombro,
        "altura_muneca_mm": pose.altura_muneca,
        "angulo_pinza_deg": pose.angulo_pinza,
    }


def _render_pose(nombre: str, ruta: Path) -> dict:
    pose, seleccion = _pose(nombre)
    q1, q2, q3 = seleccion["q1"], seleccion["q2"], seleccion["q3"]
    datos = _datos_pose(nombre)

    plotter = pv.Plotter(off_screen=True, window_size=TAMANO_ESTATICO)
    plotter.set_background("white")
    _suelo(plotter)
    _agregar_robot(plotter, _partes_pose(q1, q2, q3))
    if pose.nombre in POSES_CON_ARCO:
        _agregar_arco(plotter, pose)
    _texto(
        plotter,
        f"Pose {pose.nombre}",
        "q1={q1:.2f} deg  q2={q2:.2f} deg  q3={q3:.2f} deg  "
        "d={d:.1f} mm".format(q1=q1, q2=q2, q3=q3, d=datos["distancia_mm"]),
    )
    plotter.add_axes(line_width=2)
    _camara_poses(plotter)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    plotter.show(screenshot=str(ruta), auto_close=True)
    datos["archivo"] = ruta.relative_to(RAIZ).as_posix()
    datos["bytes"] = ruta.stat().st_size
    datos["con_arco"] = pose.nombre in POSES_CON_ARCO
    return datos


def _render_modulo(nombre: str, elemento, ruta: Path, titulo: str) -> dict:
    plotter = pv.Plotter(off_screen=True, window_size=TAMANO_ESTATICO)
    plotter.set_background("white")
    plotter.add_mesh(
        _malla(elemento),
        color=COLORES["brazo"] if nombre == "brazo_modulo" else COLORES["chasis"],
        smooth_shading=True,
        ambient=0.35,
        diffuse=0.75,
        specular=0.2,
    )
    _texto(plotter, titulo, "Configuracion de guardado aprobada")
    plotter.add_axes(line_width=2)
    _camara_modulo(plotter)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    plotter.show(screenshot=str(ruta), auto_close=True)
    return {
        "nombre": nombre,
        "archivo": ruta.relative_to(RAIZ).as_posix(),
        "bytes": ruta.stat().st_size,
    }


def _comparativa(rutas: list[Path], ruta: Path) -> dict:
    imagenes = []
    for p in rutas:
        with Image.open(p) as imagen:
            imagenes.append(imagen.convert("RGB"))
    ancho, alto = imagenes[0].size
    margen = 12
    cabecera = 58
    lienzo = Image.new(
        "RGB",
        (ancho * 2 + margen * 3, alto * 2 + margen * 3 + cabecera),
        "white",
    )
    dibujo = ImageDraw.Draw(lienzo)
    try:
        fuente = ImageFont.load_default(size=24)
    except TypeError:  # pragma: no cover - Pillow antiguo
        fuente = ImageFont.load_default()
    dibujo.text(
        (margen, 16),
        "Comparativa de poses modeladas - geometria de referencia",
        fill="#111111",
        font=fuente,
    )
    for indice, imagen in enumerate(imagenes):
        columna = indice % 2
        fila = indice // 2
        x = margen + columna * (ancho + margen)
        y = cabecera + margen + fila * (alto + margen)
        lienzo.paste(imagen, (x, y))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    lienzo.save(ruta, optimize=True)
    return {
        "nombre": "comparativa_poses",
        "archivo": ruta.relative_to(RAIZ).as_posix(),
        "bytes": ruta.stat().st_size,
        "tamano_px": lienzo.size,
    }


def _interpolar(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _render_gif(ruta: Path) -> dict:
    """Interpola las poses aprobadas; no valida colisiones ni dinámica."""
    claves = [_pose(nombre)[1] for nombre in POSES_SECUENCIA]
    fotogramas: list[tuple[float, float, float]] = [
        (claves[0]["q1"], claves[0]["q2"], claves[0]["q3"])
    ]
    for actual, siguiente in zip(claves, claves[1:]):
        for indice in range(1, CUADROS_POR_TRAMO + 1):
            t = indice / CUADROS_POR_TRAMO
            fotogramas.append(
                (
                    _interpolar(actual["q1"], siguiente["q1"], t),
                    _interpolar(actual["q2"], siguiente["q2"], t),
                    _interpolar(actual["q3"], siguiente["q3"], t),
                )
            )

    plotter = pv.Plotter(off_screen=True, window_size=TAMANO_GIF)
    plotter.set_background("white")
    _suelo(plotter)
    inclinacion = CAMARA_MOD.angulo_nominal()
    plotter.add_mesh(
        _malla(CHASIS_MOD.forma_chasis("carton")),
        color=COLORES["chasis"],
        smooth_shading=True,
        specular=0.15,
    )
    plotter.add_mesh(
        _malla(CAMARA_MOD.forma_soporte_camara(inclinacion)),
        color=COLORES["camara"],
        smooth_shading=True,
        specular=0.2,
    )
    _texto(
        plotter,
        "Secuencia de poses modeladas",
        "RECOGIDA -> TRANSPORTE -> HUECO_INFERIOR -> HUECO_SUPERIOR",
    )
    plotter.add_axes(line_width=2)
    _camara_poses(plotter)

    actores: list = []
    with tempfile.TemporaryDirectory(prefix="frames_", dir=str(SALIDA)) as carpeta:
        rutas_fotogramas = []
        for indice, (q1, q2, q3) in enumerate(fotogramas):
            for actor in actores:
                plotter.remove_actor(actor)
            actores = []
            actores.append(
                plotter.add_mesh(
                    _malla(
                        BRAZO_MOD.forma_brazo(
                            q1,
                            q2,
                            q3,
                            incluir_pinza=False,
                            incluir_acople=True,
                        )
                    ),
                    color=COLORES["brazo"],
                    smooth_shading=True,
                    specular=0.2,
                )
            )
            actores.append(
                plotter.add_mesh(
                    _malla(BRAZO_MOD.forma_pinza_pose(q1, q2, q3)),
                    color=COLORES["pinza"],
                    smooth_shading=True,
                    specular=0.2,
                )
            )
            actores.append(
                plotter.add_mesh(
                    pv.Sphere(
                        radius=P.PELOTA.radio,
                        center=BRAZO_MOD.punto_pelota(q1, q2, q3),
                        theta_resolution=32,
                        phi_resolution=32,
                    ),
                    color=COLORES["pelota"],
                    smooth_shading=True,
                    specular=0.35,
                )
            )
            destino = Path(carpeta) / f"frame_{indice:03d}.png"
            plotter.render()
            plotter.screenshot(str(destino))
            rutas_fotogramas.append(destino)
        plotter.close()

        imagenes = []
        for p in rutas_fotogramas:
            with Image.open(p) as imagen:
                imagenes.append(imagen.convert("RGB"))
        ruta.parent.mkdir(parents=True, exist_ok=True)
        imagenes[0].save(
            ruta,
            save_all=True,
            append_images=imagenes[1:],
            duration=max(1, 1000 // FPS),
            loop=0,
            optimize=True,
        )
    return {
        "nombre": "secuencia_movimiento",
        "archivo": ruta.relative_to(RAIZ).as_posix(),
        "bytes": ruta.stat().st_size,
        "fotogramas": len(fotogramas),
        "fps": FPS,
        "poses": list(POSES_SECUENCIA),
    }


# ---------------------------------------------------------------------------
# Galería HTML
# ---------------------------------------------------------------------------


def _html(datos_poses: list[dict], pendientes: list[str]) -> str:
    figuras = []
    for datos in datos_poses:
        figuras.append(
            f"""
      <figure>
        <a href="{datos['archivo'].split('/')[-1]}">
          <img src="{datos['archivo'].split('/')[-1]}" alt="Pose {datos['nombre']}">
        </a>
        <figcaption><strong>{datos['nombre']}</strong><br>
          q1={datos['q1']:.2f}°, q2={datos['q2']:.2f}°, q3={datos['q3']:.2f}°<br>
          distancia hombro-muñeca {datos['distancia_mm']:.1f} mm
        </figcaption>
      </figure>"""
        )

    filas_poses = "\n".join(
        f"      <tr><td>{d['nombre']}</td><td>{d['q1']:.2f}</td>"
        f"<td>{d['q2']:.2f}</td><td>{d['q3']:.2f}</td>"
        f"<td>{d['distancia_mm']:.1f}</td>"
        f"<td>{d['pelota_mm'][0]:.1f}, {d['pelota_mm'][1]:.1f}, "
        f"{d['pelota_mm'][2]:.1f}</td></tr>"
        for d in datos_poses
    )

    stl = sorted((EXPORTACIONES / "piezas_3d").glob("*.stl"))
    dxf = sorted((EXPORTACIONES / "carton_3mm").glob("*.dxf"))
    filas_stl = "\n".join(
        f'      <tr><td><a href="../piezas_3d/{p.name}">{p.name}</a></td>'
        f"<td>{ETIQUETAS_PIEZAS.get(p.stem, p.stem.replace('_', ' '))}</td>"
        f"<td>{p.stat().st_size}</td></tr>"
        for p in stl
    )
    filas_dxf = "\n".join(
        f'      <tr><td><a href="../carton_3mm/{p.name}">{p.name}</a></td>'
        f"<td>{ETIQUETAS_PLACAS.get(p.stem, p.stem.replace('_', ' '))}</td>"
        f"<td>{p.stat().st_size}</td></tr>"
        for p in dxf
    )
    lista_pendientes = "\n".join(f"      <li>{p}</li>" for p in pendientes)

    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Simulación 3D — Robot recogepelotas ESP32-S3</title>
  <style>
    :root {{ color-scheme: light; }}
    body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
            margin: 0 auto; max-width: 1200px; padding: 24px; color: #202020;
            background: #fafafa; line-height: 1.5; }}
    h1, h2 {{ color: #17324d; }}
    .aviso {{ border-left: 6px solid #b00020; background: #fff3f4;
              padding: 12px 16px; margin: 18px 0; }}
    .aviso strong {{ color: #b00020; }}
    table {{ border-collapse: collapse; width: 100%; margin: 12px 0 24px;
             background: white; }}
    th, td {{ border: 1px solid #d0d7de; padding: 7px 9px; text-align: left;
              vertical-align: top; }}
    th {{ background: #eef3f8; }}
    td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
             gap: 18px; }}
    figure {{ margin: 0; background: white; border: 1px solid #d0d7de;
              padding: 10px; }}
    figure img {{ width: 100%; height: auto; display: block; }}
    figcaption {{ font-size: 0.92rem; padding-top: 8px; }}
    .grande img {{ width: 100%; height: auto; }}
    code {{ background: #eef1f4; padding: 2px 5px; border-radius: 4px; }}
    footer {{ margin-top: 32px; border-top: 1px solid #d0d7de; padding-top: 14px;
              font-size: 0.9rem; color: #57606a; }}
  </style>
</head>
<body>
  <h1>Simulación 3D — Robot recogepelotas ESP32-S3</h1>
  <p>Galería generada por <code>cad/simulacion.py</code> a partir de
     <code>cad/params.py</code> y de los módulos CAD ya validados.</p>

  <div class="aviso">
    <strong>Geometría de referencia, no validada con hardware.</strong>
    Las imágenes y la animación no sustituyen las pruebas físicas. La
    interpolación entre poses es una visualización articular: no comprueba
    colisiones, dinámica ni par de los servos. La torreta se mantiene en
    <code>phi = 0</code> porque las poses aprobadas no definen guiñada.
    Los 10 pendientes de verificación física siguen abiertos.
  </div>

  <h2>Secuencia de movimiento</h2>
  <div class="grande">
    <img src="secuencia_movimiento.gif" alt="Secuencia de poses modeladas">
  </div>

  <h2>Poses modeladas</h2>
  <table>
    <thead><tr><th>Pose</th><th>q1 (°)</th><th>q2 (°)</th><th>q3 (°)</th>
      <th>Distancia hombro-muñeca (mm)</th><th>Centro de pelota (x, y, z) mm</th></tr></thead>
    <tbody>
{filas_poses}
    </tbody>
  </table>

  <div class="grid">
{''.join(figuras)}
  </div>

  <h2>Comparativa</h2>
  <div class="grande">
    <img src="comparativa_poses.png" alt="Comparativa de poses">
  </div>

  <h2>Montaje y guardado</h2>
  <div class="grid">
    <figure>
      <a href="chasis_guardado.png"><img src="chasis_guardado.png" alt="Chasis guardado"></a>
      <figcaption><strong>Chasis guardado</strong><br>
        Configuración aprobada: chasis sin brazo. El cubo de
        {P.PLEGADO.cubo:.0f} mm se aplica a esta configuración.</figcaption>
    </figure>
    <figure>
      <a href="brazo_modulo.png"><img src="brazo_modulo.png" alt="Módulo de brazo"></a>
      <figcaption><strong>Brazo como módulo separado</strong><br>
        Se acopla en el hombro mediante el acople rápido; no forma parte de la
        configuración de guardado del chasis.</figcaption>
    </figure>
  </div>

  <h2>Archivos de impresión 3D (.STL)</h2>
  <table>
    <thead><tr><th>Archivo</th><th>Pieza</th><th>Bytes</th></tr></thead>
    <tbody>
{filas_stl}
    </tbody>
  </table>

  <h2>Archivos de corte en trupan 3,0 mm (.DXF)</h2>
  <table>
    <thead><tr><th>Archivo</th><th>Placa</th><th>Bytes</th></tr></thead>
    <tbody>
{filas_dxf}
    </tbody>
  </table>

  <h2>Planos y conjuntos de referencia</h2>
  <ul>
    <li><a href="../planos/robot_planos_1a1.pdf">PDF técnico de 10 láminas (escala 1:1)</a></li>
    <li><a href="../conjunto/robot_completo.step">Conjunto completo en STEP</a></li>
    <li><a href="../conjunto/robot_completo.stl">Conjunto completo en STL</a></li>
    <li><a href="../conjunto/chasis_carton.step">Chasis de cartón en STEP</a></li>
    <li><a href="../conjunto/brazo_modulo.step">Brazo desmontado en STEP</a></li>
  </ul>

  <h2>Pendientes de verificación física</h2>
  <ol>
{lista_pendientes}
  </ol>

  <footer>
    Documentación de montaje: <a href="../../../docs/montaje.md">docs/montaje.md</a> ·
    Conexiones: <a href="../../../docs/conexiones.md">docs/conexiones.md</a> ·
    Planos y simulación: <a href="../../../docs/planos_y_simulacion.md">docs/planos_y_simulacion.md</a><br>
    Evidencia: <code>tests/resultados/simulacion_cad.md</code> y
    <code>tests/resultados/simulacion_cad.json</code>.
  </footer>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Informe y comprobaciones
# ---------------------------------------------------------------------------


def _pendientes() -> list[str]:
    pendientes = list(CAMARA_MOD.PENDIENTES)
    for pendiente in CONJUNTO_MOD.PENDIENTES:
        if pendiente not in pendientes:
            pendientes.append(pendiente)
    return pendientes


def _comprobar_imagen(
    ruta: Path, tamano: tuple[int, int] | None = None
) -> Comprobacion:
    if not ruta.exists():
        return Comprobacion(f"Imagen {ruta.name}", False, "no existe")
    try:
        with Image.open(ruta) as imagen:
            ancho, alto = imagen.size
    except Exception as error:  # pragma: no cover - depende de Pillow
        return Comprobacion(f"Imagen {ruta.name}", False, f"no se pudo abrir: {error}")
    correcto = (tamano is None or (ancho, alto) == tamano) and ruta.stat().st_size > 10_000
    return Comprobacion(
        f"Imagen {ruta.name}",
        correcto,
        f"{ancho}x{alto} px, {ruta.stat().st_size} bytes",
    )


def _escribir_informe(
    datos_poses: list[dict],
    modulos: list[dict],
    gif: dict | None,
    comparativa: dict,
    comprobaciones: list[Comprobacion],
) -> tuple[Path, Path]:
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    pendientes = _pendientes()
    archivos = []
    for ruta in sorted(SALIDA.iterdir()):
        if ruta.is_file():
            archivos.append(
                {
                    "archivo": ruta.relative_to(RAIZ).as_posix(),
                    "bytes": ruta.stat().st_size,
                    "tipo": ruta.suffix.lstrip(".").lower(),
                }
            )
    fallos = [c for c in comprobaciones if c.critico and not c.correcto]
    informe = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "resumen": {
            "poses": len(datos_poses),
            "imagenes": len(datos_poses) + len(modulos) + 1,
            "gif": bool(gif),
            "comprobaciones": len(comprobaciones),
            "fallos_criticos": len(fallos),
            "pendientes": len(pendientes),
            "listo": not fallos,
        },
        "poses": datos_poses,
        "modulos": modulos,
        "secuencia": gif,
        "comparativa": comparativa,
        "archivos": archivos,
        "comprobaciones": [c.como_dict() for c in comprobaciones],
        "pendientes": pendientes,
        "nota": (
            "La simulación usa exclusivamente la geometría de cad/params.py y "
            "de los módulos CAD validados. No añade cotas ni componentes. La "
            "animación interpola q1/q2/q3 y no valida colisiones ni dinámica."
        ),
    }
    ruta_json = RESULTADOS / "simulacion_cad.json"
    ruta_json.write_text(
        json.dumps(informe, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    lineas = [
        "# Simulación 3D — Robot recogepelotas ESP32-S3",
        "",
        f"Fecha: {informe['fecha']}",
        "",
        "## Resumen",
        "",
        f"- Poses renderizadas: **{len(datos_poses)}**",
        f"- Módulos de guardado renderizados: **{len(modulos)}**",
        f"- Secuencia animada: **{'sí' if gif else 'no'}**",
        f"- Comprobaciones: **{len(comprobaciones)}**",
        f"- Fallos críticos: **{len(fallos)}**",
        f"- Pendientes de verificación física: **{len(pendientes)}**",
        f"- Estado: **{'LISTO' if not fallos else 'REVISAR'}**",
        "",
        "![Secuencia de poses modeladas](../../cad/export/simulacion/secuencia_movimiento.gif)",
        "",
        "## Poses",
        "",
        "| Pose | q1 (°) | q2 (°) | q3 (°) | Distancia (mm) | Pelota (x, y, z) |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for datos in datos_poses:
        lineas.append(
            f"| {datos['nombre']} | {datos['q1']:.2f} | {datos['q2']:.2f} | "
            f"{datos['q3']:.2f} | {datos['distancia_mm']:.1f} | "
            f"{datos['pelota_mm'][0]:.1f}, {datos['pelota_mm'][1]:.1f}, "
            f"{datos['pelota_mm'][2]:.1f} |"
        )
    lineas.extend(
        [
            "",
            "## Archivos generados",
            "",
            "| Archivo | Tipo | Bytes |",
            "|---|---|---:|",
        ]
    )
    for archivo in archivos:
        lineas.append(
            f"| `{archivo['archivo']}` | {archivo['tipo']} | {archivo['bytes']} |"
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
            f"| {comprobacion.nombre} | {estado} | "
            f"{comprobacion.detalle.replace('|', '/')} |"
        )
    lineas.extend(
        [
            "",
            "## Pendientes de verificación física",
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
            "La simulación es geometría de referencia derivada de "
            "`cad/params.py` y de los módulos CAD ya validados. No se añadió "
            "ninguna cota ni componente. La animación interpola los ángulos "
            "articulares entre las poses aprobadas; **no** es una trayectoria "
            "validada, no comprueba colisiones ni dinámica y mantiene la "
            "torreta en `phi = 0` porque las poses no definen guiñada. Los "
            "STL/STEP/DXF y el PDF siguen siendo geometría de referencia: los "
            "10 pendientes físicos deben resolverse en banco con las piezas "
            "reales.",
        ]
    )
    ruta_md = RESULTADOS / "simulacion_cad.md"
    ruta_md.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta_json, ruta_md


# ---------------------------------------------------------------------------
# Programa principal
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genera la simulación 3D del ensamblaje y de las poses."
    )
    parser.add_argument(
        "--sin-gif",
        action="store_true",
        help="No genera la secuencia animada (más rápido).",
    )
    argumentos = parser.parse_args()

    SALIDA.mkdir(parents=True, exist_ok=True)
    for ruta in SALIDA.glob("*.png"):
        ruta.unlink()
    for ruta in SALIDA.glob("*.gif"):
        ruta.unlink()

    print("=" * 78)
    print("SIMULACIÓN 3D — Robot recogepelotas ESP32-S3")
    print("=" * 78)

    datos_poses = []
    for nombre in POSES_SECUENCIA:
        ruta = SALIDA / f"pose_{nombre.lower()}.png"
        print(f"  Renderizando {nombre} ...", end=" ", flush=True)
        datos = _render_pose(nombre, ruta)
        datos_poses.append(datos)
        print(f"{datos['bytes']} bytes")

    print("  Renderizando configuración de guardado ...", end=" ", flush=True)
    chasis = _render_modulo(
        "chasis_guardado",
        CHASIS_MOD.forma_chasis("carton"),
        SALIDA / "chasis_guardado.png",
        "Chasis guardado (sin brazo)",
    )
    brazo = _render_modulo(
        "brazo_modulo",
        BRAZO_MOD.forma_brazo_plegado(incluir_pinza=True, incluir_acople=True),
        SALIDA / "brazo_modulo.png",
        "Brazo desmontado (módulo separado)",
    )
    modulos = [chasis, brazo]
    print("ok")

    print("  Componiendo comparativa ...", end=" ", flush=True)
    comparativa = _comparativa(
        [SALIDA / f"pose_{nombre.lower()}.png" for nombre in POSES_SECUENCIA],
        SALIDA / "comparativa_poses.png",
    )
    print(f"{comparativa['bytes']} bytes")

    gif = None
    if not argumentos.sin_gif:
        print("  Generando secuencia animada ...", end=" ", flush=True)
        gif = _render_gif(SALIDA / "secuencia_movimiento.gif")
        print(f"{gif['fotogramas']} fotogramas, {gif['bytes']} bytes")

    print("  Generando galería HTML ...", end=" ", flush=True)
    pendientes = _pendientes()
    (SALIDA / "index.html").write_text(_html(datos_poses, pendientes), encoding="utf-8")
    print("ok")

    comprobaciones: list[Comprobacion] = []
    for nombre in POSES_SECUENCIA:
        comprobaciones.append(
            _comprobar_imagen(
                SALIDA / f"pose_{nombre.lower()}.png", TAMANO_ESTATICO
            )
        )
    for modulo in modulos:
        comprobaciones.append(
            _comprobar_imagen(SALIDA / f"{modulo['nombre']}.png", TAMANO_ESTATICO)
        )
    comprobaciones.append(
        _comprobar_imagen(SALIDA / "comparativa_poses.png")
    )

    if gif is not None:
        ruta_gif = SALIDA / "secuencia_movimiento.gif"
        try:
            with Image.open(ruta_gif) as imagen:
                cuadros = getattr(imagen, "n_frames", 1)
            correcto = cuadros >= 20
            detalle = f"{cuadros} cuadros, {ruta_gif.stat().st_size} bytes"
        except Exception as error:  # pragma: no cover - depende de Pillow
            correcto = False
            detalle = f"no se pudo abrir: {error}"
        comprobaciones.append(
            Comprobacion("Secuencia GIF", correcto, detalle)
        )

    html = (SALIDA / "index.html").read_text(encoding="utf-8")
    enlaces = (
        "../piezas_3d/" in html
        and "../carton_3mm/" in html
        and "../planos/robot_planos_1a1.pdf" in html
    )
    comprobaciones.append(
        Comprobacion(
            "Galería HTML con enlaces de fabricación",
            enlaces,
            "incluye enlaces a STL, DXF y PDF" if enlaces else "faltan enlaces",
        )
    )

    stl = list((EXPORTACIONES / "piezas_3d").glob("*.stl"))
    dxf = list((EXPORTACIONES / "carton_3mm").glob("*.dxf"))
    comprobaciones.append(
        Comprobacion(
            "STL de impresión disponibles",
            len(stl) == 12,
            f"{len(stl)} de 12 archivos en cad/export/piezas_3d/",
        )
    )
    comprobaciones.append(
        Comprobacion(
            "DXF de trupan disponibles",
            len(dxf) >= 7,
            f"{len(dxf)} archivos en cad/export/carton_3mm/ (7 placas + lámina conjunta)",
        )
    )
    pdf = EXPORTACIONES / "planos" / "robot_planos_1a1.pdf"
    comprobaciones.append(
        Comprobacion(
            "PDF técnico disponible",
            pdf.exists() and pdf.stat().st_size > 10_000,
            f"{pdf.stat().st_size} bytes" if pdf.exists() else "no existe",
        )
    )
    for datos in datos_poses:
        comprobaciones.append(
            Comprobacion(
                f"Alcance {datos['nombre']}",
                datos["distancia_mm"] <= P.BRAZO.alcance_maximo + 1e-6,
                f"{datos['distancia_mm']:.1f} mm de "
                f"{P.BRAZO.alcance_maximo:.0f} mm",
            )
        )

    ruta_json, ruta_md = _escribir_informe(
        datos_poses, modulos, gif, comparativa, comprobaciones
    )

    fallos = [c for c in comprobaciones if c.critico and not c.correcto]
    print("\nResumen")
    print("-" * 78)
    print(f"Poses renderizadas: {len(datos_poses)}")
    print(f"Imágenes: {len(datos_poses) + len(modulos) + 1}")
    print(f"GIF: {'sí' if gif else 'no'}")
    print(f"Comprobaciones: {len(comprobaciones)}")
    print(f"Fallos críticos: {len(fallos)}")
    for fallo in fallos:
        print(f"  [FALLA] {fallo.nombre}: {fallo.detalle}")
    print(f"\nGalería: {SALIDA / 'index.html'}")
    print(f"JSON: {ruta_json}")
    print(f"Markdown: {ruta_md}")

    if fallos:
        return 1
    print("\nSimulación 3D generada sin fallos críticos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
