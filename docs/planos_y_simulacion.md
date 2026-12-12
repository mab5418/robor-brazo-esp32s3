# Planos y simulación 3D

Documento de referencia para revisar el **montaje** y el **movimiento** del
robot sin tener las piezas físicas a mano. Todo se genera a partir de
`cad/params.py` y de los módulos CAD ya validados. **No se añadieron cotas ni
componentes nuevos.**

## 1. Qué se generó

Ejecutar:

```powershell
uv run python cad/simulacion.py
```

Salidas en `cad/export/simulacion/`:

| Archivo | Contenido |
|---|---|
| `pose_recogida.png` | Robot en RECOGIDA, con la pelota en el suelo. |
| `pose_transporte.png` | Robot en TRANSPORTE, con la pelota elevada. |
| `pose_hueco_inferior.png` | Robot y pórtico en el hueco de Ø100 a 430 mm. |
| `pose_hueco_superior.png` | Robot y pórtico en el hueco de Ø70 a 540 mm. |
| `secuencia_movimiento.gif` | Interpolación RECOGIDA → TRANSPORTE → HUECO_INFERIOR → HUECO_SUPERIOR. |
| `chasis_guardado.png` | Chasis sin brazo (configuración de guardado). |
| `brazo_modulo.png` | Brazo desmontado como módulo separado. |
| `comparativa_poses.png` | Las cuatro poses en una sola imagen. |
| [`index.html`](../cad/export/simulacion/index.html) | Galería local con enlaces a STL, DXF, STEP y PDF. |

Evidencia: `tests/resultados/simulacion_cad.md` y
`tests/resultados/simulacion_cad.json`.

## 2. Secuencia de movimiento

![Secuencia de poses modeladas](../cad/export/simulacion/secuencia_movimiento.gif)

La animación interpola los ángulos `q1`, `q2` y `q3` entre las poses
aprobadas. **No es una trayectoria validada**: no comprueba colisiones ni
dinámica. La torreta se mantiene en `phi = 0` porque las poses de `params.py`
no definen un ángulo de guiñada. Para el movimiento real, el firmware debe
validar la secuencia en banco.

## 3. Comparativa de poses

![Comparativa de poses](../cad/export/simulacion/comparativa_poses.png)

| Pose | q1 (°) | q2 (°) | q3 (°) | Distancia hombro–muñeca (mm) | Centro de pelota (x, y, z) mm |
|---|---:|---:|---:|---:|---|
| RECOGIDA | 49,54 | -139,35 | 64,81 | 159,8 | 208,9, 0,0, 27,5 |
| TRANSPORTE | 115,77 | -132,74 | 16,97 | 184,4 | 185,0, 0,0, 250,0 |
| HUECO_INFERIOR | 120,15 | -88,38 | -31,78 | 329,9 | 145,0, 0,0, 430,0 |
| HUECO_SUPERIOR | 97,50 | -36,09 | -61,42 | 437,4 | 145,0, 0,0, 540,0 |

Las cuatro poses respetan el alcance máximo de **460 mm** y los límites
articulares de `cad/params.py`. La validación completa está en
`tests/resultados/validacion_cad.md`.

## 4. Montaje y guardado

### Chasis guardado

![Chasis guardado](../cad/export/simulacion/chasis_guardado.png)

Configuración aprobada: **chasis sin brazo**, dentro del cubo de 250 mm. El
collar del acople añade altura; el chasis mide 244,0 × 214,0 × 132,0 mm.

### Brazo desmontado

![Brazo desmontado](../cad/export/simulacion/brazo_modulo.png)

El brazo de 2 × 230 mm se guarda como **módulo separado** y se acopla en el
hombro mediante el acople rápido. El brazo montado mide 258,5 mm y se reporta
como dato informativo, no como configuración de guardado.

## 5. Archivos de fabricación

### Impresión 3D (.STL y .STEP)

Carpeta: `cad/export/piezas_3d/`

