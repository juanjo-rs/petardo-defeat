"""Constructors reject non-finite, non-positive, or malformed model data."""

from modelos.ge.aristaGE import AristaGE
from modelos.ge.helicoptero import Helicoptero
from modelos.ge.torre import Torre
from modelos.ge.verticeGE import VerticeGE
from modelos.gm.aristaGM import AristaGM
from modelos.gm.verticeGM import VerticeGM
from modelos.vertice import Vertice

b = VerticeGE("B", (1.0, 1.0), "base")
a = VerticeGE("A", (2.0, 1.0), "transito")

for args in (
    (b, a, True, "x1", -1.0, 1.0, 0.0, 1, 1, 1, False),
    (b, a, True, "x2", 1.0, float("nan"), 0.0, 1, 1, 1, False),
    (b, a, True, "x3", 1.0, 1.0, 0.5, -1, 0, -1, True),
):
    try:
        AristaGE(*args)
        raise AssertionError(f"AristaGE acepto parametros invalidos: {args}")
    except ValueError:
        pass

x = Vertice("X", (0.0, 0.0))
y = Vertice("Y", (1.0, 0.0))
for longitud, velocidad in ((-1, 1), (1, 0), (float("nan"), 1), (1, float("inf"))):
    try:
        AristaGM("bad", x, y, True, longitud, velocidad)
        raise AssertionError("AristaGM acepto longitud/velocidad invalida")
    except ValueError:
        pass

for coords in ((float("nan"), 1.0), (1.0, float("inf")), (1.0,)):
    try:
        VerticeGM("bad", coords, False, False)
        raise AssertionError("VerticeGM acepto coordenadas invalidas")
    except ValueError:
        pass
for args in ((float("nan"), 1.0), (1.0, float("inf")), (-1.0, 0.0)):
    try:
        VerticeGE("bad", (1.0, 1.0), "transito", radio_vigilancia=args[0], altura=args[1])
        raise AssertionError("VerticeGE acepto radio/altura invalida")
    except ValueError:
        pass

for args in ((float("nan"), 0.1), (1.0, float("inf")), (-1.0, 0.0)):
    try:
        Torre(*args)
        raise AssertionError("Torre acepto altura/beta invalida")
    except ValueError:
        pass

for args in (("H", float("nan"), 10, 1), ("H", 1, float("inf"), 1), ("H", 0, 10, 1)):
    try:
        Helicoptero(*args)
        raise AssertionError("Helicoptero acepto parametros invalidos")
    except ValueError:
        pass

print("OK: constructores rechazan datos invalidos")
