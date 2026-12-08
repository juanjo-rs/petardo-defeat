from .vertice import Vertice


class Arista:
    """Base undirected/directed edge between two vertices, with an enabled flag."""

    def __init__(self, vertice_inicio: Vertice, vertice_fin: Vertice, habilitado=True):
        """Create an edge between two vertices."""
        self.vertice_inicio = vertice_inicio
        self.vertice_fin = vertice_fin
        self.habilitado = habilitado
