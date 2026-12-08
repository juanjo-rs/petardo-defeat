import _paths
from modelos.ge.verticeGE import VerticeGE
from modelos.ge.grafoGE import GrafoGE
from modelos.ge.torre import Torre
from modelos.ge.soldado import Soldado
from modelos.ge.helicoptero import Helicoptero
from modelos.presupuesto import Presupuesto
from modelos.simulacion import Simulacion

VELOCIDAD = 2.0


def crear_torre(id, x, y, ocupantes=0):
    """Create a tower vertex with an attached Torre instance."""
    # Candidate position that already became a tower, with `ocupantes` soldiers inside
    vertice = VerticeGE(id, (x, y), "candidato a torre", radio_vigilancia=5, altura=1)
    vertice.torre = Torre(altura=1, beta=0.0)
    for _ in range(ocupantes):
        soldado = Soldado("infanteria")
        vertice.torre.soldados.append(soldado)
        vertice.soldados_presentes.append(soldado)
    return vertice


def crear_grafo(vertices, base=None):
    """Build a small GE graph used by helicopter tests."""
    if base is None:
        base = VerticeGE("B", (1, 1), "base")
    grafo = GrafoGE(base, cantidad_k=3, personal_disponible=0)
    grafo.agregarVertice(base)
    for v in vertices:
        grafo.agregarVertice(v)
    return grafo


def crear_soldados_en_base(grafo, cantidad):
    """Purchase/register soldiers at the base for tests."""
    soldados = []
    for _ in range(cantidad):
        s = Soldado("infanteria")
        grafo.registrar_soldado(s)
        soldados.append(s)
    return soldados


def torres_del_grafo(grafo):
    """Return selected tower vertices of a GE graph."""
    return [v for v in grafo.vertices if v.torre is not None]


def verificar_capacidad(grafo):
    """Assert tower occupancy never exceeds capacity."""
    # Invariant: occupants + reservations never exceed the tower capacity
    for v in torres_del_grafo(grafo):
        total = len(v.torre.soldados) + v.torre.reservas
        assert total <= Torre.CAPACIDAD_MAXIMA, f"torre {v.id} sobreocupada: {total}"
        assert v.torre.reservas >= 0


def avanzar_hasta_terminar(grafo, dt, limite=200):
    """Advance simulation until a flight/movement finishes."""
    pasos = 0
    while any(h.en_vuelo for h in grafo.helicopteros) and pasos < limite:
        grafo.avanzar_vuelos(dt)
        verificar_capacidad(grafo)
        pasos += 1
    assert pasos < limite, "los vuelos no terminaron"


def capturar_estado(grafo, presupuesto):
    """Snapshot relevant GE/heli state for assertions."""
    return (
        tuple((h.usos_restantes, h.en_vuelo, len(h.soldados_abordo), h.vertice_actual.id, h.reservas_destino) for h in grafo.helicopteros),
        tuple(len(v.soldados_presentes) for v in grafo.vertices),
        tuple(s.en_transito for s in grafo.soldados),
        tuple((len(v.torre.soldados), v.torre.reservas) for v in torres_del_grafo(grafo)),
        (presupuesto.disponible, presupuesto.reservado, presupuesto.gastado),
        len(grafo.registro_eventos),
    )


# 0. Helicoptero: constructor validation and defaults
h = Helicoptero("H", velocidad=2.0, costo=100, usos_maximos=3)
assert h.capacidad_maxima == 4 and h.usos_restantes == 3 and not h.en_vuelo
assert h.soldados_abordo == [] and h.destino_actual is None and h.plan_paradas == []
assert h.esta_disponible() is True
h.usos_restantes = 0
assert h.esta_disponible() is False
h.usos_restantes = 1
h.en_vuelo = True
assert h.esta_disponible() is False
for args in ((0, 10, 1), (-1, 10, 1), (2, -1, 1), (2, 10, 0), (2, 10, 1.5)):
    try:
        Helicoptero("X", *args)
        assert False, f"Debio rechazar {args}"
    except ValueError:
        pass
print("Test 0 (Helicoptero: atributos y validacion): OK")

