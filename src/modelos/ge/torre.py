import math

from .soldado import Soldado


class Torre:
    """Defensive tower attached to a selected GE candidate (max 3 soldiers)."""

    CAPACIDAD_MAXIMA = 3  # Occupants plus confirmed reservations.

    def __init__(self, altura, beta, radio_vigilancia=0.0):
        """Create a tower with height, beta and optional surveillance radius cap."""
        for nombre, valor in (("altura", altura), ("beta", beta), ("radio_vigilancia", radio_vigilancia)):
            if (
                not isinstance(valor, (int, float))
                or isinstance(valor, bool)
                or not math.isfinite(valor)
                or valor < 0
            ):
                raise ValueError(f"{nombre} debe ser finito y no negativo")
        self.altura = altura
        self.soldados = []
        self.beta = beta
        # Combat range is capped by Rv so soldiers cannot snipe across the whole map.
        self.radio_vigilancia = radio_vigilancia
        self.reservas = 0
        # Track reservation ownership, not just a counter, so an unrelated soldier
        # cannot consume a slot reserved for another movement/flight.
        self._soldados_reservados = set()

    def alcance_efectivo(self, soldado: Soldado):
        """Compute Ref = Rbase * (1 + beta * height), capped by tower Rv when set."""
        ref = soldado.alcance_base * (1 + self.beta * self.altura)
        if self.radio_vigilancia > 0:
            return min(ref, self.radio_vigilancia)
        return ref

    def cupos_libres(self):
        """Return free slots after occupants and confirmed reservations."""
        return self.CAPACIDAD_MAXIMA - len(self.soldados) - self.reservas

    def reservar(self, soldados_a_llegar: list[Soldado]):
        """Reserve slots for incoming soldiers if capacity allows."""
        if not isinstance(soldados_a_llegar, (list, tuple)) or not soldados_a_llegar:
            return False
        if any(not isinstance(soldado, Soldado) for soldado in soldados_a_llegar):
            return False
        if len(set(soldados_a_llegar)) != len(soldados_a_llegar):
            return False
        if any(
            soldado in self.soldados or soldado in self._soldados_reservados
            for soldado in soldados_a_llegar
        ):
            return False
        if len(self.soldados) + self.reservas + len(soldados_a_llegar) > self.CAPACIDAD_MAXIMA:
            return False

        self._soldados_reservados.update(soldados_a_llegar)
        self.reservas = len(self._soldados_reservados)
        return True

    def agregar_soldado(self, soldado: Soldado, tiempo_llegada=None):
        """Add a soldier only if this exact soldier owns a confirmed reservation."""
        if not isinstance(soldado, Soldado):
            raise TypeError("solo se pueden agregar instancias de Soldado")
        if soldado in self.soldados:
            raise ValueError("el soldado ya ocupa esta torre")
        if soldado not in self._soldados_reservados:
            raise ValueError("el soldado no tiene una reserva confirmada en esta torre")
        if len(self.soldados) >= self.CAPACIDAD_MAXIMA:
            raise ValueError("la torre alcanzo su capacidad maxima")

        self._soldados_reservados.remove(soldado)
        self.reservas = len(self._soldados_reservados)
        soldado.en_transito = False
        soldado.tiempo_llegada = tiempo_llegada
        self.soldados.append(soldado)

    def retirar_soldado(self, soldado: Soldado):
        """Remove a soldier from the tower garrison."""
        if soldado in self.soldados:
            self.soldados.remove(soldado)
            soldado.tiempo_llegada = None
            return True
        return False
