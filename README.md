# Comandante P. Tardo

Simulación de defensa con dos grafos (GM laberinto + GE elevado), convoy enemigo, torres, presupuesto, helicópteros y vista en Pygame.

## Requisitos

- Python 3.10+ (probado también en 3.14)
- Dependencias:

```powershell
pip install -r requirements.txt
```

En Python 3.14 usar `pygame-ce` (ya viene en `requirements.txt`).

## Correr el juego

Desde la carpeta `src`:

```powershell
cd src
python -m vista.main
```

O desde la raíz:

```powershell
$env:PYTHONPATH="src"
python -m vista.main
```

Escenarios en la raíz: `escenario_minimo.json`, `escenario_demo.json`.

## Tests

```powershell
python src/test/test_validador.py
python src/test/test_simulacion.py
python src/test/test_integracion.py
python src/test/test_presupuesto.py
python src/test/test_convoy_gm.py
python src/test/test_grafo_gm.py
python src/test/test_grafo_ge.py
python src/test/test_helicoptero.py
```

## Estructura

```
src/
  modelos/     # GE, GM, simulacion, presupuesto
  vista/       # Pygame
  test/        # pruebas
  validador_escenario.py
```

## Presupuesto y costos de soldados

- **Costos de soldados:** `infanteria` = $100, `francotirador` = $300, `artillero` = $500.
- **Reglas de gasto (`Presupuesto`):**
  - `reservar(monto)`: descuenta de `disponible` y suma a `reservado` si hay saldo suficiente.
  - `confirmar(monto)`: mueve de `reservado` a `gastado` (al comprar en `GrafoGE` o confirmar compra/vuelo).
  - `liberar(monto)`: devuelve de `reservado` a `disponible` si una operación se cancela.
  - `ingresar(monto)`: suma a `disponible` y a `total_ingresado` (ej. recompensas al eliminar unidades del convoy).
  - **Invariante contable:** siempre se cumple `disponible + reservado + gastado == total_ingresado`.
