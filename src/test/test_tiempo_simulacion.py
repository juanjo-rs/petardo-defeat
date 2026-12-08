"""Regression tests for dt-independent convoy combat and soldier arrival timing."""

import _paths
from modelos.ge.aristaGE import AristaGE
from modelos.ge.grafoGE import GrafoGE
from modelos.ge.soldado import Soldado
from modelos.ge.torre import Torre
from modelos.ge.verticeGE import VerticeGE
from modelos.gm.aristaGM import AristaGM
from modelos.gm.convoyGM import Convoy
from modelos.gm.grafoGM import GrafoGM
from modelos.gm.unidadGM import UnidadEnemiga
from modelos.gm.verticeGM import VerticeGM
from modelos.simulacion import Simulacion


def crear_gm(longitud=10.0, velocidad=1.0):
    """Build a tiny GM for timing tests."""
    entrada = VerticeGM("E", (1.0, 1.0), True, False)
    salida = VerticeGM("S", (1.0 + longitud, 1.0), False, True)
    gm = GrafoGM(dirigido=False)
    gm.agregarArista(AristaGM("c1", entrada, salida, True, longitud, velocidad))
    assert gm.validar_entrada_salida(entrada, salida)
    return gm


def crear_ge_con_torre(posicion=(10.0, 1.0), alcance=1.0, dano=20.0, frecuencia=1.0):
    """Build a GE with one active tower for timing tests."""
    base = VerticeGE("B", (1.0, 2.0), "base")
    vertice_torre = VerticeGE("T", posicion, "candidato a torre", radio_vigilancia=1.0, altura=0.0)
    ge = GrafoGE(base, cantidad_k=1, personal_disponible=0)
    ge.agregarVertice(base)
    ge.agregarVertice(vertice_torre)
    vertice_torre.torre = Torre(altura=0.0, beta=0.0)
    soldado = Soldado("infanteria")
    soldado.alcance_base = alcance
    soldado.daño = dano
    soldado.frecuencia = frecuencia
    assert vertice_torre.torre.reservar([soldado])
    vertice_torre.torre.agregar_soldado(soldado, tiempo_llegada=None)
    ge.torres = [vertice_torre]
    return ge, base, vertice_torre, soldado


def ejecutar_simulacion_con_pasos(pasos):
    """Run a simulation using fixed external step sizes."""
    ge, _, _, _ = crear_ge_con_torre(posicion=(11.0, 1.0))
    gm = crear_gm(10.0, 1.0)
    convoy = Convoy(gm, [UnidadEnemiga("u1", "soldado_robot")])
    sim = Simulacion(ge, gm, convoy, alpha=0.0)
    sim.tiempo_max = 20.0
    for paso in pasos:
        sim.avanzar(paso)
    unidad = convoy.unidades[0]
    return sim, unidad


# A large external dt and 1000 small external dt calls must produce the same result.
sim_grande, unidad_grande = ejecutar_simulacion_con_pasos([10.0])
sim_pequeno, unidad_pequena = ejecutar_simulacion_con_pasos([0.01] * 1000)
sim_medio, unidad_medio = ejecutar_simulacion_con_pasos([0.1] * 100)
sim_irregular, unidad_irregular = ejecutar_simulacion_con_pasos([0.003, 0.017] * 500)
assert sim_grande.estado == sim_pequeno.estado == sim_medio.estado == sim_irregular.estado == "derrota"
assert abs(unidad_grande.resistencia_actual - 30.0) < 0.05
assert abs(unidad_grande.resistencia_actual - unidad_pequena.resistencia_actual) < 1e-8
assert abs(unidad_grande.resistencia_actual - unidad_medio.resistencia_actual) < 1e-8
assert abs(unidad_grande.resistencia_actual - unidad_irregular.resistencia_actual) < 1e-8
assert abs(sim_grande.tiempo - sim_pequeno.tiempo) < 1e-10
print("OK: resultado de combate independiente del dt externo")


def ejecutar_llegada_soldado(pasos):
    """Simulate a soldier arriving at a tower for attack timing."""
    gm = crear_gm(100.0, 1.0)
    convoy = Convoy(gm, [UnidadEnemiga("u1", "tanque")])

    base = VerticeGE("B", (1.0, 2.0), "base")
    destino = VerticeGE("T", (2.0, 2.0), "candidato a torre")
    ge = GrafoGE(base, cantidad_k=1, personal_disponible=0)
    ge.agregarArista(AristaGE(base, destino, True, "ge1", 0.5, 0.5, 0, 1, 1, 1, False))
    destino.torre = Torre(altura=0.0, beta=0.0)
    ge.torres = [destino]

    # The enemy path is within range for the whole measured interval.
    soldado = Soldado("infanteria")
    soldado.daño = 10.0
    soldado.frecuencia = 1.0
    soldado.alcance_base = 1000.0
    ge.registrar_soldado(soldado)
    sim = Simulacion(ge, gm, convoy, alpha=0.0)
    sim.tiempo_max = 5.0
    ok, _ = sim.despachar_terrestre(base, destino, [soldado], "pie")
    assert ok
    for paso in pasos:
        sim.avanzar(paso)
    return sim, convoy, soldado


sim_entero, convoy_entero, soldado_entero = ejecutar_llegada_soldado([1.0])
sim_dividido, convoy_dividido, soldado_dividido = ejecutar_llegada_soldado([0.5, 0.5])
assert abs(soldado_entero.tiempo_llegada - 0.5) < 1e-9
# Arrives at t=0.5; may fire only after that. One discrete shot (daño=10, freq=1)
# fits in the remaining 0.5 s -> tanque 200 - 10 = 190.
assert abs(convoy_entero.unidades[0].resistencia_actual - 190.0) < 0.05
assert abs(convoy_entero.unidades[0].resistencia_actual - convoy_dividido.unidades[0].resistencia_actual) < 1e-8
assert abs(soldado_entero.tiempo_llegada - soldado_dividido.tiempo_llegada) < 1e-9
print("OK: soldado empieza a atacar en la siguiente actualizacion tras llegar")
