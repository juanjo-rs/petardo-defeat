"""Integration: JSON -> buy -> dispatch -> tick -> end states."""

import _paths
from modelos.simulacion import Simulacion


def _cargar(nombre: str):
    """Load a root-level scenario JSON into Simulacion."""
    return Simulacion.desde_json(str(_paths.ROOT / nombre))


# 1. Scenarios load with budget, towers, and helicopters
for nombre in ("escenario_minimo.json", "escenario_demo.json"):
    sim = _cargar(nombre)
    assert sim.estado == "en_curso"
    assert sim.presupuesto is not None
    assert sim.presupuesto.disponible > 0
    assert len(sim.grafo_ge.torres) >= 1, nombre
    assert len(sim.grafo_ge.helicopteros) >= 1, nombre
    print(f"ok carga {nombre}: torres={len(sim.grafo_ge.torres)} helis={len(sim.grafo_ge.helicopteros)}")

# 2. Buy + ground dispatch + tick
sim = _cargar("escenario_minimo.json")
ppto_antes = sim.presupuesto.disponible
soldado = sim.comprar_soldado("infanteria")
assert soldado is not None
assert sim.presupuesto.disponible == ppto_antes - 100
assert soldado in sim.grafo_ge.base.soldados_presentes

destino = sim.grafo_ge.torres[0]  # selected VerticeGE used as tower
ok, msg = sim.despachar_terrestre(sim.grafo_ge.base, destino, [soldado], "pie")
assert ok, msg

for _ in range(40):
    if sim.estado != "en_curso":
        break
    sim.avanzar(0.5)
assert sim.tiempo > 0
print("ok compra+despacho+tick:", sim.estado, f"t={sim.tiempo:.1f}")

# 3. Helicopter dispatch (requires a heli parked at the base)
sim = _cargar("escenario_minimo.json")
heli = next((h for h in sim.grafo_ge.helicopteros if h.vertice_actual == sim.grafo_ge.base), None)
assert heli is not None, "escenario_minimo debe tener un heli en la base"
s1 = sim.comprar_soldado("infanteria")
s2 = sim.comprar_soldado("infanteria")
assert s1 and s2
destino = sim.grafo_ge.torres[0]
ok, msg = sim.despachar_helicoptero(heli, sim.grafo_ge.base, destino, [s1, s2])
assert ok, msg
assert heli.en_vuelo is True
sim.avanzar(0.5)
assert sim.estado == "en_curso"
print("ok heli despachado:", heli.id, "en_vuelo=", heli.en_vuelo)

# 4. AFK defeat (convoy reaches the exit)
sim = _cargar("escenario_demo.json")
pasos = 0
while sim.estado == "en_curso" and pasos < 8000:
    sim.avanzar(0.5)
    pasos += 1
assert sim.estado == "derrota", sim.estado
assert sim.tiempo >= 40, f"demo AFK demasiado rapido: t={sim.tiempo}"
print(f"ok derrota AFK demo t={sim.tiempo:.1f}")

# 5. Victory by elimination
sim = _cargar("escenario_minimo.json")
for u in sim.convoy.unidades:
    u.viva = False
eventos = sim.avanzar(0.5)
assert sim.estado == "victoria_eliminacion"
assert any("eliminacion" in e for e in eventos)
print("ok victoria_eliminacion")

# 6. Victory by resistance
sim = _cargar("escenario_minimo.json")
sim.tiempo_max = sim.tiempo + 1.0
eventos = sim.avanzar(1.0)
assert sim.estado == "victoria_resistencia"
assert any("resistencia" in e for e in eventos)
print("ok victoria_resistencia")

print("test_integracion OK")
