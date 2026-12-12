# Guía de conexiones — Robot recogepelotas ESP32-S3

Esta guía describe **cómo cablear** el robot con los componentes, pines y rieles
ya definidos en `AGENTS.md`, `README.md` y `cad/params.py`. No añade componentes
ni cotas nuevas.

> **Estado:** documento de diseño. El firmware todavía no está implementado
> (`firmware/RobotPelotas/` solo contiene `.gitkeep`) y **no se ha probado nada
> con hardware**. Todo lo marcado como *verificar en banco* debe medirse y
> anotarse en `docs/pruebas.md` antes de darlo por bueno.

## Componentes del proyecto

| Componente | Función | Alimentación | Sección |
|---|---|---|---|
| ESP32-S3-WROOM-1 N16R8 + OV3660 | Control, visión y web | 5,0 V placa / 3,3 V lógica | §3, §7 |
| TB6612FNG | Puente H de los motores | VCC 3,3 V; VM 5,5 V | §4 |
| 2 × motor TT 48:1 con rueda Ø70 mm | Tracción diferencial | 5,5 V | §4 |
| 2 × encoder HC-020K / F249 | Odometría | 3,3 V | §5 |
| PCA9685 | Generación de PWM para servos | VCC 3,3 V; V+ 6,0 V | §6 |
| Servo de torreta 15 kg·cm | Guiñada | 6,0 V | §6 |
| Servo de hombro 35 kg·cm | Elevación | 6,0 V | §6 |
| DS3225 | Codo | 6,0 V | §6 |
| MG996R | Muñeca | 6,0 V | §6 |
| MG90S | Pinza | 6,0 V | §6 |
| SG90 | Inclinación de cámara | **5,0 V** | §6 |
| MPU-6050 | IMU | 3,3 V | §7 |
| OLED 0,96" | Interfaz local | 3,3 V | §7 |
| FC-51 | Confirmación de la pelota | 5,0 V (salida acondicionada) | §7 |
| Batería 2S y etapas de regulación | Alimentación | 7,4 V nominal | §2 |
| 470 µF / 100 µF | Desacoplo de rieles | — | §1, §2 |

No se añaden componentes que no estén en el plan o en `cad/params.py`. Los
modelos de las etapas de regulación, la batería y la tornillería quedan
pendientes de elegir con las piezas reales.

## 1. Reglas eléctricas obligatorias

1. **Ningún GPIO recibe 5 V.** Las señales de 5 V (FC-51, encoders de 5 V,
   etc.) se acondicionan a 3,3 V con divisor o adaptador de nivel.
2. **Los servos no se alimentan desde la ESP32.** Van a un riel externo de
   **6,0 V y 8–10 A** (`cad/params.py`, `ALIMENTACION`). La ESP32 solo entrega
   la señal PWM.
3. **`STBY` y `OE` deben quedar inactivos durante el arranque.** `STBY` del
   TB6612 es activo en alto: lleva *pull-down*. `OE` del PCA9685 es activo en
   bajo: lleva *pull-up* a 3,3 V. Así los motores y los servos quedan
   deshabilitados mientras la ESP32 arranca.
4. **Masa común en estrella.** El negativo de la batería es el punto de unión
   de potencia, lógica, sensores y servos. No usar el cable de señal como
   retorno.
5. **Capacitores:** 470 µF en el riel de servos y 100 µF en el riel de lógica,
   cerca de las cargas.
6. **Paro de emergencia físico** que corte el riel de potencia (motores y
   servos), no solo una orden de firmware. El tipo y la ubicación exactos
   quedan pendientes de definir en el montaje.
7. No usar GPIO19/20 (USB), GPIO26–32 (flash), GPIO33–37 (PSRAM) ni GPIO45
   (strapping).

## 2. Arquitectura de alimentación

