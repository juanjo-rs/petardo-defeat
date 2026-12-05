import _paths
from modelos.gm.verticeGM import VerticeGM
from modelos.gm.aristaGM import AristaGM
from modelos.gm.grafoGM import GrafoGM
from modelos.gm.unidadGM import UnidadEnemiga
from modelos.gm.convoyGM import Convoy
from modelos.ge.verticeGE import VerticeGE, TIPO_BASE
from modelos.ge.grafoGE import GrafoGE
from modelos.simulacion import Simulacion


e = VerticeGM("E", (1, 1), True, False)
s = VerticeGM("S", (5, 1), False, True)
gm = GrafoGM(dirigido=False)
gm.agregarArista(AristaGM("c1", e, s, True, 4, 2))
gm.validar_entrada_salida(e, s)

unidades = [UnidadEnemiga("u1", "camion")]
convoy = Convoy(gm, unidades)
print("entrada convoy:", convoy.vertice_actual.id)

base = VerticeGE("B1", (1.0, 1.0), TIPO_BASE)
ge = GrafoGE(base, cantidad_k=1, personal_disponible=5)
ge.agregarVertice(base)
print("base GE:", ge.base.id)

sim = Simulacion(ge, gm, convoy, alpha=0.0)
print("estado:", sim.estado, "tiempo:", sim.tiempo)

eventos = sim.avanzar(1.0)
print("tras 1s:", sim.tiempo, sim.estado, eventos)

eventos = sim.avanzar(1.0)
print("tras 2s:", sim.tiempo, sim.estado, eventos)

ruta = str(_paths.ESCENARIO_MINIMO)
datos = Simulacion.cargar_json(ruta)
print(datos["gm"]["entrada"], datos["convoy"])

datos = Simulacion.cargar_json(ruta)
gm2 = Simulacion.construir_gm(datos["gm"])
print("gm desde json:", gm2.vertice_entrada.id, gm2.vertice_salida.id, len(gm2.aristas))

convoy2 = Simulacion.construir_convoy(gm2, datos["convoy"])
print("unidades json:", len(convoy2.unidades), convoy2.unidades[0].tipo)

ge2 = Simulacion.construir_ge(
    datos["ge"],
    datos["k_torres"],
    datos["d0"],
    datos["beta"],
)
print("ge desde json:", ge2.base.id, len(ge2.vertices))

sim2 = Simulacion.desde_json(ruta)
print("sim json:", sim2.estado, sim2.convoy.vertice_actual.id)
assert sim2.presupuesto is not None
print("presupuesto:", sim2.presupuesto.disponible)
print(sim2.avanzar(2.0))
print(sim2.estado)

sim3 = Simulacion.desde_json(str(_paths.ROOT / "escenario_demo.json"))
print(
    "demo:",
    sim3.estado,
    "gm",
    len(sim3.grafo_gm.vertices),
    "ge",
    len(sim3.grafo_ge.vertices),
    "presupuesto",
    sim3.presupuesto.disponible,
)