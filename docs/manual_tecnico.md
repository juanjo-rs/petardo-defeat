# Manual técnico — Comandante P. Tardo

> Esqueleto para la entrega. Completar análisis de complejidad y sección de IA con el equipo.

## 1. Modelo de dominio

| Entidad | Responsabilidad |
|---------|-----------------|
| `Grafo` / `Vertice` / `Arista` | Base de grafos propios (sin NetworkX) |
| `GrafoGM`, `VerticeGM`, `AristaGM` | Laberinto enemigo: entrada/salida, `t(e)=l/v`, peligro y pesos dinámicos |
| `Convoy`, `UnidadEnemiga` | Formación compacta, Dijkstra reactivo, combate y recompensas |
| `GrafoGE`, `VerticeGE`, `AristaGE` | Red elevada: base, candidatos, puentes, MST, torres |
| `Torre`, `Soldado` | Capacidad 3, alcance efectivo, especialidades |
| `Helicoptero` | Vuelos, usos, distribución de excedentes |
| `Presupuesto` | Disponible / reservado / gastado / total ingresado |
| `Simulacion` | Reloj lógico, tick unificado, JSON, condiciones de fin |
| `validador_escenario` | Validación estructural del JSON antes de construir |
| `vista/*` | Pygame: mapa, panel, guía, animación MST |

Separación: **modelos** (lógica/algoritmos) verificables sin Pygame; **vista** solo presentación e input.

## 2. Estructura del repositorio

```
src/modelos/          # dominio y algoritmos
  gm/                 # laberinto + convoy
  ge/                 # elevado + torres + heli
  simulacion.py
  presupuesto.py
src/vista/            # interfaz Pygame
src/test/             # pruebas unitarias/integración
src/validador_escenario.py
docs/                 # manuales
escenario_*.json
```

## 3. Grafos GE y GM

### GM (laberinto)

- No dirigido; entrada ≠ salida; camino inicial obligatorio.  
- Corredores con longitud y velocidad > 0.  
- Peso de ruta: `w(e) = t(e) + α·P(e)`.  
- En cada intersección se recalcula el camino a la salida.

### GE (elevado)

- Una sola base; tipos: base, candidato a torre, tránsito, helipuerto.  
- MST (Prim) sobre tiempos a pie en la componente de la base.  
- Selección de hasta K torres por puntuación S(p) y cobertura de corredores GM.  
- Puentes: desgaste por moto, reconstrucción con personal y tiempo.

## 4. Esquema JSON (resumen)

Claves top-level típicas:

- `presupuesto_inicial`, `k_torres`, `alpha`, `beta`, `d0`, `tiempo_max`
- `gm`: `entrada`, `salida`, `vertices[]`, `aristas[]`
- `ge`: `base`, `personal_disponible`, `vertices[]`, `aristas[]`
- `convoy`: `tanque`, `camion`, `soldado_robot`
- `helicopteros[]` (opcional): `id`, `velocidad`, `costo`, `usos_maximos`, `vertice_inicial`

El usuario elige el archivo desde la UI (diálogo); no hay ruta fija obligatoria.

Detalle y reglas: ver `validador_escenario.py` y los ejemplos `escenario_minimo.json` / `escenario_demo.json`.

## 5. Invariantes

1. `disponible + reservado + gastado == total_ingresado` (presupuesto).  
2. Ninguna operación deja saldo negativo.  
3. Torre: ocupantes + reservas ≤ 3.  
4. Soldados en tránsito no atacan.  
5. Puente destruido no acepta nuevos cruces; cruces iniciados pueden terminar.  
6. Máquina eliminada: una sola recompensa; no recibe más daño.  
7. Torres no se reubican tras iniciar el enfrentamiento.  
8. Orden de fin: ataques/eliminación → llegada a salida → límite de tiempo.

## 6. Flujo de simulación (`avanzar`)

1. Actualizar puentes / reconstrucciones.  
2. Avanzar desplazamientos terrestres.  
3. Avanzar vuelos de helicóptero.  
4. Mover convoy y aplicar ataques de torres (acreditar recompensas).  
5. Evaluar victoria / derrota / resistencia.

## 7. Análisis de complejidad (pendiente de completar)

| Operación | Estructura | Complejidad (borrador) | Notas |
|-----------|------------|------------------------|-------|
| Dijkstra GM | heap / colas | O((V+E) log V) | Confirmar implementación actual |
| Prim GE | adyacencia | O(V·E) o mejor | Documentar desempates |
| Selección torres | iterativo ≤ K | O(K·C·…) | C = candidatos |
| Tick simulación | listas de desp./vuelos | O(#activos) | |

> TODO Dani/Andrés: medir y justificar con ejemplos del escenario demo.

## 8. Decisiones de diseño abiertas (documentar)

- Representación: listas de adyacencia + listas de aristas.  
- Desempate MST / torres: tiempos e id lexicográfico.  
- Combate inicia en **pausa** en la UI para dar tiempo a desplegar.  
- Guía en pantalla (`vista/guia.py`) como coach de siguiente acción.

## 9. Uso de inteligencia artificial (pendiente)

Indicar herramientas usadas (Cursor/ChatGPT/etc.), qué partes asistió (código, docs, depuración) y qué revisó el equipo manualmente.

## 10. Cómo verificar sin Pygame

```powershell
python src/test/run_all.py
```

Incluye validador, simulación, presupuesto, convoy, GE/GM, helicóptero e integración.