```text
Batería 2S (7,4 V nominal; aviso 7,2 V; corte 7,0 V)
  │
  ├─ fusible + interruptor general + paro de emergencia
  │
  ├─ etapa 5,5 V  ──────────────► TB6612 VM ──► motores TT 48:1
  │
  ├─ etapa 5,0 V  ──────────────► ESP32 (pin 5V) y lógica de 5 V
  │                                └─ FC-51 VCC
  │
  └─ etapa 6,0 V, 8–10 A ───────► PCA9685 V+ ──► servos de 6 V
                                   (SG90 de cámara a 5,0 V, ver §6)

GND batería ══ punto de estrella ══ GND ESP32 ══ GND TB6612 ══ GND PCA9685
                                  ══ GND sensores ══ GND encoders
```

Los valores 5,5 V / 5,0 V / 6,0 V y 8–10 A salen de `cad/params.py`. **No se
define aquí el modelo, la corriente ni la protección térmica de cada etapa de
regulación**: quedan como pendientes de selección y medición.

La batería 2S se deduce de los umbrales `aviso_bateria_v = 7,2 V` y
`corte_potencia_v = 7,0 V`. La química, capacidad, conector y fusible no están
definidos en el repositorio: **verificar con la batería real**.

## 3. Mapa de pines de la ESP32-S3

| GPIO | Función | Observaciones |
|---:|---|---|
| 0 | TB6612 BIN2 | Pin de *strapping*: no forzar durante el arranque. `STBY` bajo mantiene los motores apagados. |
| 1 | Encoder rueda izquierda | Entrada de 3,3 V; acondicionar si el encoder entrega 5 V. |
| 2 | Encoder rueda derecha | Entrada de 3,3 V; acondicionar si el encoder entrega 5 V. |
| 3 | ADC de batería | Divisor 100 kΩ / 33 kΩ; ver §7. Es pin de *strapping*: comprobar que el divisor no altera el arranque normal. |
| 4–13, 15–18 | Cámara OV3660 | Reservados para `CAMERA_MODEL_ESP32S3_EYE`; no reasignar. |
| 14 | TB6612 AIN2 | Dirección motor izquierdo. |
| 21 | TB6612 AIN1 | Dirección motor izquierdo. |
| 38 | TB6612 BIN1 | Dirección motor derecho. |
| 39 | FC-51 (DO) | Entrada de 3,3 V; el FC-51 se alimenta a 5 V y su salida se acondiciona. |
| 40 | PCA9685 OE | Activo en bajo; *pull-up* a 3,3 V para dejarlo deshabilitado al arrancar. |
| 41 | I²C SDA | PCA9685, MPU-6050 y OLED. |
| 42 | I²C SCL | PCA9685, MPU-6050 y OLED. |
| 43 | Libre | UART o fin de carrera, si se necesita. |
| 44 | Libre | UART o fin de carrera, si se necesita. |
| 45 | Reservado por *strapping* | **No usar.** |
| 46 | TB6612 STBY | *Pull-down*; debe estar bajo durante el arranque. Es pin de *strapping*: verificar el arranque con el circuito real. |
| 47 | TB6612 PWMA | PWM motor izquierdo. |
| 48 | TB6612 PWMB | PWM motor derecho. |
| 19, 20 | USB | **No usar** para otra función. |
| 26–32 | Flash | **No usar.** |
| 33–37 | PSRAM | **Prohibido.** |

Conflictos de función a revisar en banco:

- **GPIO0, GPIO3, GPIO45 y GPIO46** son pines de *strapping* en la ESP32-S3.
  El proyecto usa GPIO0 (BIN2), GPIO3 (ADC) y GPIO46 (STBY); GPIO45 queda
  reservado. Verificar que el cableado no impide el arranque normal.
- **GPIO39–42** se usan para FC-51, `OE` e I²C, pero en la ESP32-S3 también
  corresponden a JTAG. La carga se hace por USB; si se necesita depurador JTAG,
  revisar el conflicto antes de conectar.
- **GPIO19/20** son USB; **GPIO26–32** son flash y **GPIO33–37** son PSRAM.
  No reasignar.

## 4. TB6612FNG y motores TT 48:1

