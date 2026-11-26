"""
Sistema Integral de Gestión - Software FJ (Modo Interactivo)
============================================================
Permite al usuario ingresar clientes, servicios y reservas por consola.
Mantiene POO, validaciones, excepciones y logging.

Ejecutar:  python main.py
"""

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from functools import wraps
from typing import Any, Callable

# ============================================================
# 1. CONFIGURACIÓN DE LOGS
# ============================================================
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "sistema.log")
LOG_FORMATO = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_FECHA = "%Y-%m-%d %H:%M:%S"


def configurar_logger() -> logging.Logger:
    os.makedirs(LOG_DIR, exist_ok=True)
    logger = logging.getLogger("SoftwareFJ")
    logger.setLevel(logging.DEBUG)
    if logger.handlers:
        return logger

    formatter = logging.Formatter(LOG_FORMATO, datefmt=LOG_FECHA)

    archivo = logging.FileHandler(LOG_FILE, encoding="utf-8")
    archivo.setLevel(logging.DEBUG)
    archivo.setFormatter(formatter)

    consola = logging.StreamHandler()
    consola.setLevel(logging.WARNING)   # solo avisos/errores en consola
    consola.setFormatter(formatter)

    logger.addHandler(archivo)
    logger.addHandler(consola)
    return logger


log = configurar_logger()


# ============================================================
# 2. EXCEPCIONES PERSONALIZADAS
# ============================================================
class SoftwareFJError(Exception):
    """Base de todas las excepciones del sistema."""


class DatosInvalidosError(SoftwareFJError):
    """Datos con formato o contenido inválido."""


class ParametrosFaltantesError(SoftwareFJError):
    """Faltan parámetros obligatorios."""


class OperacionNoPermitidaError(SoftwareFJError):
    """Operación no permitida por el estado actual."""


class ServicioNoDisponibleError(SoftwareFJError):
    """Servicio no disponible en este momento."""


class ReservaInvalidaError(SoftwareFJError):
    """Reserva con parámetros inconsistentes."""


class CalculoInconsistenteError(SoftwareFJError):
    """Cálculo con resultados inválidos."""


class CancelacionUsuario(SoftwareFJError):
    """El usuario canceló la operación (Ctrl+C o 'q')."""


