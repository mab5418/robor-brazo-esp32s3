# AGENTS.md — Robot recogepelotas ESP32-S3

Reglas específicas de este repositorio. Complementan (no sustituyen) las instrucciones
globales del usuario. Responde siempre en español.

## 1. Objetivo del proyecto

Robot diferencial con brazo recogepelotas, controlado desde dos interfaces web
alojadas en una **ESP32-S3-WROOM-1 N16R8** con cámara **OV3660**, que debe:

1. Localizar una pelota azul de ráquetbol por color (HSV) y confirmarla con FC-51.
2. Agarrarla, transportarla y depositarla en uno de los dos huecos del arco.
3. Demostrar control proporcional (P) en ambas ruedas con encoders.

El proyecto se evalúa con la rúbrica "Proyecto funcional grupal (35) + Defensa
individual (35) + Informe (30)" y debe alcanzar la columna **Excelente**.

## 2. Modos de trabajo

- `MODO DESARROLLADOR:` implementar, probar y explicar el código.
- `MODO TUTOR:` enseñar con diagnóstico, práctica y evaluación; no entregar la
  solución de los ejercicios de inmediato.
- Si no se indica modo, preguntar antes de escribir código nuevo.
- Si el objetivo es aprender, priorizar el razonamiento del usuario sobre la
  entrega de código.

## 3. Medidas aprobadas (Plan v4)

| Elemento | Valor |
|---|---|
| Pelota | Ø57 mm, ≈50 g, azul |
| Hueco inferior | Ø100 mm, centro a 430 mm del suelo |
| Hueco superior | Ø70 mm, centro a 540 mm (110 mm sobre el inferior) |
| Brazo | 2 eslabones de 230 mm (hombro–codo, codo–muñeca) |
| Eje del hombro | 110 mm sobre el suelo |
| Distancia muñeca–centro de pelota | 65 mm |
| Plegado | cubo de 250 × 250 × 250 mm |
| Chasis | 220 × 148 mm, placas de trupan de 3 mm |
| Ruedas | 70 mm × 30 mm de ancho, motor TT 48:1 |

**Prohibido** cambiar estas cotas sin presentar primero el cálculo y la
justificación. Toda medida geométrica vive en `cad/params.py`; no se admiten
cotas "mágicas" repartidas en los módulos.

## 4. Reglas mecánicas

- El hueco de Ø70 mm gobierna la holgura: (70 − 57) / 2 = 6,5 mm por lado.
- Verificar colisiones de la pinza con tablas de 3, 10 y 20 mm antes de exportar.
- No declarar alcanzable una pose sin comprobar distancia hombro–muñeca ≤ 460 mm.
- El plegado debe validarse con el *bounding box* del ensamblaje, no a ojo.
- **Guardado aprobado (etapa 2):** el chasis se guarda sin el brazo. El brazo
  de 2 × 230 mm es un módulo separado con acople rápido en el hombro. El cubo
  de 250 mm se aplica al chasis (244 × 214 × 132 mm con el collar del acople);
  el brazo montado mide 258,5 mm y se reporta como informativo, no como
  configuración de guardado.
- **Etapa 2 cerrada con pendientes físicos:** `cad/camara.py` y
  `cad/conjunto.py` están creados y validados sin hardware. El FOV del OV3660,
  la envolvente del SG90, la sujeción del módulo, el enlace servo-cámara y el
  apriete del acople deben verificarse con las piezas reales; el detalle está
  en `tests/resultados/validacion_cad.md`.
- **Etapa 3 cerrada (commit inicial):** `cad/planos.py` y `cad/exportar.py`
  generan 12 piezas impresas (STL/STEP), 7 placas de trupan 3,0 mm (DXF), los
  conjuntos de referencia (STEP/STL) y un PDF de 10 láminas con vistas
  ortográficas a escala 1:1. La evidencia está en
  `tests/resultados/exportacion_cad.md`. Los STL/STEP son geometría de
  referencia, no piezas certificadas: los 10 pendientes siguen abiertos.
- Alimentar los servos de forma externa (6 V, 8–10 A). La ESP32 solo entrega señal.

## 5. Electrónica y pines