# 0b. registrar_helicoptero: starts at the base, no duplicates, vertex must belong to the graph
grafo0 = crear_grafo([crear_torre("T", 10, 1)])
heli0 = Helicoptero("H1", VELOCIDAD, 100, 2)
assert grafo0.registrar_helicoptero(heli0) is True and heli0.vertice_actual is grafo0.base
assert grafo0.registrar_helicoptero(heli0) is False
assert grafo0.registrar_helicoptero(Helicoptero("H1", VELOCIDAD, 100, 2)) is False
afuera = VerticeGE("AFUERA", (9, 9), "transito")
assert grafo0.registrar_helicoptero(Helicoptero("H9", VELOCIDAD, 100, 2, vertice_actual=afuera)) is False
print("Test 0b (registrar_helicoptero): OK")


# 1. Validations: when a check fails nothing is modified
def escenario_validacion():
    """Build a scenario used for rejection validation cases."""
    torre = crear_torre("TD", 10, 1)
    sin_torre = VerticeGE("TC", (6, 6), "candidato a torre", radio_vigilancia=5, altura=1)
    grafo = crear_grafo([torre, sin_torre, VerticeGE("H", (4, 5), "helipuerto")])
    heli = Helicoptero("H1", VELOCIDAD, 200, 2)
    grafo.registrar_helicoptero(heli)
    soldados = crear_soldados_en_base(grafo, 6)
    return {"grafo": grafo, "heli": heli, "soldados": soldados, "torre": torre, "sin_torre": sin_torre,
            "presupuesto": Presupuesto(1000), "base": grafo.base}


def caso_rechazado(nombre, preparar):
    """Assert that a flight request is rejected without side effects."""
    esc = escenario_validacion()
    args = preparar(esc)
    antes = capturar_estado(esc["grafo"], esc["presupuesto"])
    resultado = esc["grafo"].solicitar_vuelo(*args)
    assert resultado == (False, None), f"{nombre}: debio rechazar y dio {resultado}"
    assert capturar_estado(esc["grafo"], esc["presupuesto"]) == antes, f"{nombre}: modifico el estado"


def args_base(e, soldados=None, destino=None, presupuesto="auto"):
    """Default kwargs for a valid helicopter request."""
    if soldados is None:
        soldados = e["soldados"][:1]
    if destino is None:
        destino = e["torre"]
    if presupuesto == "auto":
        presupuesto = e["presupuesto"]
    return (e["heli"], e["base"], destino, soldados, presupuesto)


def sin_registrar(e):
    """Reject flight when helicopter is not registered."""
    e["grafo"].helicopteros.remove(e["heli"])
    return args_base(e)


def sin_usos(e):
    """Reject flight when the helicopter has no remaining uses."""
    e["heli"].usos_restantes = 0
    return args_base(e)


def ya_en_vuelo(e):
    """Reject flight when the helicopter is already flying."""
    e["heli"].en_vuelo = True
    return args_base(e)


def lejos_del_origen(e):
    """Reject flight when helicopter is not at origin."""
    e["heli"].vertice_actual = e["torre"]
    return args_base(e)


def origen_igual_destino(e):
    """Reject flight when origin equals destination."""
    return args_base(e, destino=e["base"])


def destino_fuera_del_grafo(e):
    """Reject flight when destination is not in GE."""
    return args_base(e, destino=VerticeGE("FUERA", (9, 9), "transito"))


def destino_candidato_sin_torre(e):
    """Reject landing on an unselected candidate."""
    return args_base(e, destino=e["sin_torre"])


def sin_soldados(e):
    """Reject flight with an empty passenger list."""
    return args_base(e, soldados=[])


def demasiados_soldados(e):
    """Reject flight exceeding helicopter capacity."""
    return args_base(e, soldados=e["soldados"][:5])


def soldado_repetido(e):
    """Reject flight with duplicate soldier references."""
    return args_base(e, soldados=[e["soldados"][0], e["soldados"][0]])


def soldado_no_registrado(e):
    """Reject flight with an unregistered soldier."""
    return args_base(e, soldados=[Soldado("infanteria")])


def soldado_ausente_del_origen(e):
    """Reject flight when a soldier is not at origin."""
    e["base"].soldados_presentes.remove(e["soldados"][0])
    return args_base(e)


def soldado_en_transito(e):
    """Reject flight when a soldier is already in transit."""
    e["soldados"][0].en_transito = True
    return args_base(e)


def presupuesto_insuficiente(e):
    """Reject flight when budget cannot cover the fee."""
    return args_base(e, presupuesto=Presupuesto(199))


def sin_presupuesto_con_costo(e):
    """Reject paid flight when no budget object is provided."""
    return args_base(e, presupuesto=None)


