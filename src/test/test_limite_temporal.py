"""Regression test: no subsystem may advance beyond the simulation deadline."""

import _paths
from modelos.simulacion import Simulacion

sim = Simulacion.desde_json(str(_paths.ESCENARIO_MINIMO))
sim.tiempo_max = 0.1
eventos = sim.avanzar(1.0)

assert sim.estado == "victoria_resistencia"
assert abs(sim.tiempo - 0.1) < 1e-10
assert abs(sim.convoy.tiempo_transcurrido - 0.1) < 1e-10
assert abs(sim.grafo_ge.tiempo_actual - 0.1) < 1e-10
assert abs(sim.grafo_ge.reloj_vuelos - 0.1) < 1e-10
assert any("resistencia" in evento for evento in eventos)
print("OK: ningun subsistema avanza mas alla de 0.1 s")
