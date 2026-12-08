import math
from modelos.vertice import Vertice

TIPO_BASE = "base"
TIPO_CANDIDATO = "candidato a torre"
TIPO_TRANSITO = "transito"
TIPO_HELIPUERTO = "helipuerto"
TIPOS_POSICION = (TIPO_BASE, TIPO_CANDIDATO, TIPO_TRANSITO, TIPO_HELIPUERTO)


def normalizar_tipo_posicion(tipo_posicion):
    """Normalize and validate a GE position type string."""
    if not isinstance(tipo_posicion, str):
        raise ValueError("el tipo de posicion debe ser un texto")
    tipo = tipo_posicion.strip().lower().replace("á", "a")
    if tipo not in TIPOS_POSICION:
        raise ValueError(f"tipo de posicion invalido: {tipo_posicion}")
    return tipo


class VerticeGE(Vertice):
    """Elevated-graph position: base, tower candidate, transit, or heliport."""

    def __init__(self, id, coordenadas, tipo_posicion, radio_vigilancia=0.0, altura=0.0):
        """Create a GE position with type, surveillance radius, and height."""
        if not isinstance(id, (str, int)) or isinstance(id, bool) or (isinstance(id, str) and not id.strip()):
            raise ValueError("id de vertice debe ser texto o entero no vacio")
        if not isinstance(coordenadas, (tuple, list)) or len(coordenadas) != 2:
            raise ValueError("las coordenadas de GE deben contener exactamente x e y")
        for valor in coordenadas:
            if (
                not isinstance(valor, (int, float))
                or isinstance(valor, bool)
                or not math.isfinite(valor)
                or valor <= 0
            ):
                raise ValueError("las coordenadas de GE deben ser finitas y positivas")
        for nombre, valor in (("radio_vigilancia", radio_vigilancia), ("altura", altura)):
            if (
                not isinstance(valor, (int, float))
                or isinstance(valor, bool)
                or not math.isfinite(valor)
                or valor < 0
            ):
                raise ValueError(f"{nombre} debe ser finito y no negativo")

        super().__init__(id, tuple(coordenadas))
        self.tipo_posicion = normalizar_tipo_posicion(tipo_posicion)
        self.radio_vigilancia = radio_vigilancia
        self.altura = altura
        self.torre = None
        self.soldados_presentes = []

    def _calcular_distancia(self, punto: tuple[float, float]):
        """Euclidean distance from this vertex to a point."""
        factorx = punto[0] - self.coordenadas[0]
        factory = punto[1] - self.coordenadas[1]
        return (factorx**2 + factory**2) ** 0.5

    def alcanza_punto(self, punto: tuple[float, float]):
        """Return True if a world point lies inside the surveillance radius."""
        return self._calcular_distancia(punto) <= self.radio_vigilancia

    def alcanza_corredor(self, arista):
        """Return True if this position covers a GM corridor midpoint."""
        punto_medio = arista._calcular_punto_medio()
        return self.alcanza_punto(punto_medio)
