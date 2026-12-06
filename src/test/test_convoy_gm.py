import _paths
from modelos.gm.verticeGM import VerticeGM
from modelos.gm.aristaGM import AristaGM
from modelos.gm.grafoGM import GrafoGM
from modelos.gm.convoyGM import Convoy
from modelos.gm.unidadGM import UnidadEnemiga
from modelos.ge.verticeGE import VerticeGE
from modelos.ge.torre import Torre
from modelos.ge.soldado import Soldado

# 1. Prueba basica existente (completar_tramo)
e = VerticeGM("E", (0, 0), True, False)
m = VerticeGM("M", (5, 0), False, False)
s = VerticeGM("S", (10, 0), False, True)

g = GrafoGM(dirigido=False)
g.agregarArista(AristaGM("c1", e, m, True, 5, 2))
g.agregarArista(AristaGM("c2", m, s, True, 5, 1))
assert g.validar_entrada_salida(e, s)

unidades = [
    UnidadEnemiga("u1", "tanque"),
    UnidadEnemiga("u2", "camion"),
]
convoy = Convoy(g, unidades)
convoy.recalcular_pesos([], 0)

pasos = 0
while not convoy.llego_a_salida() and pasos < 10:
    if convoy.vertice_actual is not None:
        convoy.tomar_decision_interseccion()
        if convoy.arista_actual is not None:
            convoy.completar_tramo()
    pasos += 1

assert convoy.llego_a_salida()
assert convoy.vertice_actual == s
print("Test 1 (basico completar_tramo): OK")

# 2. Prueba de peligro real + preferencia de ruta menos castigada (alpha > 0)
e2 = VerticeGM("E", (0, 0), True, False)
a2 = VerticeGM("A", (5, 0), False, False)
b2 = VerticeGM("B", (5, 50), False, False)
s2 = VerticeGM("S", (10, 0), False, True)

g2 = GrafoGM(dirigido=False)
# Ruta rapida pero vigilada: E -> A -> S (tiempo total = 2 + 2 = 4)
c_vig1 = AristaGM("vig1", e2, a2, True, 4, 2)
c_vig2 = AristaGM("vig2", a2, s2, True, 4, 2)
# Ruta un poco mas lenta pero segura: E -> B -> S (tiempo total = 3 + 3 = 6)
c_seg1 = AristaGM("seg1", e2, b2, True, 6, 2)
c_seg2 = AristaGM("seg2", b2, s2, True, 6, 2)

g2.agregarArista(c_vig1)
g2.agregarArista(c_vig2)
g2.agregarArista(c_seg1)
g2.agregarArista(c_seg2)
assert g2.validar_entrada_salida(e2, s2)

# Torre cerca de (5, 0) con francotirador (daño=50, frecuencia=0.5, alcance_base=20)
v_torre = VerticeGE("T1", (5, 2), "candidato a torre", radio_vigilancia=25, altura=1)
v_torre.torre = Torre(altura=1, beta=0.1)
franco = Soldado("francotirador")
v_torre.torre.reservar([franco])
v_torre.torre.agregar_soldado(franco)

convoy2 = Convoy(g2, [UnidadEnemiga("u1", "camion")])
peligro_vig1 = convoy2._calcular_peligro_corredor(c_vig1, [v_torre])
peligro_seg1 = convoy2._calcular_peligro_corredor(c_seg1, [v_torre])
assert peligro_vig1 == 25.0, f"Se esperaba peligro == 25.0 en corredor vigilado, dio {peligro_vig1}"
assert peligro_seg1 < peligro_vig1, f"Se esperaba menor peligro en corredor menos castigado, dio {peligro_seg1} vs {peligro_vig1}"

# Con alpha=0 elige la ruta mas rapida (por A)
convoy2.recalcular_pesos([v_torre], alpha=0.0)
rutas_sin_miedo = g2.dijkstra_rutas(e2, s2)
assert [v.id for v in rutas_sin_miedo[0]] == ["E", "A", "S"]

# Con alpha > 0 prefiere la ruta menos castigada (por B)
convoy2.recalcular_pesos([v_torre], alpha=1.0)
rutas_con_miedo = g2.dijkstra_rutas(e2, s2)
assert [v.id for v in rutas_con_miedo[0]] == ["E", "B", "S"]
print("Test 2 (peligro real + ruta menos castigada con alpha > 0): OK")

