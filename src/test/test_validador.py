import json
import copy

import _paths
from validador_escenario import validar_escenario

# 1. JSON minimo bueno
with open(_paths.ESCENARIO_MINIMO, "r", encoding="utf-8") as f:
    datos = json.load(f)

errores = validar_escenario(datos)
assert errores == [], errores
print("ok: escenario_minimo valido")

# 2. JSON demo bueno
ruta_demo = _paths.ROOT / "escenario_demo.json"
with open(ruta_demo, "r", encoding="utf-8") as f:
    demo = json.load(f)
errores = validar_escenario(demo)
assert errores == [], errores
print("ok: escenario_demo valido")

# 3. Sin gm
malo = dict(datos)
del malo["gm"]
errores = validar_escenario(malo)
assert any("gm" in e for e in errores), errores
print("ok: detecta falta de gm")

# 4. arista con extremo inexistente
malo = copy.deepcopy(datos)
malo["gm"]["aristas"][0]["fin"] = "NO_EXISTE"
errores = validar_escenario(malo)
assert any("NO_EXISTE" in e for e in errores), errores
print("ok: detecta arista invalida")

# 5. tiempo_max invalido
malo = copy.deepcopy(datos)
malo["tiempo_max"] = 0
errores = validar_escenario(malo)
assert any("tiempo_max" in e for e in errores), errores
print("ok: detecta tiempo_max invalido")

# 6. convoy vacio
malo = copy.deepcopy(datos)
malo["convoy"] = {"tanque": 0, "camion": 0, "soldado_robot": 0}
errores = validar_escenario(malo)
assert any("unidad" in e for e in errores), errores
print("ok: detecta convoy vacio")

# 7. helicoptero con vertice_inicial invalido
malo = copy.deepcopy(datos)
malo["helicopteros"] = [
    {"id": "h_malo", "velocidad": 5.0, "costo": 100, "usos_maximos": 1, "vertice_inicial": "NO_EXISTE"}
]
errores = validar_escenario(malo)
assert any("vertice_inicial" in e for e in errores), errores
print("ok: detecta heli con vertice invalido")

# 8. K representa un maximo: puede superar el numero de candidatos.
malo = copy.deepcopy(datos)
malo["k_torres"] = 99
errores = validar_escenario(malo)
assert errores == [], errores
print("ok: permite K superior a los candidatos")

# 9. Identificadores JSON no hashables producen errores descriptivos, no TypeError.
malo = copy.deepcopy(datos)
malo["gm"]["vertices"][1]["id"] = ["id-invalido"]
malo["gm"]["aristas"][0]["inicio"] = {"id": "E"}
malo["ge"]["vertices"][1]["id"] = ["otro-id-invalido"]
malo["helicopteros"][0]["vertice_inicial"] = ["B1"]
errores = validar_escenario(malo)
assert errores and any("identificador" in e or "id valido" in e for e in errores), errores
print("ok: detecta identificadores JSON malformados sin lanzar excepciones")

print("test_validador OK")