| Pieza | STL |
|---|---|
| Soporte de motor izquierdo | [`soporte_motor_izquierdo.stl`](../cad/export/piezas_3d/soporte_motor_izquierdo.stl) |
| Soporte de motor derecho | [`soporte_motor_derecho.stl`](../cad/export/piezas_3d/soporte_motor_derecho.stl) |
| Torreta del hombro | [`torre_hombro.stl`](../cad/export/piezas_3d/torre_hombro.stl) |
| Horquilla y collar del hombro | [`yugo_hombro.stl`](../cad/export/piezas_3d/yugo_hombro.stl) |
| Horquilla de rueda loca | [`horquilla_rueda_loca.stl`](../cad/export/piezas_3d/horquilla_rueda_loca.stl) |
| Soporte fijo de cámara | [`soporte_camara.stl`](../cad/export/piezas_3d/soporte_camara.stl) |
| Eslabón hombro–codo | [`eslabon_hombro_codo.stl`](../cad/export/piezas_3d/eslabon_hombro_codo.stl) |
| Eslabón codo–muñeca | [`eslabon_codo_muneca.stl`](../cad/export/piezas_3d/eslabon_codo_muneca.stl) |
| Palma de la pinza | [`palma_pinza.stl`](../cad/export/piezas_3d/palma_pinza.stl) |
| Mordazas de la pinza | [`mordazas_pinza.stl`](../cad/export/piezas_3d/mordazas_pinza.stl) |
| Placa móvil de cámara | [`placa_camara.stl`](../cad/export/piezas_3d/placa_camara.stl) |
| Brida y eje del acople rápido | [`acople_hombro.stl`](../cad/export/piezas_3d/acople_hombro.stl) |

Cada pieza tiene también su `.step` en la misma carpeta.

### Corte de trupan 3,0 mm (.DXF)

Carpeta: `cad/export/carton_3mm/`

| Placa | DXF |
|---|---|
| Placa base | [`placa_base.dxf`](../cad/export/carton_3mm/placa_base.dxf) |
| Placa superior | [`placa_superior.dxf`](../cad/export/carton_3mm/placa_superior.dxf) |
| Pared lateral izquierda | [`pared_lateral_izquierda.dxf`](../cad/export/carton_3mm/pared_lateral_izquierda.dxf) |
| Pared lateral derecha | [`pared_lateral_derecha.dxf`](../cad/export/carton_3mm/pared_lateral_derecha.dxf) |
| Pared delantera | [`pared_delantera.dxf`](../cad/export/carton_3mm/pared_delantera.dxf) |
| Pared trasera | [`pared_trasera.dxf`](../cad/export/carton_3mm/pared_trasera.dxf) |
| Bandeja de electrónica | [`bandeja_placa.dxf`](../cad/export/carton_3mm/bandeja_placa.dxf) |

Lámina conjunta:
[`carton_trupan_3mm_conjunto.dxf`](../cad/export/carton_3mm/carton_trupan_3mm_conjunto.dxf).

### Planos y conjuntos

- [PDF técnico de 10 láminas, escala 1:1](../cad/export/planos/robot_planos_1a1.pdf)
- [Conjunto completo en STEP](../cad/export/conjunto/robot_completo.step)
- [Conjunto completo en STL](../cad/export/conjunto/robot_completo.stl)
- [Chasis de cartón en STEP](../cad/export/conjunto/chasis_carton.step)
- [Brazo desmontado en STEP](../cad/export/conjunto/brazo_modulo.step)

## 6. Cómo revisarlo

### Galería local

```powershell
start cad\export\simulacion\index.html
```

La galería enlaza las imágenes y todos los archivos de fabricación. En GitHub
no se renderiza el HTML; hay que clonar el repositorio o abrirlo en local.

### PDF

```powershell
start cad\export\planos\robot_planos_1a1.pdf
```

Imprimir al **100 %** para conservar la escala 1:1 de las vistas ortográficas.
La isométrica está ajustada para encajar en la hoja y **no se usa para medir**.

### STL y DXF

- STL: importar en el laminador en **milímetros**, sin escalar.
- DXF: importar en el software de corte en **milímetros** y seguir la capa
  `CORTE`.
- Antes de fabricar, revisar los 10 pendientes físicos de la lámina 10 del PDF
  y de `tests/resultados/validacion_cad.md`.

### Regenerar

```powershell
uv run python cad/validar.py       # cinemática, colisiones y plegado
uv run python cad/exportar.py      # STL, STEP, DXF y PDF
uv run python cad/simulacion.py    # imágenes, GIF, galería e informe
uv run python cad/simulacion.py --sin-gif   # sin animación
```

## 7. Límites y honestidad técnica

- La simulación usa la geometría de `cad/params.py` y los módulos ya
  validados. No añade cotas, componentes ni poses nuevas.
- La animación interpola `q1/q2/q3`; **no** valida colisiones, dinámica, par de
  servos ni tiempos. No sustituye la secuencia de firmware ni las pruebas de
  banco.
- La torreta permanece en `phi = 0` porque no hay poses de guiñada aprobadas.
- En las poses de depósito se dibuja el pórtico de ensayo en la posición que ya
  usa `cad/validar.py`; no es un componente del robot.
- Los STL/STEP son geometría de referencia: no incluyen todos los alojamientos
  de servo, pasadores y roscas. No certifican tolerancias reales.
- Los 10 pendientes de verificación física siguen abiertos. El detalle está en
  `tests/resultados/validacion_cad.md`, `docs/montaje.md` y
  `docs/conexiones.md`.
