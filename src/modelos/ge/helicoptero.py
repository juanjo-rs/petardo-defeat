import math

class Helicoptero:
    # A helicopter carries up to 4 soldiers between positions of the elevated graph (GE).
    # One operation = takeoff + every landing of the surplus distribution + the return to
    # the base if needed. It costs one fixed fee and consumes exactly one use.

    CAPACIDAD_MAXIMA = 4

    def __init__(self, id, velocidad: float, costo: float, usos_maximos: int, vertice_actual=None):
        """Create a helicopter with speed, cost, and maximum uses."""
        if not isinstance(id, (str, int)) or isinstance(id, bool) or (isinstance(id, str) and not id.strip()):
            raise ValueError("id de helicoptero debe ser texto o entero no vacio")
        if (
            not isinstance(velocidad, (int, float))
            or isinstance(velocidad, bool)
            or not math.isfinite(velocidad)
            or velocidad <= 0
        ):
            raise ValueError("la velocidad del helicoptero debe ser finita y positiva")
        if (
            not isinstance(costo, (int, float))
            or isinstance(costo, bool)
            or not math.isfinite(costo)
            or costo < 0
        ):
            raise ValueError("el costo del helicoptero debe ser finito y no negativo")
        if not isinstance(usos_maximos, int) or usos_maximos <= 0:
            raise ValueError("los usos maximos deben ser un entero positivo")
        self.id = id
        self.velocidad = velocidad
        self.costo = costo
        self.usos_maximos = usos_maximos
        self.usos_restantes = usos_maximos
        self.capacidad_maxima = self.CAPACIDAD_MAXIMA
        # If no vertex is given, GrafoGE.registrar_helicoptero places it at the base
        self.vertice_actual = vertice_actual
        self.en_vuelo = False
        self.soldados_abordo = []
        self.destino_actual = None
        self.tiempo_restante_tramo = 0.0
        # Pending stops of the current operation; the first one is the leg in progress
        self.plan_paradas = []
        # Slots reserved at destino_actual for this helicopter (only when it is a tower)
        self.reservas_destino = 0

    def esta_disponible(self) -> bool:
        """Return True if grounded and still has remaining uses."""
        return (not self.en_vuelo) and self.usos_restantes > 0

    def calcular_tiempo_vuelo(self, origen, destino) -> float:
        """Return Euclidean flight time between two GE vertices."""
        # Straight-line flight: Euclidean distance divided by the constant speed
        return origen._calcular_distancia(destino.coordenadas) / self.velocidad