# 3. Prueba de avanzar_tiempo(dt) + combate (torres disparan segun alcance)
convoy3 = Convoy(g2, [UnidadEnemiga("u1", "soldado_robot"), UnidadEnemiga("u2", "camion")])
convoy3.recalcular_pesos([v_torre], alpha=0.0)  # ira por E -> A -> S (donde esta T1)

total_dano = 0.0
eliminadas = []
ticks = 0
while not convoy3.llego_a_salida() and convoy3.unidades_vivas() and ticks < 20:
    convoy3.avanzar_tiempo(0.5)
    res = convoy3.aplicar_ataques_torres([v_torre], dt=0.5)
    total_dano += res["dano_total"]
    eliminadas.extend(res["eliminadas"])
    ticks += 1

assert convoy3.llego_a_salida()
assert convoy3.tiempo_transcurrido == 4.0
assert total_dano > 0
assert any(u.id == "u1" and not u.viva for u in convoy3.unidades), "La moto (50 HP) debio morir bajo fuego"
print("Test 3 (avanzar_tiempo + ataque torres): OK")

# 4. Casos borde del convoy:
# 4a. Decision directa de interseccion: alpha=0 toma vig1, alpha>0 toma seg1
convoy_a0 = Convoy(g2, [UnidadEnemiga("u1", "camion")])
convoy_a0.tomar_decision_interseccion([v_torre], alpha=0.0)
assert convoy_a0.arista_actual.id == "vig1"

convoy_a1 = Convoy(g2, [UnidadEnemiga("u1", "camion")])
convoy_a1.tomar_decision_interseccion([v_torre], alpha=1.0)
assert convoy_a1.arista_actual.id == "seg1"

# 4b. Sin torres (incluso con alpha > 0): peso_dinamico == tiempo_recorrido, sin ataques
convoy_sin_torres = Convoy(g2, [UnidadEnemiga("u1", "soldado_robot")])
convoy_sin_torres.recalcular_pesos([], alpha=5.0)
assert c_vig1.peso_dinamico == c_vig1.tiempo_recorrido
res_sin = convoy_sin_torres.aplicar_ataques_torres([], dt=1.0)
assert res_sin == {"dano_total": 0.0, "eliminadas": [], "recompensa_total": 0}
convoy_sin_torres.avanzar_tiempo(10.0, [], alpha=5.0)
assert convoy_sin_torres.llego_a_salida()

# 4c. Todas las unidades mueren a mitad de arista: el convoy se congela y no otorga doble recompensa
v_torre_letal = VerticeGE("TL", (5, 1), "candidato a torre", radio_vigilancia=30, altura=2)
v_torre_letal.torre = Torre(altura=2, beta=0.5)
art_letal = Soldado("artillero")  # daño=100, freq=0.2 -> 20 dps en area
v_torre_letal.torre.reservar([art_letal])
v_torre_letal.torre.agregar_soldado(art_letal)

convoy_muerto = Convoy(g2, [UnidadEnemiga("m1", "soldado_robot"), UnidadEnemiga("c1", "camion")])  # 50 HP y 100 HP
convoy_muerto.avanzar_tiempo(1.0, [v_torre_letal], alpha=0.0)  # mitad de vig1 (t=2.0)
assert convoy_muerto.vertice_actual is None and convoy_muerto.arista_actual is not None
pos_muerte = convoy_muerto.posicion_actual()

res_letal = convoy_muerto.aplicar_ataques_torres([v_torre_letal], dt=5.0)  # 100 dano en area -> mata ambas
assert len(convoy_muerto.unidades_vivas()) == 0
assert res_letal["recompensa_total"] == 150
assert convoy_muerto.llego_a_salida() is False

# Intentar avanzar y atacar despues de morir todas a mitad de arista no hace nada
tiempo_antes = convoy_muerto.tiempo_transcurrido
restante_antes = convoy_muerto.tiempo_restante_arista
assert convoy_muerto.avanzar_tiempo(5.0, [v_torre_letal], alpha=0.0) is False
assert convoy_muerto.tiempo_transcurrido == tiempo_antes
assert convoy_muerto.tiempo_restante_arista == restante_antes
assert convoy_muerto.posicion_actual() == pos_muerte
assert convoy_muerto.aplicar_ataques_torres([v_torre_letal], dt=5.0) == {
    "dano_total": 0.0,
    "eliminadas": [],
    "recompensa_total": 0,
}
print("Test 4 (casos borde: todas muertas mitad arista, alpha=0 vs alpha>0, sin torres): OK")
