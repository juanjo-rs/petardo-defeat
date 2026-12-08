from .arista import Arista
from .vertice import Vertice
from collections import deque


class Grafo:
    """Own graph structure with adjacency list, adjacency matrix, and id indexes."""

    def __init__(self, dirigido=False):
        """Create an empty graph (directed or undirected)."""
        self.dirigido = dirigido
        self.vertices = []
        self.aristas = []
        self.lista_adyacencia = {}
        self.matriz_adyacencia = []
        self.indices = {}
        self.indices_aristas = {}

    # Identifier helpers used when loading/validating JSON scenarios.
    @staticmethod
    def _validar_identificador(identificador, etiqueta="identificador"):
        """Validate that an identifier is a non-empty str or int."""
        if not isinstance(identificador, (str, int)) or isinstance(identificador, bool):
            raise ValueError(f"{etiqueta} debe ser texto o entero")
        if isinstance(identificador, str) and not identificador.strip():
            raise ValueError(f"{etiqueta} no puede estar vacio")

    def _validar_vertice_para_registro(self, vertice: Vertice):
        """Subclass hook for validating a vertex before any graph mutation."""
        return None

    def agregarVertice(self, vertice: Vertice):
        """Register a vertex, rejecting a different object with an existing ID.

        Adding the exact same object twice is idempotent and returns False.
        """
        if not isinstance(vertice, Vertice):
            raise TypeError("el vertice debe ser una instancia de Vertice")
        self._validar_identificador(vertice.id, "id de vertice")

        if vertice.id in self.indices:
            existente = self.vertices[self.indices[vertice.id]]
            if existente is vertice:
                return False
            raise ValueError(f"id de vertice duplicado: {vertice.id}")

        self._validar_vertice_para_registro(vertice)
        # No mutation occurs before all validations above have passed.
        self.vertices.append(vertice)
        self.indices[vertice.id] = len(self.vertices) - 1
        self.lista_adyacencia[vertice] = []
        for fila in self.matriz_adyacencia:
            fila.append(0)
        self.matriz_adyacencia.append([0] * len(self.vertices))
        return True

    def agregarArista(self, arista: Arista):
        """Add an edge atomically after validating its ID and endpoint identities."""
        if not isinstance(arista, Arista):
            raise TypeError("la arista debe ser una instancia de Arista")

        u = arista.vertice_inicio
        v = arista.vertice_fin
        if not isinstance(u, Vertice) or not isinstance(v, Vertice):
            raise TypeError("los extremos de la arista deben ser vertices")
        self._validar_identificador(u.id, "id del vertice inicial")
        self._validar_identificador(v.id, "id del vertice final")
        if u.id == v.id:
            raise ValueError("una arista no puede conectar un vertice consigo mismo")

        tiene_id = hasattr(arista, "id")
        if tiene_id:
            self._validar_identificador(arista.id, "id de arista")
            if arista.id in self.indices_aristas:
                raise ValueError("id de arista duplicado")

        # Validate both endpoints before registering either one. This prevents partial
        # insertion when the second endpoint collides with a different registered object.
        for vertice in (u, v):
            if vertice.id in self.indices:
                registrado = self.vertices[self.indices[vertice.id]]
                if registrado is not vertice:
                    raise ValueError(
                        f"el vertice {vertice.id} ya esta registrado con otro objeto"
                    )
            else:
                self._validar_vertice_para_registro(vertice)

        if u.id not in self.indices:
            self.agregarVertice(u)
        if v.id not in self.indices:
            self.agregarVertice(v)

        i1 = self.indices[u.id]
        i2 = self.indices[v.id]

        # All potentially failing validation is complete; update graph structures together.
        self.aristas.append(arista)
        self.lista_adyacencia[u].append((v, arista))
        self.matriz_adyacencia[i1][i2] = arista

        if not self.dirigido:
            self.lista_adyacencia[v].append((u, arista))
            self.matriz_adyacencia[i2][i1] = arista

        if tiene_id:
            self.indices_aristas[arista.id] = arista
        return True

    def recorridoAnchura(self, valor_inicial):
        """Return vertices in breadth-first order from a start id."""
        if valor_inicial not in self.indices:
            print("El vertice no existe")
            return []
        return self._recorridoAnchura(valor_inicial)

    def _recorridoAnchura(self, valor_inicial):
        """Internal BFS traversal helper."""
        inicio = self.vertices[self.indices[valor_inicial]]
        recorrido = []
        visitados = [inicio]
        cola = []
        cola.append(inicio)
        while cola:
            actual = cola.pop(0)
            recorrido.append(actual.id)
            vecinos = sorted(
                self.lista_adyacencia[actual],
                key=lambda tupla: (getattr(tupla[1], "tiempo_recorrido", 0), tupla[0].id),
            )
            for vecino, _ponderado in vecinos:
                if vecino not in visitados:
                    cola.append(vecino)
                    visitados.append(vecino)
        return recorrido

    def recorridoProfundidad(self, valor_inicial):
        """Return vertices in depth-first order from a start id."""
        if valor_inicial not in self.indices:
            print("vertice no existente")
            return []
        recorrido = []
        visitados = []
        inicio = self.vertices[self.indices[valor_inicial]]
        self._recorridoProfundidad(inicio, recorrido, visitados)
        return recorrido

    def _recorridoProfundidad(self, vertice_i, recorrido, visitados):
        """Internal DFS traversal helper."""
        if vertice_i not in visitados:
            recorrido.append(vertice_i.id)
            vecinos = sorted(
                self.lista_adyacencia[vertice_i],
                key=lambda tupla: (getattr(tupla[1], "tiempo_recorrido", 0), tupla[0].id),
            )
            visitados.append(vertice_i)
            for vecino, _ponderado in vecinos:
                self._recorridoProfundidad(vecino, recorrido, visitados)
        return recorrido

    def encontrarMenosValor(self):
        """Return the edge with the smallest stored value."""
        def auxiliar(contador):
            """auxiliar."""
            if contador == len(self.aristas) - 1:
                return self.aristas[contador]
            resto = auxiliar(contador + 1)
            actual = self.aristas[contador]
            return actual if actual.tiempo_recorrido < resto.tiempo_recorrido else resto
        return auxiliar(0)

    def obtener_aristas(self):
        """Return the list of edges in the graph."""
        return self.aristas

    def obtener_arista(self, u: Vertice, v: Vertice):
        """Return the edge connecting two vertices, if any."""
        for i in range(len(self.aristas)):
            if (self.aristas[i].vertice_inicio == u and self.aristas[i].vertice_fin == v) or (self.aristas[i].vertice_inicio == v and self.aristas[i].vertice_fin == u):
                return self.aristas[i]
        return None

    def obtener_arista_por_id(self, id_arista):
        """Return an edge by its unique id, if present."""
        if id_arista in self.indices_aristas:
            return self.indices_aristas[id_arista]
        return None

        
