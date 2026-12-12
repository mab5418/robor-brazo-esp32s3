# Registro de pruebas físicas

Plantilla para que el compañero de montaje anote **mediciones reales**. Este
archivo **no contiene resultados inventados**: todas las celdas de medición
están pendientes hasta que se hagan las pruebas en banco.

Reglas:

- Diferenciar siempre **estimación de diseño** (lo que dice `cad/params.py`) de
  **valor medido** (lo que se obtiene con instrumentos).
- Anotar fecha, instrumento, condiciones y quién midió.
- Guardar fotos, capturas o logs en `tests/resultados/`.
- Si una funcionalidad no se probó, escribir **NO PROBADO**; no dejarla en
  blanco ni suponer un resultado.

## 1. Datos de la sesión

| Campo | Valor |
|---|---|
| Fecha | |
| Responsable | |
| Lugar / banco | |
| Fuente de alimentación | |
| Multímetro / calibre | |
| Versión del repositorio (commit) | |
| Observaciones generales | |

## 2. Inspección y dimensiones

| Elemento | Valor de diseño (`params.py`) | Valor medido | Instrumento | Estado |
|---|---:|---:|---|---|
| Espesor del trupan | 3,0 mm | | Calibre | Pendiente |
| Pelota | Ø57 mm, ≈50 g | | Calibre / balanza | Pendiente |
| Hueco inferior | Ø100 mm a 430 mm | | Calibre / cinta | Pendiente |
| Hueco superior | Ø70 mm a 540 mm | | Calibre / cinta | Pendiente |
| Rueda motriz | Ø70 × 30 mm | | Calibre | Pendiente |
| Rueda loca | Ø24 mm | | Calibre | Pendiente |
| Eslabón hombro–codo | 230 mm | | Calibre | Pendiente |
| Eslabón codo–muñeca | 230 mm | | Calibre | Pendiente |
| Eje del hombro | 110 mm | | Calibre | Pendiente |
| Juego del acople | 0,2 mm | | Calibre / galgas | Pendiente |
| Apertura de pinza (agarre) | 59 mm | | Calibre | Pendiente |
| Apertura de pinza (completa) | 75 mm | | Calibre | Pendiente |

## 3. Alimentación

| Punto | Valor de diseño | Valor medido | Instrumento | Estado |
|---|---:|---:|---|---|
| Riel de motores | 5,5 V | | Multímetro | Pendiente |
| Riel de lógica | 5,0 V | | Multímetro | Pendiente |
| Riel de servos | 6,0 V | | Multímetro | Pendiente |
| Lógica ESP32 | 3,3 V | | Multímetro | Pendiente |
| ADC de batería (8,4 V) | 2,084 V | | Multímetro | Pendiente |
| ADC de batería (7,4 V) | 1,836 V | | Multímetro | Pendiente |
| ADC de batería (7,2 V) | 1,786 V | | Multímetro | Pendiente |
| ADC de batería (7,0 V) | 1,737 V | | Multímetro | Pendiente |
| Consumo en reposo | — | | Fuente / pinza | Pendiente |
| Consumo con motores | — | | Fuente / pinza | Pendiente |
| Consumo con servos | — | | Fuente / pinza | Pendiente |

## 4. Arranque y señales de habilitación

| Comprobación | Valor esperado | Valor medido | Estado |
|---|---|---|---|
| `STBY` (GPIO46) al arrancar | Bajo (motores apagados) | | Pendiente |
| `OE` (GPIO40) al arrancar | Alto (servos deshabilitados) | | Pendiente |
| `STBY` después de habilitar | Alto | | Pendiente |
| `OE` después de habilitar | Bajo | | Pendiente |
| GPIO39 con FC-51 en alto | ≤ 3,3 V | | Pendiente |
| GPIO1/2 con encoder en alto | ≤ 3,3 V | | Pendiente |
| Arranque normal con GPIO0/3/46 cableados | Sin entrar en modo descarga | | Pendiente |