| TB6612 | Conectar a | Notas |
|---|---|---|
| `VCC` | 3,3 V | Alimentación lógica. No meter 5 V en los GPIO de la ESP32. |
| `VM` | 5,5 V (riel de motores) | Alimentación de potencia del puente. |
| `GND` | Masa común | Incluir también el GND lógico. |
| `STBY` | GPIO46 + *pull-down* | Bajo = puente apagado. Debe quedar bajo al arrancar. |
| `AIN1` | GPIO21 | Dirección del motor izquierdo. |
| `AIN2` | GPIO14 | Dirección del motor izquierdo. |
| `PWMA` | GPIO47 | PWM del motor izquierdo. |
| `BIN1` | GPIO38 | Dirección del motor derecho. |
| `BIN2` | GPIO0 | Dirección del motor derecho; pin de *strapping*. |
| `PWMB` | GPIO48 | PWM del motor derecho. |
| `AO1`, `AO2` | Motor TT izquierdo | La polaridad invierte el sentido; comprobar en banco. |
| `BO1`, `BO2` | Motor TT derecho | La polaridad invierte el sentido; comprobar en banco. |
| `GND` | Masa común | Repetir la unión de potencia junto a los motores. |

Notas:

- El TB6612 no alimenta encoders ni servos. Los encoders van a 3,3 V y a los
  GPIO1/2; los servos, al PCA9685.
- La corriente de arranque y de bloqueo de los TT 48:1 no está medida. Ajustar
  el límite de corriente de la fuente y comprobar la temperatura del TB6612.
- La asignación “izquierda/derecha” debe confirmarse físicamente. Si un motor
  gira al revés, corregir la polaridad del motor o el signo en firmware; **no**
  cambiar los pines definidos sin actualizar `AGENTS.md` y el firmware.

## 5. Encoders HC-020K / F249

| Encoder | VCC | GND | OUT A | OUT B |
|---|---|---|---|---|
| Rueda izquierda | 3,3 V | Masa común | GPIO1 | No conectar |
| Rueda derecha | 3,3 V | Masa común | GPIO2 | No conectar |

- El firmware usa **una sola señal por rueda** (GPIO1 y GPIO2). El canal B
  queda sin usar.
- Si el módulo exige 5 V, alimentarlo a 5 V pero **acondicionar la salida A a
  3,3 V** antes del GPIO. No conectar nunca 5 V directos a la ESP32.
- Comprobar si el módulo incorpora *pull-up*; si no, añadirlo a 3,3 V. El valor
  no está definido en `cad/params.py`: medir y documentar.
- `TRACCION.pulsos_por_vuelta_rueda = 960` es un valor teórico (20 ranuras × 48
  de reducción). **Calibrar** contando pulsos reales antes de usarlo en
  odometría.

## 6. PCA9685 y servos

| PCA9685 | Conectar a | Notas |
|---|---|---|
| `VCC` | 3,3 V | Lógica y *pull-ups* I²C a 3,3 V. |
| `GND` | Masa común | También el GND de los servos. |
| `SDA` | GPIO41 | I²C. |
| `SCL` | GPIO42 | I²C. |
| `OE` | GPIO40 + *pull-up* a 3,3 V | Activo en bajo; alto = salidas deshabilitadas al arrancar. |
| `V+` | 6,0 V, 8–10 A | Riel externo de servos; **no** desde la ESP32. |
| Canales PWM | Servos | Asignación propuesta en la tabla siguiente. |

| Canal propuesto | Servo | Función | Par (`params.py`) | Alimentación |
|---:|---|---|---:|---|
| 0 | Servo posicional 15 kg·cm | Torreta / guiñada | 15,0 kg·cm | 6,0 V |
| 1 | Servo digital metálico 35 kg·cm | Hombro | 35,0 kg·cm | 6,0 V |
| 2 | DS3225 | Codo | 25,0 kg·cm | 6,0 V |
| 3 | MG996R | Muñeca | 11,0 kg·cm | 6,0 V |
| 4 | MG90S | Pinza | 2,2 kg·cm | 6,0 V |
| 5 | SG90 | Inclinación de cámara | 1,8 kg·cm | **5,0 V** |

