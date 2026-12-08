class Vertice:
    """Base graph vertex with an immutable identifier and 2D coordinates."""

    def __init__(self, id, coordernada: tuple[float, float]):
        """Create a vertex with id and coordinates."""
        self.id = id
        self.coordenadas = coordernada
