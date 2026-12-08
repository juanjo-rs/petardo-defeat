import math

from modelos.arista import Arista
from modelos.vertice import Vertice


class AristaGE(Arista):
    """Elevated-graph edge with foot/moto times and optional bridge state."""

    def __init__(
        self,
        vertice_inicio,
        vertice_fin,
        habilitado,
        id,
        tiempo_pie,
        tiempo_moto,
        tiempo_reconstruccion,
        resistencia_max,
        resistencia_actual,
        personas_reconstruccion,
        es_puente=False,
    ):
        """Create a GE edge with foot/moto times and optional bridge data."""
        if not isinstance(vertice_inicio, Vertice) or not isinstance(vertice_fin, Vertice):
            raise TypeError("los extremos de AristaGE deben ser vertices")
        if vertice_inicio is vertice_fin or vertice_inicio.id == vertice_fin.id:
            raise ValueError("AristaGE no puede conectar un vertice consigo mismo")
        if not isinstance(habilitado, bool):
            raise ValueError("habilitado debe ser booleano")
        if not isinstance(es_puente, bool):
            raise ValueError("es_puente debe ser booleano")
        if not isinstance(id, (str, int)) or isinstance(id, bool) or (isinstance(id, str) and not id.strip()):
            raise ValueError("id de arista debe ser texto o entero no vacio")

        tiempos = {"tiempo_pie": tiempo_pie, "tiempo_moto": tiempo_moto}
        medios_validos = 0
        for nombre, valor in tiempos.items():
            if valor is None:
                continue
            if (
                not isinstance(valor, (int, float))
                or isinstance(valor, bool)
                or not math.isfinite(valor)
                or valor <= 0
            ):
                raise ValueError(f"{nombre} debe ser finito y positivo cuando el medio esta permitido")
            medios_validos += 1
        if medios_validos == 0:
            raise ValueError("la arista debe permitir al menos un medio de desplazamiento")

        if es_puente:
            if not isinstance(resistencia_max, int) or isinstance(resistencia_max, bool) or resistencia_max <= 0:
                raise ValueError("resistencia_max debe ser un entero positivo")
            if (
                not isinstance(resistencia_actual, int)
                or isinstance(resistencia_actual, bool)
                or resistencia_actual <= 0
                or resistencia_actual > resistencia_max
            ):
                raise ValueError("resistencia_actual debe ser un entero positivo no mayor que resistencia_max")
            if (
                not isinstance(tiempo_reconstruccion, (int, float))
                or isinstance(tiempo_reconstruccion, bool)
                or not math.isfinite(tiempo_reconstruccion)
                or tiempo_reconstruccion <= 0
            ):
                raise ValueError("tiempo_reconstruccion debe ser finito y positivo")
            if (
                not isinstance(personas_reconstruccion, int)
                or isinstance(personas_reconstruccion, bool)
                or personas_reconstruccion <= 0
            ):
                raise ValueError("personas_reconstruccion debe ser un entero positivo")

        super().__init__(vertice_inicio, vertice_fin, habilitado)
        self.id = id
        self.es_puente = es_puente
        self.tiempo_pie = tiempo_pie
        self.tiempo_moto = tiempo_moto
        self.tiempo_reconstruccion = tiempo_reconstruccion
        self.resistencia_max = resistencia_max
        self.resistencia_actual = resistencia_actual
        self.personas_reconstruccion = personas_reconstruccion
        self.tiempo_restante_reconstruccion = 0.0
        self.en_reconstruccion = False

    def desgastar_puente(self, medio: str) -> bool:
        """Reduce bridge resistance after a motorcycle crossing."""
        if not self.es_puente or not self.habilitado or medio != "moto":
            return False

        self.resistencia_actual -= 1
        if self.resistencia_actual <= 0:
            self.resistencia_actual = 0
            self.habilitado = False
            self.tiempo_restante_reconstruccion = self.tiempo_reconstruccion
            return True
        return False

    def avanzar_reconstruccion(self, dt: float) -> bool:
        """Advance reconstruction timer; return True when rebuilt."""
        if not isinstance(dt, (int, float)) or isinstance(dt, bool) or not math.isfinite(dt) or dt < 0:
            raise ValueError("dt de reconstruccion debe ser finito y no negativo")
        if not self.en_reconstruccion:
            return False

        self.tiempo_restante_reconstruccion -= dt
        if self.tiempo_restante_reconstruccion <= 1e-10:
            self.tiempo_restante_reconstruccion = 0.0
            self.resistencia_actual = self.resistencia_max
            self.habilitado = True
            self.en_reconstruccion = False
            return True
        return False
