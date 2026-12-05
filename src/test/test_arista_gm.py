import _paths
from modelos.gm.verticeGM import VerticeGM
from modelos.gm.aristaGM import AristaGM
from modelos.gm.grafoGM import GrafoGM

v1 = VerticeGM("A", (2, 3), False, False)
v2 = VerticeGM("B", (3, 2), False, True)

a1 = AristaGM("a", v1, v2, True, 12, 6)
print("tiempo:", a1.tiempo_recorrido)
print("peso_dinamico:", a1.peso_dinamico)
print("punto medio:", a1._calcular_punto_medio())

try:
    AristaGM("b", v1, v2, True, 12, 0)
except ValueError as e:
    print("error esperado:", e)

g = GrafoGM(dirigido=False)
g.agregarArista(a1)
print("en grafo:", g.obtener_arista_por_id("a").id)

try:
    g.agregarArista(AristaGM("a", v1, v2, True, 4, 2))
except ValueError as e:
    print("id duplicado:", e)

print(a1.puntos_muestreo())