| GPIO | Función |
|---:|---|
| 0 | TB6612 BIN2 |
| 1 | Encoder rueda izquierda |
| 2 | Encoder rueda derecha |
| 3 | ADC batería (divisor 100 k / 33 k) |
| 4–13, 15–18 | OV3660 (`CAMERA_MODEL_ESP32S3_EYE`) |
| 14 | TB6612 AIN2 |
| 21 | TB6612 AIN1 |
| 38 | TB6612 BIN1 |
| 39 | FC-51 (DO) |
| 40 | PCA9685 OE |
| 41 / 42 | I²C SDA / SCL |
| 43 / 44 | Libres (UART o fines de carrera) |
| 45 | Reservado por strapping (no usar) |
| 46 | TB6612 STBY (bajo en el arranque) |
| 47 / 48 | PWM motor A / B |
| 19, 20 | USB, no usar |
| 26–32 | Flash, no usar |
| 33–37 | PSRAM, **prohibido** |

Reglas eléctricas:

- Ningún GPIO recibe 5 V: acondicionar FC-51 y encoders a 3,3 V.
- `STBY` y `OE` deben quedar inactivos durante el arranque.
- No alimentar servos desde el regulador de la placa.
- Masas comunes en estrella; 470 µF en el riel de servos y 100 µF en lógica.

## 6. Firmware

- Core `esp32:esp32` **3.3.13**. No actualizar sin autorización.
- Módulos separados: `Motores`, `Encoders`, `ControlRuedas`, `Mecanismo`,
  `Secuencia`, `CamaraHSV`, `WebRobot`, `Telemetria`, `Energia`.
- Prohibido `delay()` en el lazo de control; usar `millis()` o tareas.
- El control P se ejecuta cada **100 ms** con lectura atómica de contadores.
- `PWM = limitar(Kp · error, 0, 255)`; Kp en cuentas PWM por RPM.
- Watchdog de comando manual: 500 ms sin renovación ⇒ referencia a cero.
- El paro de emergencia tiene prioridad absoluta sobre cualquier secuencia.

Comando de compilación (PowerShell):

```powershell
arduino-cli compile --fqbn "esp32:esp32@3.3.13:esp32s3:PSRAM=opi,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,CPUFreq=240,FlashMode=qio,FlashFreq=80,USBMode=hwcdc,CDCOnBoot=cdc,DebugLevel=none" firmware/RobotPelotas
```

## 7. Comandos del proyecto

```powershell
uv sync                              # crea .venv e instala dependencias
uv run python setup_check.py         # verifica el entorno
uv run python setup_check.py --json  # salida legible por CI
uv run python cad/params.py          # imprime y valida los parámetros
uv run python cad/validar.py         # cinemática, colisiones y plegado (etapa 2)
uv run python cad/exportar.py        # STL/STEP/DXF y PDF técnico (etapa 3)
```

## 8. Evidencia y honestidad técnica

- No inventar resultados de pruebas, mediciones ni capturas.
- Toda prueba reportada debe tener log, captura o medición en `tests/resultados/`.
- Diferenciar siempre **estimación de diseño** de **valor medido**.
- Si una funcionalidad no se probó, decirlo explícitamente.
- Los errores se explican por su causa antes de corregirlos.

## 9. Ahorro de tokens

- Usar búsquedas dirigidas (`grep`) antes de leer archivos completos.
- Leer por rangos cuando el archivo supera ~200 líneas.
- No imprimir archivos grandes, logs completos ni binarios.
- No repetir en la respuesta el contenido de archivos ya mostrados.
- Resumir la salida de comandos largos; guardar el detalle en archivo.

## 10. Estilo educativo

Al implementar, explicar: qué problema resuelve la pieza o función, cómo funciona
por dentro, qué conceptos nuevos aparecen y qué conviene estudiar después.
No explicar cada línea trivial, pero sí las decisiones con valor de aprendizaje.

## 11. Etapas del proyecto

1. Repositorio, `AGENTS.md`, `.gitignore`, `setup_check.py`, `cad/params.py`.
2. CAD: chasis, tracción, brazo, pinza, cámara, arco, ensamblaje y validación.
3. Planos STL/STEP/DXF y PDF técnico.
4. Pruebas eléctricas y de consumo.
5. Tracción y control P con dos referencias.
6. Cámara, HSV y las dos interfaces web.
7. Brazo, pinza, poses y secuencia integrada.
8. Informe, defensa y evidencias individuales.