for nombre, preparar in (
    ("helicoptero no registrado", sin_registrar),
    ("sin usos", sin_usos),
    ("ya en vuelo", ya_en_vuelo),
    ("helicoptero lejos del origen", lejos_del_origen),
    ("origen igual a destino", origen_igual_destino),
    ("destino fuera del grafo", destino_fuera_del_grafo),
    ("destino candidato sin torre", destino_candidato_sin_torre),
    ("sin soldados", sin_soldados),
    ("mas de 4 soldados", demasiados_soldados),
    ("soldado repetido", soldado_repetido),
    ("soldado no registrado", soldado_no_registrado),
    ("soldado ausente del origen", soldado_ausente_del_origen),
    ("soldado en transito", soldado_en_transito),
    ("presupuesto insuficiente", presupuesto_insuficiente),
    ("sin presupuesto y con costo", sin_presupuesto_con_costo),
):
    caso_rechazado(nombre, preparar)
print("Test 1 (validaciones sin modificar estado): OK")

# 2. Flight time from the Euclidean distance and soldiers in transit
base = VerticeGE("B", (1, 1), "base")
destino = VerticeGE("H", (4, 5), "helipuerto")  # distance 5 from the base
grafo2 = crear_grafo([destino], base)
heli2 = Helicoptero("H1", 2.5, 0, 1)
grafo2.registrar_helicoptero(heli2)
s2 = crear_soldados_en_base(grafo2, 1)
assert heli2.calcular_tiempo_vuelo(base, destino) == 2.0
ok, tiempo = grafo2.solicitar_vuelo(heli2, base, destino, s2)  # cost 0: no budget needed
assert ok and tiempo == 2.0
assert heli2.en_vuelo and heli2.destino_actual is destino and s2[0].en_transito
assert s2[0] not in base.soldados_presentes and s2[0] not in destino.soldados_presentes
assert s2[0].puede_atacar(10) is False, "un soldado en vuelo no ataca"
grafo2.avanzar_vuelos(1.0)
assert heli2.en_vuelo and abs(heli2.tiempo_restante_tramo - 1.0) < 1e-9 and s2[0].en_transito
grafo2.avanzar_vuelos(1.0)
assert not heli2.en_vuelo and heli2.vertice_actual is destino
assert s2[0] in destino.soldados_presentes and not s2[0].en_transito
print("Test 2 (tiempo de vuelo por distancia euclidiana): OK")

# 3. Passenger limit: 5 rejected (also covered above), 4 accepted
esc3 = escenario_validacion()
assert esc3["grafo"].solicitar_vuelo(esc3["heli"], esc3["base"], esc3["torre"], esc3["soldados"][:5], esc3["presupuesto"]) == (False, None)
ok3, _ = esc3["grafo"].solicitar_vuelo(esc3["heli"], esc3["base"], esc3["torre"], esc3["soldados"][:4], esc3["presupuesto"])
assert ok3 and len(esc3["heli"].soldados_abordo) == 4
print("Test 3 (limite de 4 pasajeros): OK")


# 4. Surplus distribution: closest tower from the CURRENT position, ties by id, one fee, one use
def escenario_distribucion():
    """Build a surplus-distribution helicopter scenario."""
    # Distances (speed 2): B->TD 9 (4.5 s), TD->TX 4 and TD->TY 4 (tie), TX->TZ 4, TX->TY 5.66
    td = crear_torre("TD", 10, 1, ocupantes=2)   # 1 free slot
    ty = crear_torre("TY", 14, 1, ocupantes=0)   # inserted before TX on purpose
    tx = crear_torre("TX", 10, 5, ocupantes=2)   # 1 free slot
    tz = crear_torre("TZ", 10, 9, ocupantes=0)
    tw = crear_torre("TW", 1, 5, ocupantes=0)    # decoy: closest to the base, far from every landing
    grafo = crear_grafo([td, ty, tx, tz, tw])
    heli = Helicoptero("H1", VELOCIDAD, 200, 3)
    grafo.registrar_helicoptero(heli)
    soldados = crear_soldados_en_base(grafo, 4)
    presupuesto = Presupuesto(1000)
    return grafo, heli, soldados, presupuesto, {"TD": td, "TY": ty, "TX": tx, "TZ": tz, "TW": tw}


