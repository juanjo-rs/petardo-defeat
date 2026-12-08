class Desplazamiento:
    """In-progress ground movement: 1 soldier on foot or 1-2 by motorcycle.

    States: "en_curso", "detenido" (no route, waits at vertice_actual), "completado".
    """

    def __init__(self, id, soldados: list, medio: str, origen, destino, ruta: list, tiempo_total: float):
        """Create an in-progress ground movement along a planned route."""
        self.id = id
        self.soldados = list(soldados)
        self.medio = medio
        self.origen = origen
        self.destino = destino
        self.ruta = list(ruta)  # list of (vertex, neighbor, edge)
        self.tiempo_total = tiempo_total
        self.indice_tramo = 0  # index of the current (or next) leg
        self.en_tramo = False  # True once the soldiers entered the leg
        self.tiempo_restante_tramo = 0.0
        self.vertice_actual = origen  # last vertex reached
        self.estado = "en_curso"

    def tiempo_tramo(self, arista):
        """Return travel time for the current transport mode on this edge."""
        if self.medio == "pie":
            return arista.tiempo_pie
        return arista.tiempo_moto

    def tramos_pendientes(self):
        """Return legs that the soldiers have not entered yet."""
        if self.en_tramo:
            return self.ruta[self.indice_tramo + 1:]
        return self.ruta[self.indice_tramo:]
