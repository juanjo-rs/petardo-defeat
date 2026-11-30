from verticeGM import VerticeGM
from aristaGM import AristaGM
from grafoGM import GrafoGM
from convoyGM import Convoy
from unidadGM import UnidadEnemiga

e = VerticeGM("E", (0, 0), True, False)
m = VerticeGM("M", (5, 0), False, False)
s = VerticeGM("S", (10, 0), False, True)

g = GrafoGM(dirigido=False)
g.agregarArista(AristaGM("c1", e, m, True, 5, 2))
g.agregarArista(AristaGM("c2", m, s, True, 5, 1))
print("camino:", g.validar_entrada_salida(e, s))

unidades = [
    UnidadEnemiga("u1", "tanque"),
    UnidadEnemiga("u2", "camion"),
]
convoy = Convoy(g, unidades)
convoy.recalcular_pesos([], 0)

pasos = 0
while not convoy.llego_a_salida() and pasos < 10:
    if convoy.vertice_actual is not None:
        print("en", convoy.vertice_actual.id, "vivas:", len(convoy.unidades_vivas()))
        convoy.tomar_decision_interseccion()
        if convoy.arista_actual is not None:
            print("cruza", convoy.arista_actual.id, "t=", convoy.tiempo_restante_arista)
            convoy.completar_tramo()
    pasos += 1

print("llego salida:", convoy.llego_a_salida())
print("vertice final:", convoy.vertice_actual.id if convoy.vertice_actual else None)
