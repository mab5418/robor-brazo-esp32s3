# -*- coding: utf-8 -*-
"""Parámetros únicos del proyecto (Plan v4 aprobado).

Unidades: milímetros (mm), gramos (g), grados (``°``) y kg·cm para par.

Regla del repositorio: ningún módulo CAD ni el firmware debe contener
medidas "mágicas". Toda cota geométrica sale de este archivo y toda
modificación debe justificarse con un cálculo (ver ``AGENTS.md``).

.. note::
   Las masas son **estimaciones de diseño** hasta realizar el pesaje real de
   las piezas impresas. Los valores medidos se anotarán en
   ``docs/pruebas.md``.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot, pi, sin, radians

# ---------------------------------------------------------------------------
# Constantes de decisión
# ---------------------------------------------------------------------------

HOLGURA_MINIMA_HUECO = 4.0
"""Holgura radial mínima exigida entre pelota y hueco (mm)."""

MARGEN_PAR_MINIMO = 2.0
"""Relación mínima par disponible / par estático exigido."""

TOLERANCIA_RECOGIDA = 3.0
"""Desviación admitida entre el centro de la pelota y su radio (mm)."""

TOLERANCIA_SUELO = 1.5
"""Penetración admitida de la pelota en el suelo durante la recogida (mm)."""

HOLGURA_MINIMA_PINZA = 2.0
"""Holgura radial mínima entre la pinza cerrada y el hueco de Ø70 (mm)."""

MARGEN_MINIMO_PLACA = 20.0
"""Material mínimo entre un hueco y el borde de la placa del arco (mm)."""


# ---------------------------------------------------------------------------
# Misión: pelota y arco
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Pelota:
    """Pelota de ráquetbol azul."""

    diametro: float = 57.0
    masa_g: float = 50.0
    color: str = "azul"

    @property
    def radio(self) -> float:
        return self.diametro / 2.0


@dataclass(frozen=True)
class Arco:
    """Pórtico vertical de prueba medido en ``imagen (1).png``.

    El hueco inferior es el grande (Ø100) y el superior el pequeño (Ø70).
    La placa es un elemento de ensayo: no forma parte del robot. Sus cotas
    permiten comprobar alcance, despeje y colisiones sin ambigüedad.
    """

    hueco_inferior_diametro: float = 100.0
    hueco_superior_diametro: float = 70.0
    altura_centro_inferior: float = 430.0
    separacion_centros: float = 110.0
    espesores_tabla_prueba: tuple = (3.0, 10.0, 20.0)
    #: Geometría de la placa y del pórtico de ensayo.
    ancho_placa: float = 300.0
    borde_inferior_placa: float = 350.0
    borde_superior_placa: float = 600.0
    espesor_placa: float = 3.0
    ancho_poste: float = 20.0
    profundidad_poste: float = 20.0
    largo_pata: float = 180.0
    ancho_pata: float = 70.0
    altura_pata: float = 12.0
    holgura_robot: float = 25.0

    @property
    def altura_centro_superior(self) -> float:
        return self.altura_centro_inferior + self.separacion_centros

    @property
    def radio_hueco_inferior(self) -> float:
        return self.hueco_inferior_diametro / 2.0

    @property
    def radio_hueco_superior(self) -> float:
        return self.hueco_superior_diametro / 2.0

    @property
    def margen_radial_inferior(self) -> float:
        return self.radio_hueco_inferior - PELOTA.radio

    @property
    def margen_radial_superior(self) -> float:
        return self.radio_hueco_superior - PELOTA.radio

    @property
    def separacion_bordes_huecos(self) -> float:
        """Material entre el borde superior del hueco inferior y el inferior del superior."""
        return (
            self.separacion_centros
            - self.radio_hueco_inferior
            - self.radio_hueco_superior
        )

    @property
    def alto_placa(self) -> float:
        return self.borde_superior_placa - self.borde_inferior_placa

    @property
    def y_postes(self) -> float:
        """Distancia del centro a la línea media de cada poste (mm)."""
        return self.ancho_placa / 2.0 - self.ancho_poste / 2.0

    @property
    def margen_inferior_placa(self) -> float:
        return (
            self.altura_centro_inferior
            - self.radio_hueco_inferior
            - self.borde_inferior_placa
        )

    @property
    def margen_superior_placa(self) -> float:
        return (
            self.borde_superior_placa
            - self.altura_centro_superior
            - self.radio_hueco_superior
        )

    def z_hueco(self, nombre: str) -> float:
        """Altura del centro de un hueco: ``INFERIOR`` o ``SUPERIOR``."""
        if nombre.upper() == "INFERIOR":
            return self.altura_centro_inferior
        if nombre.upper() == "SUPERIOR":
            return self.altura_centro_superior
        raise ValueError(f"Hueco desconocido: {nombre}")

    def radio_hueco(self, nombre: str) -> float:
        """Radio de un hueco: ``INFERIOR`` o ``SUPERIOR``."""
        if nombre.upper() == "INFERIOR":
            return self.radio_hueco_inferior
        if nombre.upper() == "SUPERIOR":
            return self.radio_hueco_superior
        raise ValueError(f"Hueco desconocido: {nombre}")


# ---------------------------------------------------------------------------
# Chasis y tracción
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Chasis:
    """Chasis diferencial de placas.

    Se puede fabricar en cartón-trupan de 3 mm con encastres o imprimir en 3D.
    Las cotas de motor y componentes son **envolventes de diseño** hasta
    verificarlas con las piezas reales.
    """

    largo: float = 220.0
    ancho: float = 148.0
    alto_interior: float = 42.0
    espesor_placa: float = 3.0
    #: Ruedas reales del equipo: Ø70 × 30 mm (antes Ø65 × 26 mm).
    #: Cálculo: el eje del motor sube a r = 35 mm (antes 32,5 mm) dentro del
    #: chasis; placas, hombro (110 mm) y rueda loca no cambian. Ancho total
    #: 148 + 2·(30 + 3) = 214 mm < 250 mm del cubo de guardado.
    rueda_diametro: float = 70.0
    rueda_ancho: float = 30.0
    altura_eje_hombro: float = 110.0
    #: Borde inferior de la placa base sobre el suelo.
    altura_placa_inferior: float = 12.0
    #: Holgura lateral entre el chasis y la rueda.
    holgura_rueda: float = 3.0
    #: Rueda loca delantera (soporta el brazo extendido hacia el arco).
    rueda_loca_diametro: float = 24.0
    rueda_loca_ancho: float = 10.0
    rueda_loca_x: float = 122.0
    #: Envolvente del motor TT 48:1 (verificar con la pieza real).
    motor_largo: float = 70.0
    motor_ancho: float = 46.0
    motor_alto: float = 19.0
    motor_eje_diametro: float = 5.5
    motor_eje_largo: float = 10.0
    motor_eje_offset_x: float = 20.0
    motor_separacion_tornillos: float = 20.0
    motor_tornillo_diametro: float = 3.2
    holgura_motor_rueda: float = 2.0
    #: Encastres de cartón.
    ancho_encastre: float = 12.0
    holgura_encastre: float = 0.2
    separacion_encastres: float = 40.0
    #: Impresión 3D.
    espesor_pared_impresa: float = 2.4
    tolerancia_impresion: float = 0.25

    @property
    def altura_placa_superior(self) -> float:
        """Altura del borde inferior de la placa superior."""
        return (
            self.altura_placa_inferior
            + 2.0 * self.espesor_placa
            + self.alto_interior
        )

    @property
    def radio_rueda(self) -> float:
        return self.rueda_diametro / 2.0

    @property
    def via_ruedas(self) -> float:
        """Distancia entre los centros de las dos ruedas motrices."""
        return self.ancho + self.rueda_ancho + 2.0 * self.holgura_rueda

    @property
    def y_rueda(self) -> float:
        return self.via_ruedas / 2.0

    @property
    def ancho_total(self) -> float:
        return self.via_ruedas + self.rueda_ancho

    @property
    def altura_eje_rueda(self) -> float:
        return self.radio_rueda

    @property
    def y_motor(self) -> float:
        """Centro lateral de la envolvente del motor TT."""
        return (
            self.ancho / 2.0
            + self.holgura_rueda
            - self.holgura_motor_rueda
            - self.motor_ancho / 2.0
        )

    @property
    def motor_y_interior(self) -> float:
        return self.y_motor - self.motor_ancho / 2.0

    @property
    def largo_total(self) -> float:
        """Longitud con la rueda loca delantera incluida."""
        return self.rueda_loca_x + self.rueda_loca_diametro / 2.0 + self.largo / 2.0

    @property
    def alto_total_sin_brazo(self) -> float:
        """Altura del chasis con el collar del acople, sin el brazo."""
        return max(
            self.altura_eje_hombro,
            self.altura_placa_superior + self.espesor_placa,
            self.altura_eje_hombro
            + BRAZO.radio_hombro
            + BRAZO.eje_hombro_radio,
        )


@dataclass(frozen=True)
class BandejaElectronica:
    """Bandeja superior para ESP32, drivers, IMU y OLED.

    La torreta del brazo atraviesa la bandeja por un orificio central.
    """

    largo: float = 200.0
    ancho: float = 120.0
    alto: float = 25.0
    x: float = 0.0
    y: float = 0.0
    separacion_standoffs: float = 20.0
    diametro_standoff: float = 6.0
    altura_standoff: float = 5.0


@dataclass(frozen=True)
class Componente:
    """Envolvente estimada de un componente electrónico."""

    nombre: str
    largo: float
    ancho: float
    alto: float
    x: float
    y: float


@dataclass(frozen=True)
class Traccion:
    """Conjunto motriz y odometría."""

    rueda_diametro: float = 70.0  # igual que CHASIS.rueda_diametro
    relacion_motor: float = 48.0
    #: Pulsos por vuelta de rueda: 20 ranuras × 48 de reducción.
    #: Valor teórico pendiente de calibración experimental (``docs/calibracion.md``).
    pulsos_por_vuelta_rueda: float = 960.0

    @property
    def metros_por_pulso(self) -> float:
        return pi * self.rueda_diametro / 1000.0 / self.pulsos_por_vuelta_rueda

    def velocidad_mps(self, rpm: float) -> float:
        """Velocidad lineal de la rueda a partir de su velocidad angular."""
        return rpm * pi * self.rueda_diametro / 1000.0 / 60.0


@dataclass(frozen=True)
class Control:
    """Lazo proporcional documentado para firmware y defensa."""

    referencias_rpm: tuple = (30.0, 60.0)
    periodo_muestreo_ms: int = 100
    kp_inicial: float = 4.0          # cuentas PWM por RPM
    pwm_maximo: int = 255
    watchdog_ms: int = 500


# ---------------------------------------------------------------------------
# Brazo, poses y pinza
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Brazo:
    """Brazo planar de dos eslabones con muñeca independiente.

    Convención de ángulos (grados):

    * ``q1``: hombro, medido desde +X (adelante) hacia +Z (arriba).
    * ``q2``: codo, **negativo** cuando el antebrazo baja respecto al brazo.
      El límite se aplica al valor absoluto: ``-145 <= q2 <= 0``.
    * ``q3``: muñeca, relativa al antebrazo.

    La torreta gira el plano del brazo alrededor de Z.
    """

    altura_eje_hombro: float = 110.0
    eslabon_hombro_codo: float = 230.0
    eslabon_codo_muneca: float = 230.0
    distancia_muneca_centro_pelota: float = 65.0
    limite_hombro: tuple = (-15.0, 150.0)
    limite_codo: tuple = (-145.0, 0.0)
    limite_muneca: tuple = (-90.0, 90.0)
    limite_torreta: tuple = (-90.0, 90.0)
    #: Envolventes de los eslabones (mm).
    ancho_eslabon: float = 22.0
    espesor_eslabon: float = 12.0
    radio_eslabon: float = 11.0
    ancho_antebrazo: float = 18.0
    espesor_antebrazo: float = 10.0
    radio_antebrazo: float = 9.0
    radio_hombro: float = 18.0
    radio_codo: float = 15.0
    radio_muneca: float = 12.0
    espesor_disco_hombro: float = 20.0
    eje_hombro_radio: float = 4.0
    #: Torreta y horquilla del hombro.
    torre_radio: float = 24.0
    yugo_ancho: float = 46.0
    yugo_espesor: float = 6.0
    yugo_alto: float = 20.0
    #: Ángulos de plegado medidos por optimización (torreta, hombro, codo, muñeca).
    #: El plegado se valida con el bounding box real en ``cad/validar.py``.
    angulos_plegado: tuple = (133.5, 146.5, -145.0, -83.0)
    # Masas estimadas (kg → g) hasta el pesaje real.
    masa_eslabon_g: float = 120.0
    masa_servo_codo_g: float = 60.0
    masa_distal_g: float = 210.0     # muñeca + pinza + pelota + tornillería

    @property
    def alcance_maximo(self) -> float:
        return self.eslabon_hombro_codo + self.eslabon_codo_muneca

    @property
    def momento_codo_kgcm(self) -> float:
        """Par estático en el codo con el antebrazo horizontal (peor caso)."""
        return (
            self.masa_eslabon_g / 1000.0 * (self.eslabon_codo_muneca / 20.0)
            + self.masa_distal_g / 1000.0 * (self.eslabon_codo_muneca / 10.0)
        )

    @property
    def momento_hombro_kgcm(self) -> float:
        """Par estático en el hombro con el brazo extendido (peor caso)."""
        l1 = self.eslabon_hombro_codo
        l2 = self.eslabon_codo_muneca
        return (
            self.masa_eslabon_g / 1000.0 * (l1 / 20.0)
            + self.masa_servo_codo_g / 1000.0 * (l1 / 10.0)
            + self.masa_eslabon_g / 1000.0 * ((l1 + l2 / 2.0) / 10.0)
            + self.masa_distal_g / 1000.0 * ((l1 + l2) / 10.0)
        )


@dataclass(frozen=True)
class Pose:
    """Pose de depósito o recogida expresada en el plano del brazo.

    ``x_hombro`` es la distancia horizontal entre el eje del hombro y la
    muñeca; ``altura_muneca`` se mide desde el suelo.
    """

    nombre: str
    x_hombro: float
    altura_muneca: float
    angulo_pinza: float
    descripcion: str = ""


@dataclass(frozen=True)
class Pinza:
    """Pinza de mordazas cóncavas para Ø57 mm, accionada por MG90S."""

    apertura_agarre: float = 59.0
    apertura_completa: float = 75.0
    apertura_liberacion: float = 63.0
    radio_concavo: float = 30.0
    espesor_mordaza: float = 2.5
    radio_exterior_liberacion: float = 32.5
    almohadilla: float = 1.0
    #: Geometría de la palma, mordazas y servo.
    largo_palma: float = 35.0
    ancho_palma: float = 40.0
    alto_palma: float = 20.0
    altura_mordaza: float = 10.0
    largo_mordaza: float = 50.0
    servo_largo: float = 23.0
    servo_ancho: float = 12.0
    servo_alto: float = 29.0
    brazo_servo: float = 15.0
    coef_friccion: float = 0.5


@dataclass(frozen=True)
class Plegado:
    """Restricción de volumen del robot guardado.

    Configuración aprobada en la etapa 2: **el chasis se guarda sin el brazo**.
    El brazo de 2 × 230 mm es un módulo separado que se acopla en el hombro
    mediante un acople rápido. El cubo de 250 mm se aplica al chasis; el brazo
    montado se reporta como comprobación informativa, no como configuración de
    guardado.
    """

    cubo: float = 250.0
    tolerancia: float = 0.5
    incluye_brazo: bool = False
    configuracion: str = "chasis con brazo desmontado por acople rápido"


@dataclass(frozen=True)
class AcopleRapido:
    """Acople desmontable del brazo en el eje del hombro.

    La brida del brazo (radio 18 mm, espesor 6 mm) entra en un collar de
    apriete del chasis (radio exterior 22 mm, juego 0,2 mm). Un tornillo M3
    (Ø3,2 mm) aprieta el collar. Todas las cotas se derivan de parámetros ya
    existentes: radio del disco del hombro, espesor de la horquilla, diámetro
    del tornillo de motor y holgura de encastre.
    """

    activo: bool = True

    @property
    def juego(self) -> float:
        return CHASIS.holgura_encastre

    @property
    def brida_radio(self) -> float:
        return BRAZO.radio_hombro

    @property
    def brida_radio_exterior(self) -> float:
        return BRAZO.radio_hombro + BRAZO.eje_hombro_radio

    @property
    def brida_espesor(self) -> float:
        return BRAZO.yugo_espesor

    @property
    def eje_diametro(self) -> float:
        """Eje del hombro con juego deslizante respecto al alojamiento."""
        return 2.0 * BRAZO.eje_hombro_radio - 2.0 * self.juego

    @property
    def pasador_diametro(self) -> float:
        return CHASIS.motor_tornillo_diametro

    @property
    def y_acople(self) -> float:
        """Centro de la brida, sobre la cara exterior de la horquilla."""
        return BRAZO.yugo_ancho / 2.0 + BRAZO.yugo_espesor

    @property
    def y_inicio_eje(self) -> float:
        return BRAZO.espesor_disco_hombro / 2.0

    @property
    def longitud_eje(self) -> float:
        return self.y_acople + self.brida_espesor / 2.0 - self.y_inicio_eje

    @property
    def y_centro_eje(self) -> float:
        return self.y_inicio_eje + self.longitud_eje / 2.0


# ---------------------------------------------------------------------------
# Servos y alimentación
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Servo:
    modelo: str
    funcion: str
    par_kgcm: float
    alimentacion_v: float
    tipo: str


@dataclass(frozen=True)
class Alimentacion:
    """Rieles previstos (no alimentar servos desde la ESP32)."""

    riel_servos_v: float = 6.0
    corriente_servos_a: float = 9.0
    riel_motores_v: float = 5.5
    logica_v: float = 5.0
    aviso_bateria_v: float = 7.2
    corte_potencia_v: float = 7.0
    divisor_r1_kohm: float = 100.0
    divisor_r2_kohm: float = 33.0


# ---------------------------------------------------------------------------
# Instancias del proyecto
# ---------------------------------------------------------------------------

PELOTA = Pelota()
ARCO = Arco()
CHASIS = Chasis()
TRACCION = Traccion()
CONTROL = Control()
BRAZO = Brazo()
PINZA = Pinza()
PLEGADO = Plegado()
ACOPLE = AcopleRapido()
ALIMENTACION = Alimentacion()
BANDEJA = BandejaElectronica()

COMPONENTES = (
    Componente("ESP32-S3 CAM", 65.0, 30.0, 12.0, -65.0, 0.0),
    Componente("TB6612FNG", 20.0, 20.0, 5.0, -15.0, -45.0),
    Componente("PCA9685", 25.0, 25.0, 5.0, 20.0, -45.0),
    Componente("MPU-6050", 20.0, 15.0, 3.0, 60.0, -45.0),
    Componente("OLED 0.96\"", 27.0, 27.0, 4.0, 60.0, 45.0),
)

SERVOS = {
    "hombro": Servo(
        "Servo digital metálico 35 kg·cm",
        "Elevar y descender el brazo",
        35.0,
        6.0,
        "posicional 180°",
    ),
    "codo": Servo(
        "DS3225",
        "Articular el codo",
        25.0,
        6.0,
        "posicional 180°",
    ),
    "muneca": Servo(
        "MG996R",
        "Orientar la pinza",
        11.0,
        6.0,
        "posicional",
    ),
    "pinza": Servo(
        "MG90S",
        "Abrir y cerrar las mordazas",
        2.2,
        6.0,
        "posicional",
    ),
    "torreta": Servo(
        "Servo posicional 15 kg·cm",
        "Guiñada del brazo",
        15.0,
        6.0,
        "posicional 180°",
    ),
    "camara": Servo(
        "SG90",
        "Inclinar la cámara",
        1.8,
        5.0,
        "posicional",
    ),
}

POSES = {
    "RECOGIDA": Pose(
        "RECOGIDA",
        x_hombro=150.0,
        altura_muneca=55.0,
        angulo_pinza=-25.0,
        descripcion="Pinza inclinada hacia la pelota apoyada en el suelo",
    ),
    "TRANSPORTE": Pose(
        "TRANSPORTE",
        x_hombro=120.0,
        altura_muneca=250.0,
        angulo_pinza=0.0,
        descripcion="Pelota elevada y pinza horizontal",
    ),
    "HUECO_INFERIOR": Pose(
        "HUECO_INFERIOR",
        x_hombro=80.0,
        altura_muneca=ARCO.altura_centro_inferior,
        angulo_pinza=0.0,
        descripcion="Centro del aro de Ø100 mm",
    ),
    "HUECO_SUPERIOR": Pose(
        "HUECO_SUPERIOR",
        x_hombro=80.0,
        altura_muneca=ARCO.altura_centro_superior,
        angulo_pinza=0.0,
        descripcion="Centro del aro de Ø70 mm",
    ),
}


# ---------------------------------------------------------------------------
# Comprobaciones de coherencia
# ---------------------------------------------------------------------------


def distancia_hombro_muneca(pose: Pose) -> float:
    """Distancia recta entre el hombro y la muñeca en una pose dada."""
    dz = pose.altura_muneca - BRAZO.altura_eje_hombro
    return hypot(pose.x_hombro, dz)


def comprobar_coherencia() -> list[tuple[bool, str, str]]:
    """Valida que los parámetros sean geométrica y mecánicamente compatibles.

    Devuelve una lista de ``(correcto, criterio, detalle)``. No sustituye al
    estudio de cinemática y colisiones de la etapa 2.
    """
    resultados: list[tuple[bool, str, str]] = []

    # 1. La pelota debe entrar en ambos huecos con holgura suficiente.
    for nombre, diametro, margen in (
        ("inferior", ARCO.hueco_inferior_diametro, ARCO.margen_radial_inferior),
        ("superior", ARCO.hueco_superior_diametro, ARCO.margen_radial_superior),
    ):
        resultados.append(
            (
                margen >= HOLGURA_MINIMA_HUECO,
                f"Holgura en el hueco {nombre}",
                f"{margen:.1f} mm por lado (Ø{diametro:.0f} vs Ø{PELOTA.diametro:.0f}); "
                f"mínimo exigido {HOLGURA_MINIMA_HUECO:.1f} mm",
            )
        )

    # 2. Las poses de depósito deben quedar dentro del alcance del brazo.
    for clave in ("HUECO_INFERIOR", "HUECO_SUPERIOR"):
        pose = POSES[clave]
        distancia = distancia_hombro_muneca(pose)
        resultados.append(
            (
                distancia <= BRAZO.alcance_maximo,
                f"Alcance {clave.lower()}",
                f"{distancia:.1f} mm de {BRAZO.alcance_maximo:.0f} mm "
                f"(margen {BRAZO.alcance_maximo - distancia:.1f} mm)",
            )
        )

    # 3. En recogida, el centro de la pelota debe quedar a la altura de su radio.
    recogida = POSES["RECOGIDA"]
    z_centro = recogida.altura_muneca + BRAZO.distancia_muneca_centro_pelota * sin(
        radians(recogida.angulo_pinza)
    )
    desviacion = abs(z_centro - PELOTA.radio)
    resultados.append(
        (
            desviacion <= TOLERANCIA_RECOGIDA,
            "Altura de recogida",
            f"centro a {z_centro:.1f} mm frente a radio {PELOTA.radio:.1f} mm "
            f"(desviación {desviacion:.1f} mm)",
        )
    )

    # 4. El chasis, sin brazo, cabe en el cubo de 250 mm. El brazo de
    #    2 x 230 mm se guarda como módulo separado mediante el acople rápido.
    dimensiones_chasis = (
        CHASIS.largo_total,
        CHASIS.ancho_total,
        CHASIS.alto_total_sin_brazo,
    )
    mayor = max(dimensiones_chasis)
    resultados.append(
        (
            mayor <= PLEGADO.cubo,
            "Chasis dentro de 250 mm",
            f"configuración de guardado: chasis sin brazo; mayor dimensión "
            f"{mayor:.0f} mm de {PLEGADO.cubo:.0f} mm "
            f"({dimensiones_chasis[0]:.0f} x {dimensiones_chasis[1]:.0f} x "
            f"{dimensiones_chasis[2]:.0f}); el brazo montado se reporta aparte",
        )
    )

    # 5. El acople rápido debe existir y tener holgura de montaje.
    resultados.append(
        (
            ACOPLE.activo and ACOPLE.juego > 0.0,
            "Acople rápido del brazo",
            f"brida Ø{2.0 * ACOPLE.brida_radio:.0f} mm, collar "
            f"Ø{2.0 * ACOPLE.brida_radio_exterior:.0f} mm, eje "
            f"Ø{ACOPLE.eje_diametro:.1f} mm, juego {ACOPLE.juego:.1f} mm; "
            f"el brazo se guarda separado",
        )
    )

    # 6. La pinza liberada debe caber dentro del hueco superior.
    holgura_pinza = ARCO.radio_hueco_superior - PINZA.radio_exterior_liberacion
    resultados.append(
        (
            holgura_pinza >= HOLGURA_MINIMA_PINZA,
            "Pinza dentro del hueco Ø70",
            f"holgura radial {holgura_pinza:.1f} mm con radio exterior "
            f"{PINZA.radio_exterior_liberacion:.1f} mm; mínimo "
            f"{HOLGURA_MINIMA_PINZA:.1f} mm",
        )
    )

    # 7. La apertura debe agarrar la pelota sin llegar al máximo del servo.
    resultados.append(
        (
            PELOTA.diametro < PINZA.apertura_agarre < PINZA.apertura_completa,
            "Apertura de la pinza",
            f"agarre {PINZA.apertura_agarre:.0f} mm entre pelota "
            f"{PELOTA.diametro:.0f} mm y apertura completa "
            f"{PINZA.apertura_completa:.0f} mm",
        )
    )

    # 8. Los dos huecos deben quedar separados por material suficiente.
    resultados.append(
        (
            ARCO.separacion_bordes_huecos >= MARGEN_MINIMO_PLACA,
            "Separación entre huecos",
            f"{ARCO.separacion_bordes_huecos:.1f} mm de material entre bordes; "
            f"mínimo {MARGEN_MINIMO_PLACA:.1f} mm",
        )
    )

    # 9. La placa del arco debe tener material alrededor de cada hueco.
    for nombre, margen in (
        ("inferior", ARCO.margen_inferior_placa),
        ("superior", ARCO.margen_superior_placa),
    ):
        resultados.append(
            (
                margen >= MARGEN_MINIMO_PLACA,
                f"Margen de placa {nombre}",
                f"{margen:.1f} mm hasta el borde; mínimo {MARGEN_MINIMO_PLACA:.1f} mm",
            )
        )

    # 10. Margen de par en codo y hombro.
    for articulacion in ("codo", "hombro"):
        momento = (
            BRAZO.momento_codo_kgcm
            if articulacion == "codo"
            else BRAZO.momento_hombro_kgcm
        )
        par = SERVOS[articulacion].par_kgcm
        relacion = par / momento
        resultados.append(
            (
                relacion >= MARGEN_PAR_MINIMO,
                f"Margen de par en el {articulacion}",
                f"{par:.1f} kg·cm para {momento:.1f} kg·cm estáticos "
                f"(relación {relacion:.2f}; mínimo {MARGEN_PAR_MINIMO:.1f})",
            )
        )

    return resultados


def resumen() -> dict:
    """Diccionario con los valores clave, útil para documentos y CI."""
    return {
        "pelota_mm": PELOTA.diametro,
        "pelota_g": PELOTA.masa_g,
        "hueco_inferior_mm": ARCO.hueco_inferior_diametro,
        "hueco_superior_mm": ARCO.hueco_superior_diametro,
        "altura_inferior_mm": ARCO.altura_centro_inferior,
        "altura_superior_mm": ARCO.altura_centro_superior,
        "eslabon_mm": BRAZO.eslabon_hombro_codo,
        "alcance_mm": BRAZO.alcance_maximo,
        "hombro_mm": BRAZO.altura_eje_hombro,
        "chasis_largo_total_mm": round(CHASIS.largo_total, 1),
        "chasis_ancho_total_mm": round(CHASIS.ancho_total, 1),
        "cubo_mm": PLEGADO.cubo,
        "plegado_configuracion": PLEGADO.configuracion,
        "acople_rapido": ACOPLE.activo,
        "acople_eje_mm": round(ACOPLE.eje_diametro, 1),
        "referencias_rpm": CONTROL.referencias_rpm,
        "velocidad_baja_mps": round(TRACCION.velocidad_mps(CONTROL.referencias_rpm[0]), 4),
        "velocidad_alta_mps": round(TRACCION.velocidad_mps(CONTROL.referencias_rpm[1]), 4),
    }


if __name__ == "__main__":
    from sys import exit as _salir

    print("=" * 78)
    print("PARÁMETROS DEL ROBOT RECOGEPELOTAS ESP32-S3")
    print("=" * 78)
    print(f"Pelota ............... Ø{PELOTA.diametro:.0f} mm, {PELOTA.masa_g:.0f} g")
    print(f"Arco inferior ........ Ø{ARCO.hueco_inferior_diametro:.0f} mm a "
          f"{ARCO.altura_centro_inferior:.0f} mm")
    print(f"Arco superior ........ Ø{ARCO.hueco_superior_diametro:.0f} mm a "
          f"{ARCO.altura_centro_superior:.0f} mm")
    print(f"Brazo ................ {BRAZO.eslabon_hombro_codo:.0f} + "
          f"{BRAZO.eslabon_codo_muneca:.0f} mm (alcance {BRAZO.alcance_maximo:.0f} mm)")
    print(f"Referencias ......... " +
          " / ".join(f"{r:.0f} RPM" for r in CONTROL.referencias_rpm))
    print()

    fallos = 0
    for correcto, criterio, detalle in comprobar_coherencia():
        marca = "[ OK ]" if correcto else "[FALLA]"
        if not correcto:
            fallos += 1
        print(f"{marca} {criterio}: {detalle}")

    print()
    if fallos:
        print(f"{fallos} comprobación(es) fallida(s).")
        _salir(1)
    print("Todas las comprobaciones de parámetros pasaron.")