> La asignación de canales es una **propuesta de montaje**, no una cota del
> CAD. El firmware de `Mecanismo` debe fijarla y mantenerla sincronizada con
> esta tabla. Si se cambia, actualizar ambos.

Puntos críticos:

- El **SG90** figura en `params.py` con `alimentacion_v = 5,0 V`, mientras que
  el riel general de servos es de 6,0 V. Alimentarlo desde el riel de 5,0 V
  (no desde el regulador de la placa) y llevar solo la señal desde el canal 5
  del PCA9685, con masa común. Si se conecta al `V+` de 6,0 V, verificar la
  hoja del servo real: **no está aprobado por `params.py`**.
- El PCA9685 tiene un solo `V+`; no mezclar servos de 6,0 V y de 5,0 V en ese
  terminal. El SG90 va aparte.
- Poner **470 µF** en el riel de servos, cerca del PCA9685.
- Los pulsos del PCA9685 son de 3,3 V porque `VCC = 3,3 V`. No alimentar `VCC`
  a 5 V si se quiere mantener la lógica a 3,3 V.
- Medir la corriente real de cada servo y del conjunto; el valor 8–10 A es la
  previsión de diseño, no una medición.

## 7. FC-51, MPU-6050, OLED y cámara

### FC-51

| FC-51 | Conectar a | Notas |
|---|---|---|
| `VCC` | 5,0 V (riel de lógica) | El sensor trabaja a 5 V. |
| `GND` | Masa común | |
| `DO` | GPIO39, **con divisor/adaptador a 3,3 V** | No conectar directo: la salida alta es de 5 V. |
| `AO` | No usar | El proyecto usa la salida digital. |

Ajustar el potenciómetro del FC-51 con la pelota azul y la superficie reales.
Medir la tensión de `DO` en alto y en bajo; anotar en `docs/pruebas.md`. El
divisor concreto no está definido en `cad/params.py`.

### MPU-6050

| MPU-6050 | Conectar a | Notas |
|---|---|---|
| `VCC` | 3,3 V | No 5 V en la lógica. |
| `GND` | Masa común | |
| `SDA` | GPIO41 | Compartido con PCA9685 y OLED. |
| `SCL` | GPIO42 | Compartido con PCA9685 y OLED. |
| `AD0` / `INT` | No asignados | Verificar la dirección I²C con un escáner; no inventar la dirección. |

### OLED 0,96"

| OLED | Conectar a | Notas |
|---|---|---|
| `VCC` | 3,3 V | |
| `GND` | Masa común | |
| `SDA` | GPIO41 | |
| `SCL` | GPIO42 | |
| Dirección | Verificar con escáner I²C | No está fijada en `cad/params.py`. |

El bus I²C es compartido: PCA9685, MPU-6050 y OLED deben tener direcciones
distintas. Comprobar las *pull-ups* del bus; si hay varias placas con
*pull-up*, medir la resistencia equivalente y retirar las sobrantes si el bus
queda demasiado cargado.

### Cámara OV3660

- Se usa el mapa `CAMERA_MODEL_ESP32S3_EYE`: GPIO4–13 y 15–18 quedan
  reservados. No reasignar esos pines.
- Alimentación de 3,3 V y conector FFC según el módulo real. **No** alimentar
  la cámara a 5 V.
- El FOV, la orientación de la lente y la sujeción del módulo **no constan** en
  `cad/params.py`: medir con la cámara real antes de fijar la pose de visión.
- El SG90 de inclinación se alimenta a 5,0 V; su señal viene del PCA9685.

## 8. Divisor de batería (GPIO3)

`cad/params.py` define `divisor_r1_kohm = 100` y `divisor_r2_kohm = 33`.
Con el divisor en la parte baja:

```text
V_GPIO3 = V_bateria × 33 / (100 + 33)
```

| Batería | Tensión en GPIO3 | Uso |
|---:|---:|---|
| 8,4 V | 2,084 V | Batería llena (2S) |
| 7,4 V | 1,836 V | Nominal (2S) |
| 7,2 V | 1,786 V | Aviso (`aviso_bateria_v`) |
| 7,0 V | 1,737 V | Corte (`corte_potencia_v`) |

