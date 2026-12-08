import math

from modelos.arista import Arista
from modelos.vertice import Vertice


class AristaGM(Arista):
    """Maze corridor with length, speed, travel time t(e)=l/v, and dynamic weight."""

    def __init__(self, id, vertice_inicio, vertice_fin, habilitado, longitud: float, velocidad: float, vigilado=False):
        """Create a maze corridor with length and speed."""
        if not isinstance(vertice_inicio, Vertice) or not isinstance(vertice_fin, Vertice):
            raise TypeError("los extremos de AristaGM deben ser vertices")
        if vertice_inicio is vertice_fin or vertice_inicio.id == vertice_fin.id:
            raise ValueError("AristaGM no puede conectar un vertice consigo mismo")
        if not isinstance(id, (str, int)) or isinstance(id, bool) or (isinstance(id, str) and not id.strip()):
            raise ValueError("id de arista debe ser texto o entero no vacio")
        if not isinstance(habilitado, bool):
            raise ValueError("habilitado debe ser booleano")
        for nombre, valor in (("longitud", longitud), ("velocidad", velocidad)):
            if (
                not isinstance(valor, (int, float))
                or isinstance(valor, bool)
                or not math.isfinite(valor)
                or valor <= 0
            ):
                raise ValueError(f"{nombre} debe ser finito y positivo")
        if not isinstance(vigilado, bool):
            raise ValueError("vigilado debe ser booleano")

        super().__init__(vertice_inicio, vertice_fin, habilitado)
        self.id = id
        self.longitud = longitud
        self.velocidad = velocidad
        self.tiempo_recorrido = self._calcular_tiempo(self.longitud, self.velocidad)
        self.peso_dinamico = self.tiempo_recorrido
        self.vigilado = vigilado

    def _calcular_tiempo(self, longitud, velocidad):
        """Compute travel time t(e) = length / speed."""
        return longitud / velocidad

    def _calcular_punto_medio(self):
        """Return the geometric midpoint of the corridor."""
        xmedio = (self.vertice_inicio.coordenadas[0] + self.vertice_fin.coordenadas[0]) / 2
        ymedio = (self.vertice_inicio.coordenadas[1] + self.vertice_fin.coordenadas[1]) / 2
        return (xmedio, ymedio)

    def puntos_muestreo(self):
        """Return start, midpoint, and end sample points for danger estimation."""
        return (self.vertice_inicio.coordenadas, self._calcular_punto_medio(), self.vertice_fin.coordenadas)
