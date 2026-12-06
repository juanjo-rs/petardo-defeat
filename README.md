# Comandante P. Tardo

Simulación de defensa con dos grafos (GM laberinto + GE elevado), convoy enemigo, torres, presupuesto, helicópteros y vista en Pygame.

Ruta local recomendada (fuera de OneDrive): `C:\Users\user\dev\ComandantPtardo`

## Requisitos

- Python 3.10+ (probado también en 3.14)
- Dependencias:

```powershell
cd C:\Users\user\dev\ComandantPtardo
pip install -r requirements.txt
```

En Python 3.14 usar `pygame-ce` (ya viene en `requirements.txt`).

## Correr el juego

```powershell
cd C:\Users\user\dev\ComandantPtardo\src
python -m vista.main
```

O desde la raíz:

```powershell
cd C:\Users\user\dev\ComandantPtardo
$env:PYTHONPATH="src"
python -m vista.main
```

1. Elige un JSON (`escenario_minimo.json` o `escenario_demo.json`, o súbelo con **O**).
2. Lee el tutorial de 3 pasos.
3. En combate el juego **empieza en pausa**: compra y envía tropas; luego **ESPACIO**.
4. La caja amarilla **QUE HACER AHORA** indica el siguiente paso.

Controles rápidos: `1/2/3` comprar · clic izq/der origen/destino · `D` enviar · `ESPACIO` pausa · `I` ayuda · `R` reiniciar · `L` leyenda.

## Tests

```powershell
cd C:\Users\user\dev\ComandantPtardo
python src/test/run_all.py
```

## Documentación

- [Manual de usuario](docs/manual_usuario.md)
- [Manual técnico](docs/manual_tecnico.md)

## Estructura

```
src/
  modelos/              # GE, GM, simulacion, presupuesto
  vista/                # Pygame + guia de juego
  test/                 # pruebas (sin Pygame obligatorias)
  validador_escenario.py
docs/
  manual_usuario.md
  manual_tecnico.md
escenario_minimo.json
escenario_demo.json
```

## Presupuesto y costos de soldados

- **Costos:** `infanteria` = $100, `francotirador` = $300, `artillero` = $500.
- **Recompensas por baja:** `soldado_robot` = +$50, `camion` = +$100, `tanque` = +$150.
- **Reglas (`Presupuesto`):**
  - `reservar` → `disponible` baja, `reservado` sube
  - `confirmar` → `reservado` pasa a `gastado`
  - `liberar` → cancela reserva
  - `ingresar` → suma recompensas a `disponible` y `total_ingresado`
  - Invariante: `disponible + reservado + gastado == total_ingresado`
- **Ejemplo numérico:** inicio con `$500` (`disp=500, res=0, gast=0, total=500`) → compras 1 `francotirador` (`$300` en `GrafoGE` se confirma: `disp=200, res=0, gast=300`) → reservas `$100` para vuelo (`disp=100, res=100, gast=300`) → eliminas 1 `camion` (`+$100`: `disp=200, res=100, gast=300, total=600`). Siempre `200 + 100 + 300 == 600`.