def verificar_distribucion(grafo, heli, soldados, presupuesto, torres):
    """Assert surplus passengers were assigned correctly."""
    assert len(torres["TD"].torre.soldados) == 3 and soldados[0] in torres["TD"].torre.soldados
    assert len(torres["TX"].torre.soldados) == 3 and soldados[1] in torres["TX"].torre.soldados
    assert len(torres["TZ"].torre.soldados) == 2
    assert soldados[2] in torres["TZ"].torre.soldados and soldados[3] in torres["TZ"].torre.soldados
    assert len(torres["TY"].torre.soldados) == 0, "TY es mas lejana desde TX que TZ"
    assert len(torres["TW"].torre.soldados) == 0, "la distancia se mide desde la posicion actual, no desde la base"
    for t in torres.values():
        assert t.torre.reservas == 0
    assert not heli.en_vuelo and heli.vertice_actual is torres["TZ"]
    assert not any(s.en_transito for s in soldados) and len(grafo.base.soldados_presentes) == 0
    # one fee and one use for the whole chain of legs
    assert heli.usos_restantes == 2
    assert (presupuesto.disponible, presupuesto.reservado, presupuesto.gastado) == (800, 0, 200)
    # arrival instants are the exact landing times: 4.5, 6.5 and 8.5 seconds
    assert abs(soldados[0].tiempo_llegada - 4.5) < 1e-9
    assert abs(soldados[1].tiempo_llegada - 6.5) < 1e-9
    assert abs(soldados[2].tiempo_llegada - 8.5) < 1e-9 and abs(soldados[3].tiempo_llegada - 8.5) < 1e-9
    assert soldados[0].puede_atacar(4.5) is False and soldados[0].puede_atacar(4.6) is True


grafo4, heli4, soldados4, presupuesto4, torres4 = escenario_distribucion()
ok4, t4 = grafo4.solicitar_vuelo(heli4, grafo4.base, torres4["TD"], soldados4, presupuesto4)
assert ok4 and t4 == 4.5
assert torres4["TD"].torre.reservas == 1, "solo se reserva el cupo libre del destino"
assert (presupuesto4.disponible, presupuesto4.gastado) == (800, 200)
eventos4 = grafo4.avanzar_vuelos(20.0)  # several landings inside a single dt
verificar_distribucion(grafo4, heli4, soldados4, presupuesto4, torres4)
mensajes4 = [m for (_t, m) in eventos4]
assert any("redirige" in m and "TX" in m for m in mensajes4), mensajes4
assert any("redirige" in m and "TZ" in m for m in mensajes4), mensajes4
assert any("termino su operacion" in m for m in mensajes4)
assert [t for (t, m) in eventos4 if "aterrizo" in m] == [4.5, 6.5, 8.5]

# same result advancing in small steps
grafo4b, heli4b, soldados4b, presupuesto4b, torres4b = escenario_distribucion()
grafo4b.solicitar_vuelo(heli4b, grafo4b.base, torres4b["TD"], soldados4b, presupuesto4b)
avanzar_hasta_terminar(grafo4b, 0.25)
verificar_distribucion(grafo4b, heli4b, soldados4b, presupuesto4b, torres4b)
print("Test 4 (excedentes por distancia, desempate por id, un solo cobro y uso): OK")

# 4b. A helicopter without remaining uses can not fly again
grafo4c = crear_grafo([crear_torre("TD", 10, 1)])
heli4c = Helicoptero("H1", VELOCIDAD, 0, 1)
grafo4c.registrar_helicoptero(heli4c)
s4c = crear_soldados_en_base(grafo4c, 2)
assert grafo4c.solicitar_vuelo(heli4c, grafo4c.base, grafo4c.vertices[1], s4c[:1])[0] is True
avanzar_hasta_terminar(grafo4c, 1.0)
assert heli4c.usos_restantes == 0 and heli4c.esta_disponible() is False
assert grafo4c.solicitar_vuelo(heli4c, heli4c.vertice_actual, grafo4c.base, [], None) == (False, None)
print("Test 4b (sin usos restantes no vuela): OK")

# 5. No tower with free slots: the surplus returns to the base
td5 = crear_torre("TD", 10, 1, ocupantes=3)
tx5 = crear_torre("TX", 10, 5, ocupantes=3)
grafo5 = crear_grafo([td5, tx5])
heli5 = Helicoptero("H1", VELOCIDAD, 0, 1)
grafo5.registrar_helicoptero(heli5)
s5 = crear_soldados_en_base(grafo5, 2)
assert grafo5.solicitar_vuelo(heli5, grafo5.base, td5, s5)[0] is True
assert td5.torre.reservas == 0, "la torre llena no recibe reservas"
eventos5 = grafo5.avanzar_vuelos(30.0)
assert not heli5.en_vuelo and heli5.vertice_actual is grafo5.base
assert all(s in grafo5.base.soldados_presentes and not s.en_transito for s in s5)
assert all(s.tiempo_llegada is None for s in s5)
assert len(td5.torre.soldados) == 3 and len(tx5.torre.soldados) == 3
assert heli5.usos_restantes == 0
assert any("regresa a la base" in m for (_t, m) in eventos5)
assert [t for (t, m) in eventos5 if "aterrizo" in m] == [4.5, 9.0], eventos5
print("Test 5 (retorno a la base sin cupo en torres): OK")

