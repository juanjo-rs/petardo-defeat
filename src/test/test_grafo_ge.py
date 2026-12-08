import _paths
from modelos.ge.verticeGE import VerticeGE
from modelos.gm.verticeGM import VerticeGM
from modelos.ge.aristaGE import AristaGE
from modelos.gm.aristaGM import AristaGM
from modelos.ge.grafoGE import GrafoGE
from modelos.gm.grafoGM import GrafoGM
from modelos.gm.convoyGM import Convoy
from modelos.gm.unidadGM import UnidadEnemiga
from modelos.ge.torre import Torre
from modelos.ge.soldado import Soldado


def crear_arista(id, u, v, pie, moto=1.0, es_puente=False, resistencia=3, reconstruccion=5.0, personas=1):
    """Build a test AristaGE with default bridge parameters."""
    return AristaGE(u, v, True, id, pie, moto, reconstruccion, resistencia, resistencia, personas, es_puente)


# 1. Prim only reaches the connected component of the base
b = VerticeGE("B", (1, 1), "base")
a = VerticeGE("A", (3, 1), "candidato a torre", radio_vigilancia=3, altura=1)
c = VerticeGE("C", (5, 1), "candidato a torre", radio_vigilancia=1, altura=1)
x = VerticeGE("X", (50, 50), "candidato a torre", radio_vigilancia=100, altura=1)
y = VerticeGE("Y", (52, 50), "transito")
g1 = GrafoGE(b, cantidad_k=2, personal_disponible=0)
g1.agregarArista(crear_arista("e1", b, a, 2))
g1.agregarArista(crear_arista("e2", a, c, 2))
g1.agregarArista(crear_arista("e3", x, y, 1))  # other component: not reachable from the base
arbol = g1.prim(b)
assert set(arbol.keys()) == {b, a, c}, "El arbol solo debe incluir la componente de la base"
tiempos = g1._calcular_tiempos()
assert tiempos == {b: 0, a: 2, c: 4}
assert x not in tiempos and y not in tiempos
assert g1.prim(a) is None  # Prim must start at the base
print("Test 1 (prim con GE no conexo): OK")

# 2. Documented tie-break: smaller time, then lexicographically smaller edge id
b2 = VerticeGE("B", (1, 1), "base")
p2 = VerticeGE("P", (5, 1), "transito")
q2 = VerticeGE("Q", (5, 5), "transito")
g2 = GrafoGE(b2, cantidad_k=1, personal_disponible=0)
g2.agregarArista(crear_arista("z", b2, p2, 3))
g2.agregarArista(crear_arista("a", b2, q2, 3))
g2.agregarArista(crear_arista("m", p2, q2, 3))
arbol2 = g2.prim(b2)
ids_arbol = set()
for vertice in arbol2:
    for vecino, arista in arbol2[vertice]:
        ids_arbol.add(arista.id)
assert ids_arbol == {"a", "m"}, f"Desempate esperado a+m, dio {ids_arbol}"
print("Test 2 (desempate de Prim): OK")

# 3. Position types are validated and there is exactly one base
try:
    VerticeGE("Z", (1, 1), "volcan")
    assert False, "Debio rechazar un tipo invalido"
except ValueError:
    pass
try:
    VerticeGE("Z", (0, 1), "transito")
    assert False, "Debio rechazar coordenadas no positivas"
except ValueError:
    pass
assert VerticeGE("Z", (1, 1), "Tránsito").tipo_posicion == "transito"
try:
    g1.agregarVertice(VerticeGE("B2", (9, 9), "base"))
    assert False, "Debio rechazar una segunda base"
except ValueError:
    pass
try:
    GrafoGE(a, 1, 0)
    assert False, "La base de GrafoGE debe ser de tipo base"
except ValueError:
    pass
print("Test 3a (validacion de tipos y base unica): OK")

# 3b. Tower selection: candidates outside the base component can not be selected
vm1 = VerticeGM("m1", (4, 2), True, False)
vm2 = VerticeGM("m2", (4, 4), False, True)
corredor = AristaGM("c1", vm1, vm2, True, 2, 1)  # midpoint (4, 3)
assert a.alcanza_corredor(corredor)       # distance ~2.24 <= RV 3
assert not c.alcanza_corredor(corredor)
assert x.alcanza_corredor(corredor)  # X reaches it, but it is outside the base component
torres = g1._determinar_torres([corredor])
assert torres == [a], f"Solo A aporta cobertura nueva, dio {[t.id for t in torres]}"
assert corredor.vigilado and x.torre is None
print("Test 3b (seleccion de torres sin acoplar GE con GM): OK")

