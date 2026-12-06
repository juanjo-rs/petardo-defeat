"""Regression test for bridge repair completing within a larger external dt."""

import _paths
from modelos.ge.aristaGE import AristaGE
from modelos.ge.desplazamiento import Desplazamiento
from modelos.ge.grafoGE import GrafoGE
from modelos.ge.soldado import Soldado
from modelos.ge.verticeGE import VerticeGE
from modelos.gm.aristaGM import AristaGM
from modelos.gm.convoyGM import Convoy
from modelos.gm.grafoGM import GrafoGM
from modelos.gm.unidadGM import UnidadEnemiga
from modelos.gm.verticeGM import VerticeGM
from modelos.simulacion import Simulacion


# A long enemy corridor keeps the simulation active while GE is tested.
e = VerticeGM("E", (1.0, 1.0), True, False)
s = VerticeGM("S", (101.0, 1.0), False, True)
gm = GrafoGM(dirigido=False)
gm.agregarArista(AristaGM("c1", e, s, True, 100.0, 1.0))
assert gm.validar_entrada_salida(e, s)
convoy = Convoy(gm, [UnidadEnemiga("u1", "tanque")])

base = VerticeGE("B", (1.0, 2.0), "base")
a = VerticeGE("A", (2.0, 2.0), "transito")
t = VerticeGE("T", (3.0, 2.0), "transito")
ge = GrafoGE(base, cantidad_k=1, personal_disponible=0)
bridge = AristaGE(a, t, False, "puente", 1.0, 1.0, 0.5, 1, 1, 1, True)
bridge.resistencia_actual = 0
bridge.en_reconstruccion = True
bridge.tiempo_restante_reconstruccion = 0.5
ge.agregarArista(AristaGE(base, a, True, "camino", 1.0, 1.0, 0.0, 1, 1, 1, False))
ge.agregarArista(bridge)
ge.puentes_en_reconstruccion.append(bridge)

soldado = Soldado("infanteria")
ge.registrar_soldado(soldado)
base.soldados_presentes.remove(soldado)
a.soldados_presentes.append(soldado)
soldado.en_transito = True
movimiento = Desplazamiento(1, [soldado], "pie", a, t, [(a, t, bridge)], 1.0)
movimiento.estado = "detenido"
movimiento.vertice_actual = a
ge.desplazamientos.append(movimiento)

sim = Simulacion(ge, gm, convoy, alpha=0.0)
sim.tiempo_max = 10.0
sim.avanzar(1.0)

assert abs(sim.tiempo - 1.0) < 1e-9
assert bridge.habilitado and bridge.resistencia_actual == bridge.resistencia_max
assert movimiento.estado == "en_curso"
assert movimiento.vertice_actual is a
assert movimiento.en_tramo is True
assert abs(movimiento.tiempo_restante_tramo - 0.5) < 1e-8
assert abs(ge.tiempo_actual - 1.0) < 1e-9
reconstrucciones = [t for t, mensaje in ge.registro_eventos if "fue reconstruido" in mensaje]
assert reconstrucciones and abs(reconstrucciones[0] - 0.5) < 1e-9, ge.registro_eventos
print("OK: puente reconstruido en t=0.5; soldado solo avanzo 0.5 s")