# ============================================================
# 3. DECORADOR DE LOGGING
# ============================================================
def loguear_operacion(nombre: str) -> Callable:
    def decorador(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                resultado = func(*args, **kwargs)
                return resultado
            except SoftwareFJError as e:
                log.error(f"[{nombre}] Error de dominio: {e}")
                return None
            except Exception as e:
                log.critical(f"[{nombre}] Error inesperado: {e}", exc_info=True)
                return None
        return wrapper
    return decorador


# ============================================================
# 4. VALIDADORES
# ============================================================
class Validador:
    @staticmethod
    def texto_obligatorio(valor: Any, campo: str, min_len: int = 1) -> str:
        if valor is None or not str(valor).strip():
            raise ParametrosFaltantesError(f"'{campo}' es obligatorio.")
        texto = str(valor).strip()
        if len(texto) < min_len:
            raise DatosInvalidosError(
                f"'{campo}' debe tener al menos {min_len} caracteres."
            )
        return texto

    @staticmethod
    def numero_positivo(valor: Any, campo: str) -> float:
        if valor is None:
            raise ParametrosFaltantesError(f"'{campo}' es obligatorio.")
        try:
            numero = float(valor)
        except (TypeError, ValueError) as e:
            raise DatosInvalidosError(f"'{campo}' debe ser numérico.") from e
        if numero <= 0:
            raise DatosInvalidosError(f"'{campo}' debe ser mayor que cero.")
        return numero

    @staticmethod
    def documento(valor: Any) -> str:
        texto = Validador.texto_obligatorio(valor, "documento")
        if not texto.isdigit() or len(texto) < 6:
            raise DatosInvalidosError(
                "El documento debe ser numérico y tener al menos 6 dígitos."
            )
        return texto

    @staticmethod
    def email(valor: Any) -> str:
        texto = Validador.texto_obligatorio(valor, "email")
        if "@" not in texto or "." not in texto.split("@")[-1]:
            raise DatosInvalidosError(f"Email inválido: {texto}")
        return texto.lower()

    @staticmethod
    def telefono(valor: Any) -> str:
        texto = Validador.texto_obligatorio(valor, "teléfono")
        if not texto.isdigit() or len(texto) < 7:
            raise DatosInvalidosError(
                "El teléfono debe ser numérico y tener al menos 7 dígitos."
            )
        return texto


# ============================================================
# 5. UTILIDADES DE ENTRADA POR CONSOLA
# ============================================================
def pedir(prompt: str, permitir_vacio: bool = False) -> str:
    """Pide un texto al usuario. Ctrl+C o 'q' cancelan la operación."""
    try:
        valor = input(prompt).strip()
    except (KeyboardInterrupt, EOFError):
        print()
        raise CancelacionUsuario("Operación cancelada por el usuario.")
    if valor.lower() == "q":
        raise CancelacionUsuario("Operación cancelada por el usuario.")
    if not valor and not permitir_vacio:
        raise ParametrosFaltantesError("El campo no puede estar vacío.")
    return valor


def pedir_int(prompt: str, minimo: int | None = None,
              maximo: int | None = None) -> int:
    """Pide un entero con reintentos controlados."""
    texto = pedir(prompt)
    try:
        numero = int(texto)
    except ValueError as e:
        raise DatosInvalidosError(f"'{texto}' no es un número entero.") from e
    if minimo is not None and numero < minimo:
        raise DatosInvalidosError(f"El valor debe ser ≥ {minimo}.")
    if maximo is not None and numero > maximo:
        raise DatosInvalidosError(f"El valor debe ser ≤ {maximo}.")
    return numero


def pedir_float(prompt: str, minimo: float | None = None) -> float:
    texto = pedir(prompt)
    try:
        numero = float(texto)
    except ValueError as e:
        raise DatosInvalidosError(f"'{texto}' no es un número válido.") from e
    if minimo is not None and numero <= minimo:
        raise DatosInvalidosError(f"El valor debe ser mayor que {minimo}.")
    return numero


def pedir_si_no(prompt: str) -> bool:
    while True:
        try:
            resp = pedir(f"{prompt} (s/n): ").lower()
            if resp in ("s", "si", "sí", "y", "yes"):
                return True
            if resp in ("n", "no"):
                return False
            print("  ⚠️  Responde 's' o 'n'.")
        except CancelacionUsuario:
            raise
        except SoftwareFJError as e:
            print(f"  ⚠️  {e}")


# ============================================================
# 6. ENTIDADES DEL DOMINIO
# ============================================================
class EntidadSistema(ABC):
    _contador = 0

    def __init__(self) -> None:
        EntidadSistema._contador += 1
        self._id = EntidadSistema._contador

    @property
    def id(self) -> int:
        return self._id

    @abstractmethod
    def describir(self) -> str: ...

    def __str__(self) -> str:
        return self.describir()


class Cliente(EntidadSistema):
    def __init__(self, nombre: str, documento: str, email: str, telefono: str) -> None:
        super().__init__()
        self._nombre = Validador.texto_obligatorio(nombre, "nombre", min_len=3)
        self._documento = Validador.documento(documento)
        self._email = Validador.email(email)
        self._telefono = Validador.telefono(telefono)

    @property
    def nombre(self): return self._nombre
    @property
    def documento(self): return self._documento
    @property
    def email(self): return self._email
    @property
    def telefono(self): return self._telefono

    def describir(self) -> str:
        return (
            f"Cliente #{self.id} | {self._nombre} | Doc: {self._documento} "
            f"| Email: {self._email} | Tel: {self._telefono}"
        )


class Servicio(EntidadSistema, ABC):
    IVA = 0.19

    def __init__(self, nombre: str, precio_base: float, disponible: bool = True) -> None:
        super().__init__()
        self._nombre = Validador.texto_obligatorio(nombre, "nombre servicio")
        self._precio_base = Validador.numero_positivo(precio_base, "precio base")
        self._disponible = bool(disponible)

    @property
    def nombre(self): return self._nombre
    @property
    def precio_base(self): return self._precio_base
    @property
    def disponible(self): return self._disponible

    @disponible.setter
    def disponible(self, valor: bool) -> None:
        self._disponible = bool(valor)

    @abstractmethod
    def calcular_costo(self, horas: float, **kwargs) -> float: ...

    @abstractmethod
    def validar_parametros(self, **kwargs) -> bool: ...

    def _verificar_disponibilidad(self) -> None:
        if not self._disponible:
            raise ServicioNoDisponibleError(
                f"Servicio '{self._nombre}' no disponible."
            )

    def _horas_validas(self, horas: float) -> float:
        return Validador.numero_positivo(horas, "horas")

    def calcular_costo_con_impuestos(
        self, horas: float, impuesto: float = IVA
    ) -> float:
        return round(self.calcular_costo(horas) * (1 + impuesto), 2)

    def calcular_costo_con_descuento(self, horas: float, descuento: float) -> float:
        if not 0 <= descuento <= 1:
            raise DatosInvalidosError("El descuento debe estar entre 0 y 1.")
        return round(self.calcular_costo(horas) * (1 - descuento), 2)

    def calcular_costo_total(
        self, horas: float, impuesto: float = IVA, descuento: float = 0.0
    ) -> float:
        if not 0 <= descuento <= 1:
            raise DatosInvalidosError("El descuento debe estar entre 0 y 1.")
        return round(
            self.calcular_costo(horas) * (1 - descuento) * (1 + impuesto), 2
        )


class ReservaSala(Servicio):
    def __init__(self, nombre, precio_base, capacidad: int = 10, disponible=True):
        super().__init__(nombre, precio_base, disponible)
        self._capacidad = int(Validador.numero_positivo(capacidad, "capacidad"))

    @property
    def capacidad(self): return self._capacidad

    def validar_parametros(self, **kwargs) -> bool:
        personas = kwargs.get("personas", 1)
        if personas <= 0:
            raise DatosInvalidosError("El número de personas debe ser positivo.")
        if personas > self._capacidad:
            raise ReservaInvalidaError(
                f"Sala admite {self._capacidad} personas, se pidieron {personas}."
            )
        return True

    def calcular_costo(self, horas: float, **kwargs) -> float:
        self._verificar_disponibilidad()
        horas = self._horas_validas(horas)
        personas = kwargs.get("personas", 1)
        self.validar_parametros(personas=personas)
        recargo = max(0, personas - 5) * self._precio_base * 0.05
        costo = round(self._precio_base * horas + recargo, 2)
        if costo <= 0:
            raise CalculoInconsistenteError("Costo inválido.")
        return costo

    def describir(self) -> str:
        return (
            f"ReservaSala #{self.id} - {self._nombre} | Cap: {self._capacidad} "
            f"| ${self._precio_base}/h | Disponible: {self._disponible}"
        )


class AlquilerEquipo(Servicio):
    def __init__(self, nombre, precio_base, tipo_equipo="General", disponible=True):
        super().__init__(nombre, precio_base, disponible)
        self._tipo_equipo = Validador.texto_obligatorio(tipo_equipo, "tipo equipo")

    @property
    def tipo_equipo(self): return self._tipo_equipo

    def validar_parametros(self, **kwargs) -> bool:
        cantidad = kwargs.get("cantidad", 1)
        if cantidad <= 0:
            raise DatosInvalidosError("La cantidad debe ser positiva.")
        if cantidad > 20:
            raise ReservaInvalidaError("Máximo 20 equipos por reserva.")
        return True

    def calcular_costo(self, horas: float, **kwargs) -> float:
        self._verificar_disponibilidad()
        horas = self._horas_validas(horas)
        cantidad = kwargs.get("cantidad", 1)
        self.validar_parametros(cantidad=cantidad)
        descuento = 0.10 if cantidad >= 5 else 0.0
        costo = round(self._precio_base * horas * cantidad * (1 - descuento), 2)
        if costo <= 0:
            raise CalculoInconsistenteError("Costo inválido.")
        return costo

    def describir(self) -> str:
        return (
            f"AlquilerEquipo #{self.id} - {self._nombre} | Tipo: {self._tipo_equipo} "
            f"| ${self._precio_base}/h | Disponible: {self._disponible}"
        )


class AsesoriaEspecializada(Servicio):
    NIVELES = {"basico": 1.0, "intermedio": 1.3, "avanzado": 1.6}

    def __init__(self, nombre, precio_base, area="General", disponible=True):
        super().__init__(nombre, precio_base, disponible)
        self._area = Validador.texto_obligatorio(area, "área")

    @property
    def area(self): return self._area

    def validar_parametros(self, **kwargs) -> bool:
        nivel = kwargs.get("nivel", "basico")
        if nivel not in self.NIVELES:
            raise DatosInvalidosError(f"Nivel inválido: {nivel}")
        return True

    def calcular_costo(self, horas: float, **kwargs) -> float:
        self._verificar_disponibilidad()
        horas = self._horas_validas(horas)
        nivel = kwargs.get("nivel", "basico")
        self.validar_parametros(nivel=nivel)
        costo = round(self._precio_base * horas * self.NIVELES[nivel], 2)
        if costo <= 0:
            raise CalculoInconsistenteError("Costo inválido.")
        return costo

    def describir(self) -> str:
        return (
            f"AsesoriaEspecializada #{self.id} - {self._nombre} | Área: {self._area} "
            f"| ${self._precio_base}/h | Disponible: {self._disponible}"
        )


class EstadoReserva:
    PENDIENTE = "PENDIENTE"
    CONFIRMADA = "CONFIRMADA"
    CANCELADA = "CANCELADA"
    PROCESADA = "PROCESADA"


class Reserva(EntidadSistema):
    def __init__(self, cliente: Cliente, servicio: Servicio,
                 horas: float, **kwargs) -> None:
        super().__init__()
        if not isinstance(cliente, Cliente):
            raise ParametrosFaltantesError("Cliente inválido.")
        if not isinstance(servicio, Servicio):
            raise ParametrosFaltantesError("Servicio inválido.")
        self._cliente = cliente
        self._servicio = servicio
        self._horas = Validador.numero_positivo(horas, "horas")
        self._parametros_extra = kwargs
        self._estado = EstadoReserva.PENDIENTE
        self._costo_total: float | None = None
        log.info(f"Reserva #{self.id} creada (PENDIENTE).")

    @property
    def cliente(self): return self._cliente
    @property
    def servicio(self): return self._servicio
    @property
    def horas(self): return self._horas
    @property
    def estado(self): return self._estado
    @property
    def costo_total(self): return self._costo_total

    def confirmar(self) -> bool:
        try:
            if self._estado != EstadoReserva.PENDIENTE:
                raise OperacionNoPermitidaError(
                    f"No se puede confirmar en estado {self._estado}."
                )
            if not self._servicio.disponible:
                raise ServicioNoDisponibleError(
                    f"Servicio '{self._servicio.nombre}' no disponible."
                )
            self._costo_total = self._servicio.calcular_costo(
                self._horas, **self._parametros_extra
            )
            if self._costo_total <= 0:
                raise CalculoInconsistenteError("Costo total ≤ 0.")
            self._estado = EstadoReserva.CONFIRMADA
            log.info(f"Reserva #{self.id} confirmada. Costo: ${self._costo_total}")
            return True
        except SoftwareFJError as e:
            log.error(f"Reserva #{self.id} no confirmada: {e}")
            raise
        except Exception as e:
            log.critical(f"Error inesperado en reserva #{self.id}: {e}")
            raise SoftwareFJError(f"Error inesperado: {e}") from e

    def cancelar(self, motivo: str = "No especificado") -> bool:
        try:
            if self._estado in (EstadoReserva.CANCELADA, EstadoReserva.PROCESADA):
                raise OperacionNoPermitidaError(
                    f"No se puede cancelar en estado {self._estado}."
                )
            self._estado = EstadoReserva.CANCELADA
            log.info(f"Reserva #{self.id} cancelada. Motivo: {motivo}")
            return True
        except SoftwareFJError as e:
            log.error(f"Error al cancelar reserva #{self.id}: {e}")
            raise

    def procesar(self) -> bool:
        try:
            if self._estado != EstadoReserva.CONFIRMADA:
                raise OperacionNoPermitidaError(
                    f"Solo CONFIRMADAS se procesan (actual: {self._estado})."
                )
            self._estado = EstadoReserva.PROCESADA
            log.info(f"Reserva #{self.id} procesada.")
            return True
        except SoftwareFJError as e:
            log.error(f"Error al procesar reserva #{self.id}: {e}")
            raise

    def describir(self) -> str:
        costo = f"${self._costo_total}" if self._costo_total else "N/A"
        return (
            f"Reserva #{self.id} | {self._cliente.nombre} "
            f"| {self._servicio.nombre} | {self._horas}h "
            f"| {self._estado} | {costo}"
        )


# ============================================================
# 7. GESTOR PRINCIPAL
# ============================================================
class SistemaFJ:
    def __init__(self) -> None:
        self.clientes: list[Cliente] = []
        self.servicios: list[Servicio] = []
        self.reservas: list[Reserva] = []
        log.info("SistemaFJ inicializado.")

    @loguear_operacion("Registrar cliente")
    def registrar_cliente(self, nombre, documento, email, telefono) -> Cliente | None:
        cliente = Cliente(nombre, documento, email, telefono)
        if any(c.documento == cliente.documento for c in self.clientes):
            raise DatosInvalidosError(
                f"Ya existe un cliente con documento {cliente.documento}."
            )
        self.clientes.append(cliente)
        log.info(f"Cliente registrado: {cliente.describir()}")
        return cliente

    @loguear_operacion("Registrar servicio")
    def registrar_servicio(self, servicio: Servicio) -> Servicio | None:
        if not isinstance(servicio, Servicio):
            raise DatosInvalidosError("Objeto no es un Servicio válido.")
        if any(s.nombre.lower() == servicio.nombre.lower() for s in self.servicios):
            raise DatosInvalidosError(f"Servicio duplicado: '{servicio.nombre}'")
        self.servicios.append(servicio)
        log.info(f"Servicio registrado: {servicio.describir()}")
        return servicio

    @loguear_operacion("Crear reserva")
    def crear_reserva(self, cliente, servicio, horas, **kwargs) -> Reserva | None:
        reserva = Reserva(cliente, servicio, horas, **kwargs)
        self.reservas.append(reserva)
        log.info(f"Reserva creada: {reserva.describir()}")
        return reserva

    def resumen(self) -> None:
        log.info("=" * 60)
        log.info(f"Clientes: {len(self.clientes)} | "
                 f"Servicios: {len(self.servicios)} | "
                 f"Reservas: {len(self.reservas)}")
        log.info("=" * 60)


# ============================================================
# 8. INTERFAZ DE CONSOLA (menús y flujos)
# ============================================================
class ConsolaFJ:
    """Interfaz de usuario por consola. Cada acción pide los datos al usuario."""

    def __init__(self) -> None:
        self.sistema = SistemaFJ()

    # ---------- Menú principal ----------
    def iniciar(self) -> None:
        self._banner()
        while True:
            try:
                opcion = self._menu_principal()
                if opcion == "1":
                    self._flujo_crear_cliente()
                elif opcion == "2":
                    self._flujo_crear_servicio()
                elif opcion == "3":
                    self._flujo_crear_reserva()
                elif opcion == "4":
                    self._flujo_gestionar_reserva()
                elif opcion == "5":
                    self._flujo_listar()
                elif opcion == "6":
                    self._flujo_calcular_costos()
                elif opcion == "0":
                    self._despedida()
                    break
                else:
                    print("  ⚠️  Opción inválida. Intenta de nuevo.")
            except CancelacionUsuario as e:
                print(f"\n  ℹ️  {e} Volviendo al menú...\n")
            except KeyboardInterrupt:
                self._despedida()
                break

    def _banner(self) -> None:
        print("\n" + "=" * 60)
        print("   SISTEMA DE GESTIÓN - SOFTWARE FJ")
        print("   (Escribe 'q' en cualquier prompt para cancelar)")
        print("=" * 60)

    def _menu_principal(self) -> str:
        print("\n--- MENÚ PRINCIPAL ---")
        print("  1. Registrar cliente")
        print("  2. Registrar servicio")
        print("  3. Crear reserva")
        print("  4. Confirmar / Cancelar / Procesar reserva")
        print("  5. Listar todo")
        print("  6. Calcular costos (con IVA / descuento)")
        print("  0. Salir")
        return pedir("  Elige una opción: ")

    def _despedida(self) -> None:
        print("\n" + "=" * 60)
        self.sistema.resumen()
        print("  👋 Gracias por usar Software FJ. Revisa logs/sistema.log")
        print("=" * 60 + "\n")

    # ---------- Flujo: crear cliente ----------
    def _flujo_crear_cliente(self) -> None:
        print("\n--- NUEVO CLIENTE ---")
        try:
            nombre = pedir("  Nombre completo: ")
            documento = pedir("  Documento (≥6 dígitos): ")
            email = pedir("  Email: ")
            telefono = pedir("  Teléfono (≥7 dígitos): ")
        except SoftwareFJError as e:
            print(f"  ❌ Error de entrada: {e}")
            return

        cliente = self.sistema.registrar_cliente(nombre, documento, email, telefono)
        if cliente:
            print(f"  ✅ {cliente.describir()}")
        else:
            print("  ❌ No se pudo registrar el cliente. Revisa el mensaje de error arriba.")

    # ---------- Flujo: crear servicio ----------
    def _flujo_crear_servicio(self) -> None:
        print("\n--- NUEVO SERVICIO ---")
        print("  Tipos disponibles:")
        print("    1. Reserva de sala")
        print("    2. Alquiler de equipo")
        print("    3. Asesoría especializada")

        try:
            tipo = pedir("  Elige el tipo (1/2/3): ")
            nombre = pedir("  Nombre del servicio: ")
            precio = pedir_float("  Precio base por hora ($): ", minimo=0)

            if tipo == "1":
                cap = pedir_int("  Capacidad de la sala (personas): ", minimo=1)
                servicio = ReservaSala(nombre, precio, capacidad=cap)
            elif tipo == "2":
                tipo_eq = pedir("  Tipo de equipo (ej. Proyector, Laptop): ")
                servicio = AlquilerEquipo(nombre, precio, tipo_equipo=tipo_eq)
            elif tipo == "3":
                area = pedir("  Área de la asesoría (ej. Tecnología, Legal): ")
                servicio = AsesoriaEspecializada(nombre, precio, area=area)
            else:
                print("  ⚠️  Tipo inválido. Cancelando creación.")
                return
        except SoftwareFJError as e:
            print(f"  ❌ Error de entrada: {e}")
            return

        registrado = self.sistema.registrar_servicio(servicio)
        if registrado:
            print(f"  ✅ {registrado.describir()}")
        else:
            print("  ❌ No se pudo registrar el servicio.")

    # ---------- Flujo: crear reserva ----------
    def _flujo_crear_reserva(self) -> None:
        print("\n--- NUEVA RESERVA ---")
        if not self.sistema.clientes:
            print("  ⚠️  Primero registra al menos un cliente.")
            return
        if not self.sistema.servicios:
            print("  ⚠️  Primero registra al menos un servicio.")
            return

        try:
            cliente = self._elegir_cliente()
            servicio = self._elegir_servicio()
            horas = pedir_float("  Horas de uso: ", minimo=0)
            extras = self._pedir_extras(servicio)
        except SoftwareFJError as e:
            print(f"  ❌ Error de entrada: {e}")
            return

        reserva = self.sistema.crear_reserva(cliente, servicio, horas, **extras)
        if reserva:
            print(f"  ✅ {reserva.describir()}")
            if pedir_si_no("  ¿Deseas confirmarla ahora?"):
                self._intentar(lambda: reserva.confirmar(),
                               "Reserva confirmada.",
                               "No se pudo confirmar la reserva.")

    def _pedir_extras(self, servicio: Servicio) -> dict:
        """Pide los parámetros particulares según el tipo de servicio."""
        extras: dict = {}
        if isinstance(servicio, ReservaSala):
            extras["personas"] = pedir_int(
                "  N° de personas que usarán la sala: ", minimo=1
            )
        elif isinstance(servicio, AlquilerEquipo):
            extras["cantidad"] = pedir_int(
                "  Cantidad de equipos a alquilar: ", minimo=1, maximo=20
            )
        elif isinstance(servicio, AsesoriaEspecializada):
            print("  Niveles: basico / intermedio / avanzado")
            nivel = pedir("  Nivel de la asesoría: ").lower()
            if nivel not in AsesoriaEspecializada.NIVELES:
                raise DatosInvalidosError(
                    f"Nivel inválido. Debe ser: {list(AsesoriaEspecializada.NIVELES)}"
                )
            extras["nivel"] = nivel
        return extras

    # ---------- Flujo: gestionar reserva ----------
    def _flujo_gestionar_reserva(self) -> None:
        print("\n--- GESTIONAR RESERVA ---")
        if not self.sistema.reservas:
            print("  ⚠️  No hay reservas creadas.")
            return

        reserva = self._elegir_reserva()
        print(f"  Estado actual: {reserva.estado}")

        print("  1. Confirmar")
        print("  2. Cancelar")
        print("  3. Procesar")
        try:
            accion = pedir("  Elige acción (1/2/3): ")
        except SoftwareFJError as e:
            print(f"  ❌ {e}")
            return

        if accion == "1":
            self._intentar(lambda: reserva.confirmar(),
                           f"Reserva confirmada. Costo: ${reserva.costo_total}",
                           "No se pudo confirmar la reserva.")
        elif accion == "2":
            try:
                motivo = pedir("  Motivo de cancelación: ", permitir_vacio=True)
            except SoftwareFJError:
                motivo = "No especificado"
            self._intentar(lambda: reserva.cancelar(motivo),
                           "Reserva cancelada.",
                           "No se pudo cancelar la reserva.")
        elif accion == "3":
            self._intentar(lambda: reserva.procesar(),
                           "Reserva procesada.",
                           "No se pudo procesar la reserva.")
        else:
            print("  ⚠️  Acción inválida.")

    # ---------- Flujo: calcular costos sobrecargados ----------
    def _flujo_calcular_costos(self) -> None:
        print("\n--- CALCULAR COSTOS (variantes sobrecargadas) ---")
        if not self.sistema.servicios:
            print("  ⚠️  Primero registra al menos un servicio.")
            return
        try:
            servicio = self._elegir_servicio()
            horas = pedir_float("  Horas: ", minimo=0)
        except SoftwareFJError as e:
            print(f"  ❌ {e}")
            return

        try:
            base = servicio.calcular_costo(horas)
            iva = servicio.calcular_costo_con_impuestos(horas)
            print(f"  💰 Costo base:          ${base}")
            print(f"  💰 Costo con IVA (19%): ${iva}")
            if pedir_si_no("  ¿Aplicar descuento?"):
                try:
                    desc = pedir_float("    Descuento (0 a 1, ej. 0.10 = 10%): ")
                    costo_desc = servicio.calcular_costo_con_descuento(horas, desc)
                    total = servicio.calcular_costo_total(horas, descuento=desc)
                    print(f"  💰 Costo con descuento: ${costo_desc}")
                    print(f"  💰 Total (IVA+desc):    ${total}")
                except SoftwareFJError as e:
                    print(f"  ❌ {e}")
        except SoftwareFJError as e:
            print(f"  ❌ No se pudo calcular el costo: {e}")

    # ---------- Flujo: listar ----------
    def _flujo_listar(self) -> None:
        print("\n--- LISTADOS ---")
        print("  1. Clientes")
        print("  2. Servicios")
        print("  3. Reservas")
        print("  4. Todo")
        try:
            op = pedir("  ¿Qué deseas listar? (1/2/3/4): ")
        except SoftwareFJError as e:
            print(f"  ❌ {e}")
            return

        def _mostrar(lista, titulo):
            print(f"\n  {titulo}:")
            if not lista:
                print("    (vacío)")
            for item in lista:
                print(f"    • {item.describir()}")

        if op in ("1", "4"):
            _mostrar(self.sistema.clientes, "CLIENTES")
        if op in ("2", "4"):
            _mostrar(self.sistema.servicios, "SERVICIOS")
        if op in ("3", "4"):
            _mostrar(self.sistema.reservas, "RESERVAS")
        if op not in ("1", "2", "3", "4"):
            print("  ⚠️  Opción inválida.")

    # ---------- Helpers de selección ----------
    def _elegir_cliente(self) -> Cliente:
        print("\n  Clientes disponibles:")
        for i, c in enumerate(self.sistema.clientes, 1):
            print(f"    {i}. {c.nombre} (Doc: {c.documento})")
        idx = pedir_int("  Elige número de cliente: ",
                        minimo=1, maximo=len(self.sistema.clientes))
        return self.sistema.clientes[idx - 1]

    def _elegir_servicio(self) -> Servicio:
        print("\n  Servicios disponibles:")
        for i, s in enumerate(self.sistema.servicios, 1):
            print(f"    {i}. {s.nombre} (${s.precio_base}/h)")
        idx = pedir_int("  Elige número de servicio: ",
                        minimo=1, maximo=len(self.sistema.servicios))
        return self.sistema.servicios[idx - 1]

    def _elegir_reserva(self) -> Reserva:
        print("\n  Reservas existentes:")
        for i, r in enumerate(self.sistema.reservas, 1):
            print(f"    {i}. {r.describir()}")
        idx = pedir_int("  Elige número de reserva: ",
                        minimo=1, maximo=len(self.sistema.reservas))
        return self.sistema.reservas[idx - 1]

    # ---------- Helper de "intentar y mostrar resultado" ----------
    @staticmethod
    def _intentar(accion: Callable[[], Any], mensaje_ok: str,
                  mensaje_error: str) -> None:
        try:
            accion()
            print(f"  ✅ {mensaje_ok}")
        except SoftwareFJError as e:
            print(f"  ❌ {mensaje_error}")
            print(f"     Detalle: {e}")


# ============================================================
# 9. PUNTO DE ENTRADA
# ============================================================
if __name__ == "__main__":
    try:
        ConsolaFJ().iniciar()
    except Exception as fatal:
        log.critical(f"Error fatal no controlado: {fatal}", exc_info=True)
        print(f"\n❌ Error fatal: {fatal}. Revisa logs/sistema.log")