# 5. Bridge reconstruction: staff is limited and waiting bridges go to the queue
b5 = VerticeGE("B", (1, 1), "base")
a5 = VerticeGE("A", (10, 1), "transito")
t5 = VerticeGE("T", (20, 1), "transito")
g5 = GrafoGE(b5, cantidad_k=1, personal_disponible=2)
p1 = crear_arista("p1", b5, a5, 10, 2, es_puente=True, resistencia=1, reconstruccion=5.0, personas=2)
p2b = crear_arista("p2", a5, t5, 10, 2, es_puente=True, resistencia=1, reconstruccion=3.0, personas=2)
g5.agregarArista(p1)
g5.agregarArista(p2b)

assert g5.registrar_paso_puente(p2b, "pie") is False and p2b.resistencia_actual == 1  # walking does not wear
assert g5.registrar_paso_puente(p1, "moto") is True
assert not p1.habilitado and p1.en_reconstruccion and p1 in g5.puentes_en_reconstruccion
assert g5.personal_disponible == 0
assert g5.registrar_paso_puente(p2b, "moto") is True
assert not p2b.habilitado and not p2b.en_reconstruccion, "Sin personal debe quedar en cola, no reconstruyendose"
assert p2b in g5.cola_reconstruccion and p2b.tiempo_restante_reconstruccion == 3.0

assert g5.actualizar_puentes(4) == []
assert p2b.tiempo_restante_reconstruccion == 3.0, "El puente en cola no debe avanzar"
assert g5.actualizar_puentes(1) == [p1]
assert p1.habilitado and p1.resistencia_actual == p1.resistencia_max
assert p2b.en_reconstruccion and p2b in g5.puentes_en_reconstruccion and g5.personal_disponible == 0
assert g5.actualizar_puentes(3) == [p2b]
assert p2b.habilitado and g5.personal_disponible == 2 and len(g5.cola_reconstruccion) == 0
print("Test 5 (reconstruccion con cola y personal): OK")

# 6a. Request validation: when a check fails the state does not change
bb = VerticeGE("B", (1, 1), "base")
aa = VerticeGE("A", (10, 1), "transito")
tt = VerticeGE("T", (20, 1), "candidato a torre")
cc = VerticeGE("C", (10, 10), "transito")
nn = VerticeGE("N", (20, 10), "transito")
g6 = GrafoGE(bb, cantidad_k=1, personal_disponible=1)
pa = crear_arista("pa", bb, aa, 10, 2)
pp = crear_arista("pp", aa, tt, 10, 2, es_puente=True, resistencia=1, reconstruccion=6.0, personas=1)
alt1 = crear_arista("alt1", aa, nn, 20, 5)
alt2 = crear_arista("alt2", nn, tt, 20, 5)
for ar in (pa, pp, alt1, alt2):
    g6.agregarArista(ar)
g6.agregarVertice(cc)

s1 = Soldado("infanteria")
s2 = Soldado("francotirador")
s3 = Soldado("artillero")
intruso = Soldado("infanteria")  # never registered
for s in (s1, s2, s3):
    g6.registrar_soldado(s)
assert g6.registrar_soldado(s1) is False and len(g6.soldados) == 3

# T is a candidate without tower: it can not receive soldiers
assert g6.solicitar_desplazamiento(bb, tt, [s1], "moto") == (False, [], None)
tt.torre = Torre(altura=1, beta=0.0)
assert g6.solicitar_desplazamiento(bb, tt, [intruso], "moto") == (False, [], None)
assert g6.solicitar_desplazamiento(bb, cc, [s1], "moto") == (False, [], None)  # C has no route
assert g6.solicitar_desplazamiento(bb, tt, [s1, s1], "moto") == (False, [], None)
assert g6.solicitar_desplazamiento(bb, tt, [s1, s2], "pie") == (False, [], None)
assert len(bb.soldados_presentes) == 3 and tt.torre.reservas == 0 and not s1.en_transito
assert len(g6.desplazamientos) == 0
print("Test 6a (validaciones sin modificar estado): OK")

