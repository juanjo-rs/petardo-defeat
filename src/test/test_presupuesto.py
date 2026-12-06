import _paths
from modelos.presupuesto import Presupuesto, comprar_soldado
from modelos.ge.soldado import Soldado
from modelos.ge.verticeGE import VerticeGE

# 1. Prueba basica de Presupuesto: puede_gastar, reservar, confirmar, liberar, ingresar
p = Presupuesto(500)
assert p.puede_gastar(500) is True
assert p.puede_gastar(501) is False
assert p.puede_gastar(-10) is False

assert p.reservar(300) is True
assert p.disponible == 200
assert p.reservado == 300
assert p.gastado == 0
assert p.puede_gastar(250) is False

# Confirmar pasa de reservado a gastado
assert p.confirmar(300) is None
assert p.reservado == 0
assert p.gastado == 300
assert p.disponible == 200

# Reservar y liberar suelta la reserva de vuelta a disponible
assert p.reservar(150) is True
assert p.disponible == 50
assert p.reservado == 150
assert p.liberar(150) is None
assert p.disponible == 200
assert p.reservado == 0

# Ingresar suma a disponible
assert p.ingresar(100) is None
assert p.disponible == 300

# Errores esperados en montos invalidos
for fn in (lambda: p.confirmar(10), lambda: p.liberar(10), lambda: p.ingresar(-5)):
    try:
        fn()
        assert False, "Debio lanzar ValueError"
    except ValueError:
        pass

print("Test 1 (Presupuesto metodos y reservas): OK")

# 2. Prueba de comprar_soldado: usa reservar + si ok crea soldado; si falla, no crea nada
base = VerticeGE("B1", (1.0, 1.0), "base")
p2 = Presupuesto(350)

# Francotirador cuesta 300 -> debe reservar 300 y crear Soldado
s1 = p2.comprar_soldado("francotirador", base=base)
assert isinstance(s1, Soldado)
assert s1.unidad == "francotirador"
assert s1.costo == 300
assert p2.disponible == 50
assert p2.reservado == 300
assert len(base.soldados_presentes) == 1

# Infanteria cuesta 100, solo quedan 50 -> falla, retorna None y no crea nada
s2 = comprar_soldado(p2, "infanteria", base=base)
assert s2 is None
assert p2.disponible == 50
assert p2.reservado == 300
assert len(base.soldados_presentes) == 1

# Confirmar compra directa y verificar invariante contable + resumen()
p2.confirmar(300)
resumen = p2.resumen()
assert resumen == {"disponible": 50, "reservado": 0, "gastado": 300, "total_ingresado": 350}
assert resumen["disponible"] + resumen["reservado"] + resumen["gastado"] == resumen["total_ingresado"]

# Compra con confirmar=True
p3 = Presupuesto(600)
s3 = p3.comprar_soldado("artillero", base=base, confirmar=True)
assert s3 is not None and s3.costo == 500
assert p3.disponible == 100 and p3.reservado == 0 and p3.gastado == 500

print("Test 2 (comprar_soldado con reservar/confirmar y resumen): OK")

# 3. Prueba de recompensas al destruir unidades cuadrando con Presupuesto/HUD
from modelos.gm.verticeGM import VerticeGM
from modelos.gm.aristaGM import AristaGM
from modelos.gm.grafoGM import GrafoGM
from modelos.gm.convoyGM import Convoy
from modelos.gm.unidadGM import UnidadEnemiga
from modelos.ge.torre import Torre

e = VerticeGM("E", (1, 1), True, False)
s = VerticeGM("S", (11, 1), False, True)
gm = GrafoGM(dirigido=False)
gm.agregarArista(AristaGM("c1", e, s, True, 10, 2))
gm.validar_entrada_salida(e, s)

torre_v = VerticeGE("T1", (3, 1), "candidato a torre", radio_vigilancia=25, altura=2)
torre_v.torre = Torre(altura=2, beta=0.5)
art = Soldado("artillero")  # daño=100, freq=0.2 -> 20 dps, area
torre_v.torre.reservar([art])
torre_v.torre.agregar_soldado(art)

p_combate = Presupuesto(200)
convoy = Convoy(gm, [UnidadEnemiga("m1", "soldado_robot"), UnidadEnemiga("c1", "camion")])  # recompensas: 50 + 100 = 150
convoy.avanzar_tiempo(1.0, [torre_v], alpha=0.0)
res_ataque = convoy.aplicar_ataques_torres([torre_v], dt=5.0, presupuesto=p_combate)  # 100 dano en area -> mata ambas
assert len(res_ataque["eliminadas"]) == 2
assert res_ataque["recompensa_total"] == 150
assert p_combate.disponible == 350
assert p_combate.total_ingresado == 350
assert p_combate.resumen()["disponible"] + p_combate.resumen()["reservado"] + p_combate.resumen()["gastado"] == 350
print("Test 3 (recompensas al destruir unidades cuadran con presupuesto): OK")