# 6. A non-tower destination receives every soldier
heli_pad = VerticeGE("HP", (4, 5), "helipuerto")
grafo6 = crear_grafo([heli_pad])
heli6 = Helicoptero("H1", VELOCIDAD, 0, 1)
grafo6.registrar_helicoptero(heli6)
s6 = crear_soldados_en_base(grafo6, 3)
assert grafo6.solicitar_vuelo(heli6, grafo6.base, heli_pad, s6)[0] is True
avanzar_hasta_terminar(grafo6, 0.5)
assert all(s in heli_pad.soldados_presentes and not s.en_transito for s in s6)
assert not heli6.en_vuelo and heli6.vertice_actual is heli_pad
print("Test 6 (destino sin torre: desembarcan todos): OK")

# 7. Two simultaneous helicopters (and ground troops) never over-fill a tower
td7 = crear_torre("TD", 10, 1)           # 3 free slots, both helicopters aim at it
tw7 = crear_torre("TW", 10, 9)           # far away tower
grafo7 = crear_grafo([td7, tw7])
helis7 = [Helicoptero("HA", VELOCIDAD, 0, 1), Helicoptero("HB", VELOCIDAD, 0, 1)]
for hx in helis7:
    grafo7.registrar_helicoptero(hx)
s7 = crear_soldados_en_base(grafo7, 6)
soldado_terrestre = Soldado("infanteria")
soldado_terrestre.en_transito = True
assert tw7.torre.reservar([soldado_terrestre]) is True  # a ground movement already reserved a slot at TW

assert grafo7.solicitar_vuelo(helis7[0], grafo7.base, td7, s7[:3])[0] is True
assert grafo7.solicitar_vuelo(helis7[1], grafo7.base, td7, s7[3:])[0] is True
assert td7.torre.reservas == 3 and helis7[0].reservas_destino == 3 and helis7[1].reservas_destino == 0
verificar_capacidad(grafo7)
avanzar_hasta_terminar(grafo7, 0.5)
assert len(td7.torre.soldados) == 3 and all(s in td7.torre.soldados for s in s7[:3])
assert len(tw7.torre.soldados) == 2 and tw7.torre.reservas == 1, "queda la reserva terrestre intacta"
assert all(s in tw7.torre.soldados for s in s7[3:5])
assert s7[5] in grafo7.base.soldados_presentes and not s7[5].en_transito
assert helis7[1].vertice_actual is grafo7.base
# the ground soldier finally arrives into its own reservation: the tower is exactly full
tw7.torre.agregar_soldado(soldado_terrestre, 99.0)
assert len(tw7.torre.soldados) == 3 and tw7.torre.reservas == 0
verificar_capacidad(grafo7)
print("Test 7 (reservas con helicopteros simultaneos y tropas terrestres): OK")

# 8. Simulacion advances the flights with its own clock
sim = Simulacion.desde_json(str(_paths.ROOT / "escenario_demo.json"))
ge = sim.grafo_ge
heli_sim = Helicoptero("H1", VELOCIDAD, 100, 1)
assert ge.registrar_helicoptero(heli_sim)
soldado_sim = Soldado("infanteria")
ge.registrar_soldado(soldado_sim)
helipuerto = [v for v in ge.vertices if v.tipo_posicion == "helipuerto"][0]
assert ge.solicitar_vuelo(heli_sim, ge.base, helipuerto, [soldado_sim], sim.presupuesto)[0] is True
assert sim.presupuesto.gastado == 100
mensajes_sim = []
while heli_sim.en_vuelo and sim.estado == "en_curso":
    mensajes_sim.extend(sim.avanzar(0.25))
assert not heli_sim.en_vuelo and soldado_sim in helipuerto.soldados_presentes
assert any("helicoptero" in m for m in mensajes_sim)
print("Test 8 (Simulacion integra avanzar_vuelos): OK")
