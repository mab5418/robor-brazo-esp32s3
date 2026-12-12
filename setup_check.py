#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verificador del entorno de desarrollo del robot recogepelotas ESP32-S3.

Comprueba, sin dependencias externas:

* Intérprete de Python (≥ 3.10) y entorno virtual ``.venv``.
* Comandos del sistema: ``uv``, ``git`` y ``arduino-cli``.
* Paquetes de Python: cadquery, pyvista, reportlab, numpy, ezdxf y Pillow.
* Core de Arduino ``esp32:esp32`` en la versión fijada por el proyecto.
* Archivos base del repositorio y carpeta de exportaciones CAD.

Uso (PowerShell)::

    uv run python setup_check.py          # verificación legible
    uv run python setup_check.py --json   # salida para CI
    uv run python setup_check.py --fix    # crea .venv e instala dependencias

Código de salida: ``0`` si todo lo crítico está presente, ``1`` en caso contrario.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parent

# La consola de Windows puede usar cp1252/cp850: se evita que un carácter
# no representable aborte el informe.
for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        try:
            _flujo.reconfigure(errors="replace")
        except (ValueError, OSError):  # pragma: no cover - depende de la consola
            pass

PYTHON_MINIMO = (3, 10)
CORE_ID = "esp32:esp32"
CORE_VERSION = "3.3.13"

MODULOS = (
    ("cadquery", "Modelado CAD paramétrico (STL/STEP/DXF)"),
    ("pyvista", "Visor 3D y capturas del ensamblaje"),
    ("reportlab", "Generación del PDF técnico"),
    ("numpy", "Cálculos de cinemática y validación"),
    ("ezdxf", "Plantillas 1:1 en formato DXF"),
    ("PIL", "Composición de la secuencia GIF (Pillow)"),
)

COMANDOS = (
    ("uv", "Gestor de Python y del entorno virtual"),
    ("git", "Control de versiones"),
    ("arduino-cli", "Compilación del firmware ESP32-S3"),
)

ARCHIVOS = (
    "AGENTS.md",
    ".gitignore",
    "pyproject.toml",
    "README.md",
    "setup_check.py",
    "cad/params.py",
    "cad/geometria.py",
    "cad/arco.py",
    "cad/chasis.py",
    "cad/brazo.py",
    "cad/pinza.py",
    "cad/camara.py",
    "cad/conjunto.py",
    "cad/planos.py",
    "cad/exportar.py",
    "cad/validar.py",
    "cad/simulacion.py",
    "docs/montaje.md",
    "docs/conexiones.md",
    "docs/planos_y_simulacion.md",
    "docs/pruebas.md",
)

SONDEO = """
import importlib, json
nombres = ["cadquery", "pyvista", "reportlab", "numpy", "ezdxf", "PIL"]
resultado = {}
for nombre in nombres:
    try:
        modulo = importlib.import_module(nombre)
        resultado[nombre] = str(getattr(modulo, "__version__", "desconocida"))
    except Exception:
        resultado[nombre] = None
print(json.dumps(resultado))
"""