## 5. Tracción y control P

| Prueba | Referencia | Valor medido | Estado |
|---|---:|---:|---|
| Rueda izquierda, sentido 1 | — | | Pendiente |
| Rueda izquierda, sentido 2 | — | | Pendiente |
| Rueda derecha, sentido 1 | — | | Pendiente |
| Rueda derecha, sentido 2 | — | | Pendiente |
| Pulsos por vuelta (izquierda) | 960 teóricos | | Pendiente |
| Pulsos por vuelta (derecha) | 960 teóricos | | Pendiente |
| RPM sostenidas, referencia baja | 30 RPM | | Pendiente |
| RPM sostenidas, referencia alta | 60 RPM | | Pendiente |
| `Kp` inicial | 4,0 cuentas PWM/RPM | | Pendiente |
| Watchdog de comando manual | 500 ms | | Pendiente |

## 6. Servos y mecanismo

| Prueba | Valor de diseño | Valor medido | Estado |
|---|---:|---:|---|
| Torreta, límite izquierdo | -90° | | Pendiente |
| Torreta, límite derecho | +90° | | Pendiente |
| Hombro, límite inferior | -15° | | Pendiente |
| Hombro, límite superior | +150° | | Pendiente |
| Codo, límite | -145° a 0° | | Pendiente |
| Muñeca, límite | -90° a +90° | | Pendiente |
| Corriente del servo de hombro | 35 kg·cm nominal | | Pendiente |
| Corriente del servo de codo | DS3225, 25 kg·cm | | Pendiente |
| Corriente del servo de muñeca | MG996R, 11 kg·cm | | Pendiente |
| Corriente del servo de pinza | MG90S, 2,2 kg·cm | | Pendiente |
| Corriente del servo de torreta | 15 kg·cm | | Pendiente |
| Corriente del SG90 | 1,8 kg·cm a 5,0 V | | Pendiente |

## 7. Cámara y sensores

| Prueba | Valor de diseño | Valor medido | Estado |
|---|---:|---:|---|
| Inclinación nominal de cámara | 26,64° hacia abajo | | Pendiente |
| FOV horizontal real | No definido en el CAD | | Pendiente |
| FOV vertical real | No definido en el CAD | | Pendiente |
| Distancia de detección HSV | No definida en el CAD | | Pendiente |
| FC-51 con pelota | DO bajo/alto según umbral | | Pendiente |
| FC-51 sin pelota | DO contrario | | Pendiente |
| Dirección I²C del PCA9685 | Verificar con escáner | | Pendiente |
| Dirección I²C del MPU-6050 | Verificar con escáner | | Pendiente |
| Dirección I²C del OLED | Verificar con escáner | | Pendiente |

## 8. Prueba integrada

| Prueba | Resultado | Evidencia |
|---|---|---|
| RECOGIDA de pelota en el suelo | | |
| TRANSPORTE sin caída | | |
| Depósito en hueco Ø100 (430 mm) | | |
| Depósito en hueco Ø70 (540 mm) | | |
| Repetición con tabla de 3 mm | | |
| Repetición con tabla de 10 mm | | |
| Repetición con tabla de 20 mm | | |
| Paro de emergencia | | |
| Autonomía de batería | | |

## 9. Incidencias y cambios

| Fecha | Incidencia | Causa | Corrección | Evidencia |
|---|---|---|---|---|
| | | | | |

## 10. Cierre

- [ ] Todas las mediciones tienen instrumento y fecha.
- [ ] Las fotos/logs están en `tests/resultados/`.
- [ ] Los 10 pendientes del CAD están resueltos o marcados como abiertos.
- [ ] Los pendientes eléctricos de `docs/conexiones.md` están revisados.
- [ ] El paro de emergencia fue probado.
- [ ] No se modificó `cad/params.py` sin justificación.
