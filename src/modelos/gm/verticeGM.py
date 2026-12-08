import math

from modelos.vertice import Vertice


class VerticeGM(Vertice):
    """Maze (GM) vertex that may be marked as entry and/or exit."""

    def __init__(self, id, coordenadas, es_entrada: bool, es_salida: bool):
        """Create a GM vertex with entry/exit flags."""
        if not isinstance(id, (str, int)) or isinstance(id, bool) or (isinstance(id, str) and not id.strip()):
            raise ValueError("id de vertice debe ser texto o entero no vacio")
        if not isinstance(coordenadas, (tuple, list)) or len(coordenadas) != 2:
            raise ValueError("las coordenadas de GM deben contener exactamente x e y")
        for valor in coordenadas:
            if (
                not isinstance(valor, (int, float))
                or isinstance(valor, bool)
                or not math.isfinite(valor)
            ):
                raise ValueError("las coordenadas de GM deben ser finitas")
        if not isinstance(es_entrada, bool) or not isinstance(es_salida, bool):
            raise ValueError("es_entrada y es_salida deben ser booleanos")
        super().__init__(id, tuple(coordenadas))
        self.es_entrada = es_entrada
        self.es_salida = es_salida
