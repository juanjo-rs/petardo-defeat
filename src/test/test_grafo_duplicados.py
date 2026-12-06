"""Invalid graph additions do not leave partially inserted vertices or edges."""

from modelos.arista import Arista
from modelos.grafo import Grafo
from modelos.ge.aristaGE import AristaGE
from modelos.ge.grafoGE import GrafoGE
from modelos.ge.verticeGE import VerticeGE
from modelos.vertice import Vertice


grafo = Grafo(dirigido=False)
base = Vertice("B", (1.0, 1.0))
registrado = Vertice("A", (2.0, 1.0))
grafo.agregarVertice(base)
grafo.agregarVertice(registrado)
duplicado = Vertice("A", (9.0, 9.0))
nuevo = Vertice("N", (3.0, 1.0))
antes = (len(grafo.vertices), len(grafo.aristas), len(grafo.matriz_adyacencia), len(grafo.lista_adyacencia))
try:
    grafo.agregarArista(Arista(duplicado, nuevo))
    raise AssertionError("El grafo acepto un objeto distinto con id duplicado")
except ValueError:
    pass
despues = (len(grafo.vertices), len(grafo.aristas), len(grafo.matriz_adyacencia), len(grafo.lista_adyacencia))
assert despues == antes and nuevo.id not in grafo.indices

# Subclass validation (exactly one GE base) is also performed before either endpoint
# of the new edge is inserted.
base_ge = VerticeGE("BASE", (1.0, 2.0), "base")
ge = GrafoGE(base_ge, cantidad_k=1, personal_disponible=0)
ge.agregarVertice(base_ge)
transito_nuevo = VerticeGE("NUEVO", (2.0, 2.0), "transito")
segunda_base = VerticeGE("BASE2", (3.0, 2.0), "base")
try:
    ge.agregarArista(AristaGE(transito_nuevo, segunda_base, True, "edge-bad", 1.0, 1.0, 0.0, 1, 1, 1, False))
    raise AssertionError("GE permitio registrar una segunda base")
except ValueError:
    pass
assert transito_nuevo.id not in ge.indices and segunda_base.id not in ge.indices

print("OK: aristas invalidas no dejan los grafos parcialmente modificados")
