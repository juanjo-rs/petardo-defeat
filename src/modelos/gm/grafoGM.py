from collections import deque

from modelos.grafo import Grafo
from .verticeGM import VerticeGM


class GrafoGM(Grafo):
    """Lower maze graph: entry/exit validation and Dijkstra pathfinding."""

    def __init__(self, dirigido=False):
        """Create an empty maze graph with unset entry/exit."""
        super().__init__(dirigido)
        self.vertice_entrada = None
        self.vertice_salida = None

    def validar_entrada_salida(self, vertice_entrada: VerticeGM, vertice_salida: VerticeGM):
        """Return True if there is an enabled path from entry to exit and store both ends."""
        if vertice_entrada not in self.vertices or vertice_salida not in self.vertices:
            return False
        if vertice_entrada == vertice_salida:
            return False
        return self._validar_entrada_salida(vertice_entrada, vertice_salida)

    def _validar_entrada_salida(self, vertice_entrada, vertice_salida):
        """BFS search for an enabled path from entry to exit."""
        cola = deque()
        cola.append(vertice_entrada)
        vistos = []

        while cola:
            vertice = cola.popleft()
            vistos.append(vertice)
            if len(self.lista_adyacencia[vertice]) > 0:
                for i in range(len(self.lista_adyacencia[vertice])):
                    adyacente = self.lista_adyacencia[vertice][i][0]
                    arista = self.lista_adyacencia[vertice][i][1]
                    if not arista.habilitado:
                        continue
                    if adyacente == vertice_salida:
                        self.vertice_entrada = vertice_entrada
                        self.vertice_salida = vertice_salida
                        return True
                    if adyacente not in cola and adyacente not in vistos:
                        cola.append(adyacente)

        return False

    def _peso_arista(self, arista):
        """Edge cost used by Dijkstra (dynamic weight if present, else travel time)."""
        if hasattr(arista, "peso_dinamico") and arista.peso_dinamico is not None:
            return arista.peso_dinamico
        return arista.tiempo_recorrido

    def dijkstra_una_ruta(self, origen, destino, evitar_vecino=None):
        """Return one cheapest vertex path from origin to destination (possibly empty)."""
        if origen not in self.vertices or destino not in self.vertices:
            return []

        distancias = {}
        padres = {}
        no_vistos = []
        for v in self.vertices:
            distancias[v] = float("inf")
            padres[v] = None
            no_vistos.append(v)
        distancias[origen] = 0

        while len(no_vistos) > 0:
            menor = float("inf")
            actual = None
            for v in no_vistos:
                if distancias[v] < menor:
                    menor = distancias[v]
                    actual = v

            if actual is None or distancias[actual] == float("inf"):
                break

            no_vistos.remove(actual)
            if actual == destino:
                break

            adyacentes = self.lista_adyacencia[actual]
            for i in range(len(adyacentes)):
                vecino = adyacentes[i][0]
                arista = adyacentes[i][1]
                if not arista.habilitado:
                    continue
                if actual == origen and vecino == evitar_vecino:
                    continue
                if vecino not in no_vistos:
                    continue
                nueva = distancias[actual] + self._peso_arista(arista)
                if nueva < distancias[vecino]:
                    distancias[vecino] = nueva
                    padres[vecino] = actual

        if distancias[destino] == float("inf"):
            return []

        ruta = []
        actual = destino
        while actual is not None:
            ruta.append(actual)
            actual = padres[actual]
        ruta.reverse()
        return ruta

    def dijkstra_rutas(self, origen, destino, evitar_vecino=None):
        """Return alternative cheapest paths used by the convoy at intersections."""
        rutas = []
        primeros = []

        principal = self.dijkstra_una_ruta(origen, destino, evitar_vecino)
        if len(principal) == 0:
            return []
        rutas.append(principal)
        if len(principal) > 1:
            primeros.append(principal[1])

        adyacentes = self.lista_adyacencia[origen]
        for i in range(len(adyacentes)):
            vecino = adyacentes[i][0]
            arista = adyacentes[i][1]
            if not arista.habilitado:
                continue
            if vecino == evitar_vecino:
                continue
            if vecino in primeros:
                continue

            desde_vecino = self.dijkstra_una_ruta(vecino, destino, None)
            if len(desde_vecino) == 0:
                continue

            ruta = [origen] + desde_vecino
            rutas.append(ruta)
            primeros.append(vecino)

        def costo_ruta(ruta):
            """costo ruta."""
            total = 0
            for j in range(len(ruta) - 1):
                a = self.obtener_arista(ruta[j], ruta[j + 1])
                if a is None:
                    return float("inf")
                total = total + self._peso_arista(a)
            return total

        rutas.sort(key=costo_ruta)
        return rutas
    