- Verificar la tolerancia de las resistencias y calibrar la lectura ADC con un
  multímetro. La tensión real de la batería se mide en el conector, no en el
  GPIO.
- No conectar la batería directa al GPIO3.
- La química y la capacidad de la batería siguen pendientes de definir.

## 9. Puesta en marcha y verificación en banco

Orden recomendado. **No** conectar motores ni servos en los primeros pasos.

1. **Inspección visual:** revisar soldaduras, polaridades, hilos pelados y
   puentes. Comprobar continuidad y ausencia de cortes entre rieles.
2. **Rieles sin carga:** alimentar con fuente limitada en corriente; medir
   5,5 V (motores), 5,0 V (lógica) y 6,0 V (servos). Ajustar antes de conectar
   cargas.
3. **Lógica:** medir 3,3 V en la ESP32. Con el firmware de prueba, comprobar que
   `STBY` está bajo y `OE` alto antes de habilitar nada.
4. **I²C:** escanear el bus con PCA9685, MPU-6050 y OLED conectados. Anotar las
   direcciones reales. Si el bus no responde, revisar *pull-ups* y masa.
5. **Un motor a la vez:** conectar el motor izquierdo, probar ambos sentidos y
   contar los pulsos del encoder. Repetir con el derecho. Ajustar la polaridad
   o el signo en firmware.
6. **Servos uno a uno:** centrar cada servo antes de montar el brazo. Medir la
   corriente en vacío y con carga. No conectar los cinco a la vez hasta
   comprobar el riel y el consumo.
7. **FC-51:** medir `DO` en alto y en bajo con la pelota y la superficie reales;
   ajustar el umbral. Verificar que el GPIO39 nunca supera 3,3 V.
8. **ADC de batería:** comparar la lectura del ADC con el multímetro en dos o
   tres puntos y anotar el factor de calibración.
9. **Cámara:** comprobar que inicia, que el FFC está bien insertado y medir el
   FOV/orientación reales. Ajustar la inclinación nominal (26,64° de diseño)
   solo después de medir.
10. **Registro:** anotar cada medición, fallo y cambio en `docs/pruebas.md` y en
    `tests/resultados/`. No dar por bueno un valor no medido.

## 10. Pendientes eléctricos de verificación física

| ID | Pendiente |
|---|---|
| E-01 | Batería real: química, capacidad, conector, fusible y autonomía. |
| E-02 | Etapas de regulación 5,5 V / 5,0 V / 6,0 V: modelo, corriente, térmica y protecciones. |
| E-03 | Corriente de arranque y bloqueo de los TT 48:1; temperatura del TB6612. |
| E-04 | Niveles y *pull-ups* de los encoders HC-020K / F249. |
| E-05 | Nivel alto real de `DO` del FC-51 y divisor/adaptador a 3,3 V. |
| E-06 | *Pull-up* de `OE`, estado real de `STBY`/`OE` y efecto de los pines de *strapping* GPIO0/3/46 durante el arranque. |
| E-07 | Riel de servos a 6,0 V y 8–10 A; SG90 a 5,0 V; consumo real de cada servo. |
| E-08 | Direcciones I²C y *pull-ups* del bus compartido. |
| E-09 | Calibración del divisor 100 kΩ / 33 kΩ y del ADC. |
| E-10 | Pinout, FOV y sujeción del módulo OV3660. |
| E-11 | Paro de emergencia físico y corte del riel de potencia. |
| E-12 | Conectores, sección de cable y alivio de tensión para el montaje final. |

Los 10 pendientes mecánicos del CAD están en
`tests/resultados/validacion_cad.md` y en `docs/montaje.md`.

## 11. Resumen para el compañero de montaje

- No conectar nada a 5 V que vaya a un GPIO.
- No alimentar servos desde la ESP32.
- Dejar `STBY` bajo y `OE` alto al arrancar.
- Probar primero la lógica, después un motor, después un servo.
- Medir y anotar; no sustituir una medición por una suposición.
- Si algo no encaja, detenerse y registrar la diferencia antes de forzar.
