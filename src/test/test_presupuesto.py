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

print("Test 2 (comprar_soldado con reservar): OK")