@dataclass
class Revision:
    """Resultado de una comprobación individual."""

    categoria: str
    nombre: str
    correcto: bool
    detalle: str
    critico: bool = True
    remedio: str = ""

    def como_dict(self) -> dict:
        return {
            "categoria": self.categoria,
            "nombre": self.nombre,
            "correcto": self.correcto,
            "critico": self.critico,
            "detalle": self.detalle,
            "remedio": self.remedio,
        }


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def ejecutar(comando: list[str], timeout: int = 120) -> tuple[int, str]:
    """Ejecuta un comando y devuelve ``(código, salida combinada)``."""
    try:
        resultado = subprocess.run(
            comando,
            cwd=str(RAIZ),
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
        salida = (resultado.stdout or "") + (resultado.stderr or "")
        return resultado.returncode, salida.strip()
    except FileNotFoundError:
        return 127, "comando no encontrado"
    except subprocess.TimeoutExpired:
        return 124, f"tiempo agotado tras {timeout} s"
    except OSError as error:  # pragma: no cover - depende del sistema
        return 126, str(error)


def interprete_venv() -> Path | None:
    """Ruta del intérprete dentro de ``.venv``, si existe."""
    candidatos = (
        RAIZ / ".venv" / "Scripts" / "python.exe",
        RAIZ / ".venv" / "bin" / "python",
    )
    for ruta in candidatos:
        if ruta.exists():
            return ruta
    return None


def version_legible(version: str) -> str:
    return version.strip().splitlines()[0] if version.strip() else "desconocida"


# ---------------------------------------------------------------------------
# Comprobaciones
# ---------------------------------------------------------------------------


def revisar_python() -> Revision:
    actual = sys.version_info
    correcto = (actual.major, actual.minor) >= PYTHON_MINIMO
    detalle = f"{actual.major}.{actual.minor}.{actual.micro} en {sys.executable}"
    remedio = "" if correcto else "Instala Python ≥ 3.10 (recomendado: uv python install 3.12)"
    return Revision("Python", "Intérprete en ejecución", correcto, detalle, True, remedio)


def revisar_entorno_virtual() -> Revision:
    ruta = interprete_venv()
    if ruta is None:
        return Revision(
            "Python",
            "Entorno virtual .venv",
            False,
            "no existe .venv",
            False,
            "Ejecuta: uv sync  (o este script con --fix)",
        )
    codigo, salida = ejecutar([str(ruta), "--version"], timeout=30)
    correcto = codigo == 0
    return Revision(
        "Python",
        "Entorno virtual .venv",
        correcto,
        salida if correcto else f"no se pudo ejecutar ({salida})",
        False,
        "" if correcto else "Borra .venv y vuelve a ejecutar: uv sync",
    )


def revisar_comandos() -> list[Revision]:
    revisiones = []
    for nombre, descripcion in COMANDOS:
        ruta = shutil.which(nombre)
        if ruta is None:
            revisiones.append(
                Revision(
                    "Sistema",
                    nombre,
                    False,
                    f"{descripcion}: no encontrado en PATH",
                    True,
                    _remedio_comando(nombre),
                )
            )
            continue
        codigo, salida = ejecutar([nombre, "--version"], timeout=60)
        if codigo != 0:
            codigo, salida = ejecutar([nombre, "version"], timeout=60)
        revisiones.append(
            Revision(
                "Sistema",
                nombre,
                codigo == 0,
                version_legible(salida) if codigo == 0 else salida,
                True,
                "" if codigo == 0 else _remedio_comando(nombre),
            )
        )
    return revisiones


def _remedio_comando(nombre: str) -> str:
    if nombre == "uv":
        return "Instala uv: https://docs.astral.sh/uv/getting-started/installation/"
    if nombre == "git":
        return "Instala Git for Windows: https://git-scm.com/download/win"
    if nombre == "arduino-cli":
        return "Instala el CLI: winget install ArduinoSA.CLI (o descárgalo de arduino.github.io/arduino-cli)"
    return ""


def revisar_modulos() -> list[Revision]:
    """Comprueba los paquetes importándolos con el intérprete del proyecto."""
    interprete = interprete_venv()
    versiones: dict[str, str | None] = {}

    if interprete is not None:
        codigo, salida = ejecutar([str(interprete), "-c", SONDEO], timeout=300)
        if codigo == 0:
            try:
                versiones = json.loads(salida.splitlines()[-1])
            except (ValueError, IndexError):
                versiones = {}
        else:
            versiones = {}
    else:
        for nombre, _ in MODULOS:
            disponible = importlib.util.find_spec(nombre) is not None
            versiones[nombre] = version_legible(
                __import__(nombre).__version__ if disponible else ""
            ) if disponible else None

    revisiones = []
    for nombre, descripcion in MODULOS:
        version = versiones.get(nombre)
        correcto = version is not None
        revisiones.append(
            Revision(
                "Paquetes",
                nombre,
                correcto,
                f"{descripcion}: versión {version}" if correcto else f"{descripcion}: ausente",
                True,
                "" if correcto else "Ejecuta: uv sync  (o este script con --fix)",
            )
        )
    return revisiones


def revisar_core_arduino() -> list[Revision]:
    arduino = shutil.which("arduino-cli")
    if arduino is None:
        return [
            Revision(
                "Arduino",
                f"Core {CORE_ID}",
                False,
                "no se puede verificar: falta arduino-cli",
                True,
                _remedio_comando("arduino-cli"),
            )
        ]

    codigo, salida = ejecutar(["arduino-cli", "core", "list"], timeout=120)
    if codigo != 0:
        return [
            Revision(
                "Arduino",
                f"Core {CORE_ID}",
                False,
                f"no se pudo listar: {salida}",
                True,
                "Ejecuta: arduino-cli core update-index",
            )
        ]

    for linea in salida.splitlines():
        campos = linea.split()
        if len(campos) >= 2 and campos[0] == CORE_ID:
            instalada = campos[1].rstrip(",")
            disponible = campos[2] if len(campos) > 2 else ""
            correcto = instalada == CORE_VERSION
            detalle = f"instalada {instalada}"
            if disponible and disponible != instalada:
                detalle += f" (disponible {disponible}, no actualizar sin autorización)"
            return [
                Revision(
                    "Arduino",
                    f"Core {CORE_ID}",
                    correcto,
                    detalle,
                    True,
                    ""
                    if correcto
                    else f"Ejecuta: arduino-cli core install {CORE_ID}@{CORE_VERSION}",
                )
            ]

    return [
        Revision(
            "Arduino",
            f"Core {CORE_ID}",
            False,
            "no instalado",
            True,
            f"Ejecuta: arduino-cli core install {CORE_ID}@{CORE_VERSION}",
        )
    ]


def revisar_archivos() -> list[Revision]:
    revisiones = []
    for relativo in ARCHIVOS:
        ruta = RAIZ / relativo
        revisiones.append(
            Revision(
                "Repositorio",
                relativo,
                ruta.exists(),
                "presente" if ruta.exists() else "ausente",
                True,
                "" if ruta.exists() else "Recupera el archivo o vuelve a clonar el repositorio",
            )
        )
    return revisiones


def revisar_exportaciones() -> Revision:
    carpeta = RAIZ / "cad" / "export"
    if not carpeta.exists():
        return Revision(
            "Repositorio",
            "cad/export/",
            False,
            "la carpeta no existe",
            True,
            "Crea cad/export/ y ejecuta: uv run python cad/exportar.py",
        )
    archivos = [
        p for p in carpeta.rglob("*")
        if p.is_file() and p.name != ".gitkeep"
    ]
    por_formato = {
        extension: sum(1 for p in archivos if p.suffix.lower() == extension)
        for extension in (".stl", ".step", ".dxf", ".pdf")
    }
    faltan = [extension for extension, total in por_formato.items() if total == 0]
    correcto = not faltan
    detalle = (
        f"{len(archivos)} archivo(s); STL {por_formato['.stl']}, "
        f"STEP {por_formato['.step']}, DXF {por_formato['.dxf']}, "
        f"PDF {por_formato['.pdf']}"
    )
    if faltan:
        detalle += f"; faltan: {', '.join(ext.lstrip('.') for ext in faltan)}"
    return Revision(
        "Repositorio",
        "cad/export/",
        correcto,
        detalle,
        True,
        "" if correcto else "Ejecuta: uv run python cad/exportar.py",
    )


# ---------------------------------------------------------------------------
# Correcciones
# ---------------------------------------------------------------------------


def aplicar_correcciones() -> bool:
    """Crea el entorno virtual e instala las dependencias declaradas."""
    print("==> Aplicando correcciones")

    if shutil.which("uv") is None:
        print("[FALLA] uv no está disponible; no se puede preparar el entorno.")
        print("        Instálalo desde https://docs.astral.sh/uv/ y reintenta.")
        return False

    if not (RAIZ / "pyproject.toml").exists():
        print("[FALLA] Falta pyproject.toml; no hay dependencias que instalar.")
        return False

    print("[ .. ] uv sync (crea .venv e instala cadquery, pyvista, reportlab, numpy, ezdxf, pillow)")
    codigo, salida = ejecutar(["uv", "sync"], timeout=1800)
    if codigo != 0:
        print("[FALLA] uv sync no terminó correctamente:")
        print(salida[-1500:])
        return False
    print("[ OK ] Dependencias instaladas en .venv")

    if shutil.which("arduino-cli") is None:
        print("[AVISO] arduino-cli no está en PATH. Instálalo manualmente:")
        print("        winget install ArduinoSA.CLI")

    return True


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------


def imprimir_texto(revisiones: list[Revision]) -> None:
    categoria_actual = None
    for revision in revisiones:
        if revision.categoria != categoria_actual:
            categoria_actual = revision.categoria
            print(f"\n{categoria_actual}")
            print("-" * len(categoria_actual))
        marca = "[ OK ]" if revision.correcto else ("[FALLA]" if revision.critico else "[AVISO]")
        print(f"{marca} {revision.nombre}: {revision.detalle}")
        if not revision.correcto and revision.remedio:
            print(f"        -> {revision.remedio}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verifica el entorno del robot recogepelotas ESP32-S3."
    )
    parser.add_argument("--fix", action="store_true", help="crea .venv e instala dependencias")
    parser.add_argument("--json", action="store_true", help="salida JSON para CI")
    args = parser.parse_args(argv)

    if args.fix and not args.json:
        if not aplicar_correcciones():
            return 1

    revisiones = [
        revisar_python(),
        revisar_entorno_virtual(),
        *revisar_comandos(),
        *revisar_modulos(),
        *revisar_core_arduino(),
        *revisar_archivos(),
        revisar_exportaciones(),
    ]

    criticos = [r for r in revisiones if r.critico]
    fallos = [r for r in criticos if not r.correcto]
    avisos = [r for r in revisiones if not r.critico and not r.correcto]
    listo = not fallos

    if args.json:
        print(
            json.dumps(
                {
                    "listo": listo,
                    "resumen": {
                        "total": len(revisiones),
                        "criticos": len(criticos),
                        "fallos": len(fallos),
                        "avisos": len(avisos),
                    },
                    "revisiones": [r.como_dict() for r in revisiones],
                },
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0 if listo else 1

    print("=" * 72)
    print("VERIFICACIÓN DEL ENTORNO — Robot recogepelotas ESP32-S3")
    print("=" * 72)
    imprimir_texto(revisiones)

    print()
    if listo:
        print(f"Entorno listo. {len(avisos)} aviso(s) no crítico(s).")
        return 0

    print(f"Faltan {len(fallos)} requisito(s) crítico(s).")
    print("Sugerencia: uv run python setup_check.py --fix")
    return 1


if __name__ == "__main__":
    sys.exit(main())
