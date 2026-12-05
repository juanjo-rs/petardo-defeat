import json

import _paths
from validador_escenario import validar_escenario

# 1. JSON bueno -> sin errores
with open(_paths.ESCENARIO_MINIMO, "r", encoding="utf-8") as f:
    datos = json.load(f)

errores = validar_escenario(datos)
assert errores == [], errores
print("ok: escenario_minimo valido")

# 2. Sin gm -> debe haber error
malo = dict(datos)
del malo["gm"]
errores = validar_escenario(malo)
assert any("gm" in e for e in errores), errores
print("ok: detecta falta de gm")

print("test_validador OK")