# 6b. In-progress movements: bridge collapse, recalculation and stopped soldiers
ok1, ruta1, tiempo1 = g6.solicitar_desplazamiento(bb, tt, [s1], "moto")   # B-A-T by motorcycle (4 s)
ok2, ruta2, tiempo2 = g6.solicitar_desplazamiento(bb, tt, [s2], "pie")    # B-A-T on foot (20 s)
assert ok1 and ok2 and tiempo1 == 4 and tiempo2 == 20
assert s1.en_transito and s2.en_transito and tt.torre.reservas == 2 and len(bb.soldados_presentes) == 1
d1, d2 = g6.desplazamientos[0], g6.desplazamientos[1]

g6.avanzar_desplazamientos(4)  # d1 crosses the bridge pp at t=4 and destroys it
assert d1.estado == "completado" and s1 in tt.torre.soldados and not s1.en_transito
assert not pp.habilitado and pp.en_reconstruccion
# d2 had not entered pp: it recalculates through N from the next valid vertex (A)
assert d2.estado == "en_curso"
assert [tramo[1].id for tramo in d2.ruta] == ["A", "N", "T"], [tramo[1].id for tramo in d2.ruta]
print("Test 6b (recalculo por colapso de puente): OK")

# 6c. Stopped soldiers resume when connectivity returns
alt1.habilitado = False  # the alternative corridor is also unavailable
g6._recalcular_ruta(d2)  # no route left: d2 finishes its current leg and stops at A
assert d2.estado == "en_curso" and [tr[1].id for tr in d2.ruta] == ["A"]
g6.avanzar_desplazamientos(20)
assert d2.estado == "detenido" and d2.vertice_actual == aa
assert s2.en_transito and s2 not in tt.torre.soldados
assert any("detenido" in mensaje for (_t, mensaje) in g6.registro_eventos)

g6.actualizar_puentes(6)  # pp is rebuilt -> stopped movements retry
assert pp.habilitado and d2.estado == "en_curso"
g6.avanzar_desplazamientos(10)
assert d2.estado == "completado" and s2 in tt.torre.soldados and s2 in tt.soldados_presentes
assert tt.torre.reservas == 0 and not s2.en_transito
print("Test 6c (detenido y reanudacion): OK")

# 7. A soldier attacks only in a combat update after arriving at the tower
assert s2.tiempo_llegada is not None
assert s2.puede_atacar(s2.tiempo_llegada) is False
assert s2.puede_atacar(s2.tiempo_llegada + 0.5) is True

e = VerticeGM("E", (0, 0), True, False)
s = VerticeGM("S", (10, 0), False, True)
gm = GrafoGM(dirigido=False)
gm.agregarArista(AristaGM("c1", e, s, True, 10, 1))
assert gm.validar_entrada_salida(e, s)
torre_v = VerticeGE("T9", (1, 1), "candidato a torre", radio_vigilancia=25, altura=1)
torre_v.torre = Torre(altura=1, beta=0.0)
franco = Soldado("francotirador")
torre_v.torre.reservar([franco])
torre_v.torre.agregar_soldado(franco, tiempo_llegada=5.0)
convoy = Convoy(gm, [UnidadEnemiga("u1", "tanque")])
assert convoy.aplicar_ataques_torres([torre_v], dt=1.0, tiempo_actual=5.0)["dano_total"] == 0
assert convoy.aplicar_ataques_torres([torre_v], dt=1.0, tiempo_actual=6.0)["dano_total"] > 0
print("Test 7 (ataque en el siguiente instante de combate): OK")

# 8. A full tower (occupants + confirmed reservations) rejects new requests without changing state
s4 = Soldado("infanteria")
s5 = Soldado("infanteria")
g6.registrar_soldado(s4)
g6.registrar_soldado(s5)
assert g6.solicitar_desplazamiento(bb, tt, [s3], "moto")[0] is True   # tower: s1, s2 + reservation for s3
reservas_antes = tt.torre.reservas
presentes_antes = len(bb.soldados_presentes)
assert g6.solicitar_desplazamiento(bb, tt, [s4], "moto") == (False, [], None)
assert tt.torre.reservas == reservas_antes and len(bb.soldados_presentes) == presentes_antes and not s4.en_transito
print("Test 8 (torre llena rechaza sin modificar estado): OK")
