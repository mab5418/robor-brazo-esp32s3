# Simulación 3D — Robot recogepelotas ESP32-S3

Fecha: 2026-12-12T16:10:53

## Resumen

- Poses renderizadas: **4**
- Módulos de guardado renderizados: **2**
- Secuencia animada: **sí**
- Comprobaciones: **16**
- Fallos críticos: **0**
- Pendientes de verificación física: **10**
- Estado: **LISTO**

![Secuencia de poses modeladas](../../cad/export/simulacion/secuencia_movimiento.gif)

## Poses

| Pose | q1 (°) | q2 (°) | q3 (°) | Distancia (mm) | Pelota (x, y, z) |
|---|---:|---:|---:|---:|---|
| RECOGIDA | 49.54 | -139.35 | 64.81 | 159.8 | 208.9, 0.0, 27.5 |
| TRANSPORTE | 115.77 | -132.74 | 16.97 | 184.4 | 185.0, 0.0, 250.0 |
| HUECO_INFERIOR | 120.15 | -88.38 | -31.78 | 329.9 | 145.0, 0.0, 430.0 |
| HUECO_SUPERIOR | 97.50 | -36.09 | -61.42 | 437.4 | 145.0, 0.0, 540.0 |

## Archivos generados

| Archivo | Tipo | Bytes |
|---|---|---:|
| `cad/export/simulacion/brazo_modulo.png` | png | 47703 |
| `cad/export/simulacion/chasis_guardado.png` | png | 68590 |
| `cad/export/simulacion/comparativa_poses.png` | png | 189180 |
| `cad/export/simulacion/index.html` | html | 10890 |
| `cad/export/simulacion/pose_hueco_inferior.png` | png | 71771 |
| `cad/export/simulacion/pose_hueco_superior.png` | png | 71717 |
| `cad/export/simulacion/pose_recogida.png` | png | 48571 |
| `cad/export/simulacion/pose_transporte.png` | png | 51605 |
| `cad/export/simulacion/secuencia_movimiento.gif` | gif | 391707 |

## Comprobaciones

| Comprobación | Resultado | Detalle |
|---|---|---|
| Imagen pose_recogida.png | OK | 1200x900 px, 48571 bytes |
| Imagen pose_transporte.png | OK | 1200x900 px, 51605 bytes |
| Imagen pose_hueco_inferior.png | OK | 1200x900 px, 71771 bytes |
| Imagen pose_hueco_superior.png | OK | 1200x900 px, 71717 bytes |
| Imagen chasis_guardado.png | OK | 1200x900 px, 68590 bytes |
| Imagen brazo_modulo.png | OK | 1200x900 px, 47703 bytes |
| Imagen comparativa_poses.png | OK | 2436x1894 px, 189180 bytes |
| Secuencia GIF | OK | 31 cuadros, 391707 bytes |
| Galería HTML con enlaces de fabricación | OK | incluye enlaces a STL, DXF y PDF |
| STL de impresión disponibles | OK | 12 de 12 archivos en cad/export/piezas_3d/ |
| DXF de trupan disponibles | OK | 8 archivos en cad/export/carton_3mm/ (7 placas + lámina conjunta) |
| PDF técnico disponible | OK | 82171 bytes |
| Alcance RECOGIDA | OK | 159.8 mm de 460 mm |
| Alcance TRANSPORTE | OK | 184.4 mm de 460 mm |
| Alcance HUECO_INFERIOR | OK | 329.9 mm de 460 mm |
| Alcance HUECO_SUPERIOR | OK | 437.4 mm de 460 mm |

## Pendientes de verificación física

| # | Detalle |
|---:|---|
| 1 | FOV real, orientación y posición de la lente del módulo OV3660: no constan en cad/params.py; medir en prueba física antes de fijar la pose de visión. |
| 2 | Envolvente real del SG90: se usa provisionalmente la del MG90S (PINZA.servo_largo/ancho/alto); sustituir por la medida real. |
| 3 | Sujeción del módulo OV3660 (taladros, conector FFC y separación al soporte): pendiente de la pieza real. |
| 4 | Enlace servo-cámara y topes de inclinación: definir y calibrar en banco; el CAD solo reserva el volumen. |
| 5 | Verificar que la cámara no invade el barrido del brazo con q1 < 20° o giros de torreta fuera de las poses de misión; limitar en firmware. |
| 6 | Taladrar la bandeja usando la base como plantilla para los dos tornillos M3; la bandeja del CAD no incluye esos agujeros. |
| 7 | Definir el montaje del pasador de giro en la placa (fijo o con alojamiento) y su retención axial; el CAD los muestra coincidentes. |
| 8 | Verificar en banco que el brazo y la pinza no interfieren con el soporte de cámara al girar la torreta ±90° en todas las poses. |
| 9 | Comprobar el apriete del acople rápido y el juego radial de 0,2 mm con las piezas impresas. |
| 10 | Confirmar que los dos tornillos M3 del soporte de cámara no tocan la electrónica de la bandeja. |

## Honestidad técnica

La simulación es geometría de referencia derivada de `cad/params.py` y de los módulos CAD ya validados. No se añadió ninguna cota ni componente. La animación interpola los ángulos articulares entre las poses aprobadas; **no** es una trayectoria validada, no comprueba colisiones ni dinámica y mantiene la torreta en `phi = 0` porque las poses no definen guiñada. Los STL/STEP/DXF y el PDF siguen siendo geometría de referencia: los 10 pendientes físicos deben resolverse en banco con las piezas reales.
