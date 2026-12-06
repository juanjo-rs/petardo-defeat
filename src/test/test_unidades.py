"""Only the three defensive specialities from the scenario are accepted."""

from modelos.ge.soldado import Soldado
from modelos.presupuesto import Presupuesto
from modelos.gm.unidadGM import UnidadEnemiga

presupuesto = Presupuesto(1000)
antes = presupuesto.resumen().copy()
for tipo in ("medico", "moto", "", None, ["artillero"]):
    try:
        presupuesto.comprar_soldado(tipo)
        raise AssertionError(f"Se acepto una especialidad inexistente: {tipo!r}")
    except ValueError:
        pass
    assert presupuesto.resumen() == antes

for tipo in ("medico", "moto", "tanque", None):
    if tipo in ("tanque",):
        continue
    try:
        Soldado(tipo)
        raise AssertionError(f"Soldado acepto una especialidad inexistente: {tipo!r}")
    except ValueError:
        pass

try:
    UnidadEnemiga("u-bad", "moto")
    raise AssertionError("UnidadEnemiga acepto un tipo inexistente")
except ValueError:
    pass

assert UnidadEnemiga("u1", "soldado_robot").resistencia_max == 50
print("OK: especialidades desconocidas rechazadas sin cambiar presupuesto")
