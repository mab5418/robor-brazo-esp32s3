# Robot recogepelotas ESP32-S3

Robot diferencial con brazo de dos eslabones que localiza una pelota azul de
ráquetbol (Ø57 mm, ≈50 g) por visión HSV, la confirma con un sensor FC-51, la
agarra y la deposita en uno de los dos huecos de un arco vertical (Ø100 mm a
430 mm y Ø70 mm a 540 mm).

- **Controlador:** ESP32-S3-WROOM-1 N16R8 con cámara OV3660.
- **Tracción:** 2 × motor TT 48:1, TB6612FNG, encoders HC-020K / F249.
- **Control:** proporcional (P) en ambas ruedas, con referencias de 30 y 60 RPM.
- **Interfaces:** dos páginas web independientes servidas por la ESP32
  (`/vehiculo` y `/mecanismo`) con streaming de cámara.
- **Mecanismo:** torreta, hombro, codo (DS3225), muñeca (MG996R) y pinza (MG90S).
- **Guardado:** chasis sin brazo (244 × 214 × 132 mm) y brazo de 2 × 230 mm
  como módulo separado con acople rápido en el hombro.

## Estructura

```text
cad/        Modelos paramétricos y exportaciones (STL, STEP, DXF, PDF)
firmware/   Sketches de Arduino para la ESP32-S3
web/        Páginas HTML/CSS/JS que se incrustan en el firmware
tools/      Utilidades (incrustación de la web, calibración)
tests/      Pruebas y registros de resultados
docs/       Guías de montaje, conexiones, pruebas y documentación técnica
```

## Puesta en marcha

```powershell
uv sync
uv run python setup_check.py
```

Si falta algo, el verificador indica el remedio:

```powershell
uv run python setup_check.py --fix
uv run python setup_check.py --json
```

## Etapa CAD (2)

Los modelos paramétricos se pueden ejecutar por separado para inspeccionar sus
envolventes:

```powershell
uv run python cad/params.py
uv run python cad/arco.py
uv run python cad/chasis.py
uv run python cad/brazo.py
uv run python cad/pinza.py
uv run python cad/camara.py
uv run python cad/conjunto.py
uv run python cad/simulacion.py
```

La validación cinemática, de colisiones y de plegado se ejecuta con:

```powershell
uv run python cad/validar.py
```

Genera `tests/resultados/validacion_cad.json` y
`tests/resultados/validacion_cad.md`. El código de salida es `0` solo si no hay
fallos críticos. La validación cubre también el soporte de cámara y el
ensamblaje completo, con 100 comprobaciones y 0 fallos críticos en la última
ejecución.

El soporte de cámara usa cotas derivadas de `cad/params.py`. El FOV real del
OV3660, la envolvente del SG90, la sujeción del módulo y el enlace
servo-cámara quedan **pendientes de medir con las piezas físicas**; están
listados en el reporte de validación y no se inventaron en el CAD.

## Etapa CAD (3): fabricación

La exportación de piezas y planos se ejecuta con:

```powershell
uv run python cad/exportar.py
```

Genera, dentro de `cad/export/`:

```text
piezas_3d/    12 piezas impresas en STL y STEP
carton_3mm/   7 placas de trupan 3,0 mm en DXF + lámina conjunta
conjunto/     robot completo (STEP/STL), chasis y brazo (STEP)
planos/       robot_planos_1a1.pdf, 10 láminas
```

El PDF incluye portada con las cotas aprobadas, vistas del conjunto y del
chasis, el módulo del brazo, las piezas impresas, los contornos de corte y la
lista de los 10 pendientes de verificación física. Las vistas ortográficas
están dibujadas a **escala 1:1**; la isométrica se rotula como referencia sin
escala porque se ajusta para encajar en la hoja.

La evidencia de la exportación queda en
`tests/resultados/exportacion_cad.json` y `.md`. El código de salida es `0`
solo si todos los archivos existen y superan las comprobaciones de formato.

> Los STL/STEP son geometría de referencia derivada de `cad/params.py`. No se
> han probado con hardware ni certifican tolerancias reales. Tampoco incluyen
> todos los alojamientos de servo, pasadores y roscas del montaje definitivo:
> el detalle mecánico debe completarse antes de imprimir. Antes de fabricar,
> revisar los pendientes físicos de la lámina 10 y del reporte de validación.

## Simulación 3D y guías de montaje

La simulación del ensamblaje y de las poses se genera con:

```powershell
uv run python cad/simulacion.py
uv run python cad/simulacion.py --sin-gif   # sin animación
```

Genera `cad/export/simulacion/` con las cuatro poses, la configuración de
guardado, una secuencia GIF, una comparativa y una galería `index.html` con
enlaces a los STL, DXF, STEP y al PDF. La evidencia queda en
`tests/resultados/simulacion_cad.md` y `.json`.

![Secuencia de poses modeladas](cad/export/simulacion/secuencia_movimiento.gif)

> La animación interpola `q1/q2/q3` entre las poses aprobadas. No es una
> trayectoria validada: no comprueba colisiones ni dinámica y mantiene la
> torreta en `phi = 0` porque las poses no definen guiñada.

- [Planos y simulación 3D](docs/planos_y_simulacion.md)
- [Guía de montaje paso a paso](docs/montaje.md)
- [Mapa de conexiones y alimentación](docs/conexiones.md)
- [Registro de pruebas físicas](docs/pruebas.md)

## Compilación del firmware

```powershell
arduino-cli compile --fqbn "esp32:esp32@3.3.13:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,CPUFreq=240,FlashMode=qio,FlashFreq=80,USBMode=hwcdc,CDCOnBoot=cdc,DebugLevel=none" firmware/RobotPelotas
```

Las reglas de trabajo, el mapa de pines y las medidas aprobadas están en
[`AGENTS.md`](AGENTS.md).
