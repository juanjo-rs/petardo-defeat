# Manual técnico — La derrota del dictador General P. Tardo

**Proyecto:** simulación de defensa sobre dos grafos (GM + GE)  
**Lenguaje:** Python 3.10+ (probado también en 3.14)  
**Interfaz:** Pygame (`pygame-ce`)  
**Dependencias de grafos:** implementación propia (sin NetworkX)

## Autores

| Integrante | Enfoque principal en el código |
|------------|--------------------------------|
| Andrés Felipe Mora | Grafo elevado (GE), torres, helicópteros, vista Pygame |
| Daniel Alexis Giraldo Montes | Presupuesto, convoy/combate GM, recompensas |
| Juan José Ríos Ciro | Simulación, JSON/validador, integración, documentación |

---

## 1. Objetivo del sistema

El jugador defiende una red elevada (GE) mientras un convoy enemigo atraviesa un laberinto (GM) desde la entrada hasta la salida. La defensa compra soldados, los despliega en torres seleccionadas por un criterio de cobertura y puede usar helicópteros. El enemigo recalcula rutas con pesos dinámicos que castigan corredores vigilados.

Condiciones de fin (en este orden, en el mismo instante lógico):

1. **Victoria por eliminación:** no quedan máquinas vivas.  
2. **Derrota:** el convoy llega a la salida con al menos una máquina viva.  
3. **Victoria por resistencia:** se agota `tiempo_max` sin que el convoy escape.

---

## 2. Arquitectura

### 2.1 Separación modelos / vista

| Capa | Ubicación | Rol |
|------|-----------|-----|
| Dominio y algoritmos | `src/modelos/` | Grafos, convoy, torres, presupuesto, reloj lógico |
| Validación de entrada | `src/validador_escenario.py` | Rechaza JSON inválido antes de construir objetos |
| Presentación | `src/vista/` | Pygame: mapa, panel, guía, animación de planificación |
| Pruebas | `src/test/` | Unitarias e integración **sin** depender de Pygame |

La simulación es determinista respecto al reloj lógico: el mismo escenario y las mismas acciones producen el mismo resultado aunque el `dt` externo de la UI varíe (el tick se parte en fronteras de evento).

### 2.2 Estructura del repositorio

```
src/
  modelos/
    grafo.py, vertice.py, arista.py   # base de grafos
    gm/                               # laberinto + convoy + unidades
    ge/                               # elevado + torres + soldados + heli
    presupuesto.py
    simulacion.py
  vista/                              # Pygame
  test/
  validador_escenario.py
docs/
  manual_tecnico.md
  manual_usuario.md
escenario_*.json
```

### 2.3 Flujo al cargar un escenario

1. El usuario elige un `.json` (menú, diálogo **O**, o argumento CLI).  
2. `validar_escenario` reporta errores estructurales.  
3. `Simulacion.desde_json` construye GM, GE, convoy, presupuesto y helicópteros.  
4. En GE: Prim → tiempos desde la base → selección de hasta `k_torres`.  
5. La UI abre en **pausa** para permitir despliegue antes del combate.

---

## 3. Modelo de dominio

| Entidad | Responsabilidad |
|----------|-----------------|
| `Grafo` / `Vertice` / `Arista` | Contenedor propio: lista de adyacencia (+ soporte de matriz en la base) |
| `GrafoGM`, `VerticeGM`, `AristaGM` | Laberinto no dirigido; `t(e)=longitud/velocidad`; peligro y peso dinámico |
| `Convoy`, `UnidadEnemiga` | Formación compacta; Dijkstra reactivo; combate y recompensas |
| `GrafoGE`, `VerticeGE`, `AristaGE` | Base, candidatos, tránsito, helipuertos; MST; puentes |
| `Torre`, `Soldado` | Capacidad 3; alcance efectivo; tres especialidades |
| `Helicoptero` | Vuelos euclídeos; cupo 4; usos limitados; redistribución de excedentes |
| `Presupuesto` | `disponible` / `reservado` / `gastado` / `total_ingresado` |
| `Simulacion` | Reloj lógico, tick unificado, JSON, fin de partida |

---

## 4. Grafo GM (laberinto enemigo)

### 4.1 Propiedades

- No dirigido.  
- Exactamente una entrada y una salida distintas.  
- Debe existir al menos un camino entrada→salida al cargar.  
- Cada arista tiene `longitud > 0`, `velocidad > 0` y tiempo de recorrido `t(e) = longitud / velocidad`.

### 4.2 Peso dinámico

En cada decisión de ruta:

```text
w(e) = t(e) + α · P(e)
```

donde `P(e)` es el peligro promedio del corredor: se muestrean puntos sobre la arista y se suma el DPS potencial de soldados cuyo alcance efectivo alcanza ese punto. Con `α = 0` el convoy ignora el peligro y solo minimiza tiempo.

### 4.3 Dijkstra reactivo

- En cada intersección el convoy recalcula caminos hacia la salida.  
- Implementación **sin heap**: selección del mínimo no visitado por barrido → **O(V² + E)** por consulta (con V, E del GM).  
- Se puede evitar el vecino de donde se viene (`evitar_vecino`) para no rebotar de inmediato.  
- `dijkstra_rutas` genera alternativas por primer paso distinto y las ordena por costo; el convoy toma la de menor `w`.

**Ejemplo (demo):** GM con 7 vértices y 9 aristas; una recálculo en intersección es barato frente al resto del tick.

---

## 5. Grafo GE (red elevada)

### 5.1 Tipos de vértice

| Tipo | Uso |
|------|-----|
| `base` | Única; origen de compras y muchos vuelos |
| `candidato a torre` | Elegibles para Prim/score; solo los seleccionados combaten |
| `transito` | Nodos intermedios de desplazamiento |
| `helipuerto` | Aterrizaje / despegue auxiliar |

### 5.2 Prim (MST / árbol T_E)

- Se construye desde la **base** sobre aristas habilitadas, peso = `tiempo_pie`.  
- Solo la componente conexa de la base; si no hay arista saliente habilitada, el bucle termina.  
- Desempate documentado: `(tiempo_pie, id_arista)` lexicográfico → árbol determinista.  
- Implementación por barrido del corte → **O(V · E)** en el peor caso.

Sobre T_E se calculan tiempos a pie desde la base (BFS sobre el árbol) → diccionario `diccionario_tiempo[v]`.

### 5.3 Selección de torres (hasta K)

Para cada candidato `p` aún no elegido y alcanzable en el MST:

```text
S(p) = C(p) / (1 + t(p) / d0)
```

- `C(p)`: suma de longitudes de corredores GM **aún no vigilados** cuyo punto medio (criterio de cobertura) cae en el radio de vigilancia `Rv` de `p`.  
- `t(p)`: tiempo a pie desde la base en el MST.  
- `d0`: parámetro del JSON.

Se elige el máximo `S(p)`; empates: menor `t(p)`, luego menor `id`. Tras elegir, se marcan corredores vigilados y se repite hasta K o hasta que no quede cobertura nueva.

Complejidad por ronda: O(C · E_GM) para scores; K rondas → **O(K · C · E_GM)**.

Al crear cada torre se instancia `Torre(altura, beta, radio_vigilancia=Rv)`.

### 5.4 Desplazamiento terrestre y puentes

- Caminos pie/moto con Dijkstra sobre GE (`dijkstra_terrestre`).  
- Puentes: resistencia; cruce en moto desgasta; al romper no aceptan **nuevos** cruces (los ya iniciados pueden terminar).  
- Reconstrucción: cola, personal disponible y tiempo configurado en el JSON.

### 5.5 Helicópteros

- Capacidad máxima **4** pasajeros.  
- Tiempo de vuelo = distancia euclídea / velocidad.  
- Costo por uso (reserva/confirmación en presupuesto) y `usos_maximos`.  
- Si el destino no tiene cupo en torre, hay redistribución de excedentes / retorno según reglas de `GrafoGE` (prioridad por distancia al destino pedido; desempate por id).

---

## 6. Combate

### 6.1 Unidades enemigas

| Tipo | Resistencia | Recompensa |
|------|-------------|------------|
| `tanque` | 200 | 150 |
| `camion` | 100 | 100 |
| `soldado_robot` | 50 | 50 |

La composición del convoy se define por escenario (`tanque` / `camion` / `soldado_robot` en el JSON).

### 6.2 Soldados

| Especialidad | Costo | Daño por disparo | Alcance base | Frecuencia (disp/s) |
|--------------|-------|------------------|--------------|---------------------|
| Infantería | 100 | 10 | 5 | 1.0 |
| Francotirador | 300 | 50 | 20 | 0.5 |
| Artillero | 500 | 100 | 15 | 0.2 |

### 6.3 Alcance efectivo

Fórmula del enunciado:

```text
Ref = Rbase · (1 + β · h)
```

**Decisión de implementación:** el alcance de combate se limita además por el radio de vigilancia de la torre:

```text
Rcombate = min(Ref, Rv)    (si Rv > 0)
```

Motivo: sin ese tope, un francotirador con `Rbase = 20` cubría casi todo un mapa de ancho ~18 y disparaba fuera del círculo de vigilancia dibujado en pantalla. Así, cobertura (Prim / `P(e)`) y disparo comparten la misma geometría visible.

### 6.4 Cadencia (frecuencia)

La frecuencia se interpreta como **disparos por segundo**. Cada disparo aplica el daño completo de la especialidad (reloj de enfriamiento por soldado).  
El DPS medio a largo plazo coincide con `daño × frecuencia`; no se usa un smearing continuo `daño×frecuencia×dt` en cada frame.

### 6.5 Objetivos

- Infantería y francotirador: un objetivo (menor resistencia actual, desempate por id).  
- Artillero: área; **decisión de balance:** splash limitado a **2** unidades por disparo, para que el área exista sin aniquilar convoyes grandes de un solo tiro.

### 6.6 Reglas adicionales

- Soldados en tránsito no atacan.  
- Solo atacan en actualizaciones **estrictamente posteriores** a su `tiempo_llegada`.  
- Máquina eliminada: una sola recompensa; no recibe más daño.  
- El convoy **no** destruye torres: su objetivo es escapar. El desgaste estructural modelado es el de **puentes** por cruces en moto.

El tick de combate muestrea la posición del convoy en el punto medio de un intervalo lógico corto, partido en fronteras de arista y de entrada/salida de alcance, para que el resultado no dependa del `dt` de la UI.

---

## 7. Presupuesto

Estados: `disponible`, `reservado`, `gastado`, `total_ingresado`.

| Operación | Efecto |
|-----------|--------|
| `reservar(x)` | `disponible -= x`, `reservado += x` |
| `confirmar(x)` | `reservado -= x`, `gastado += x` |
| `liberar(x)` | cancela reserva |
| `ingresar(x)` | recompensa: sube `disponible` y `total_ingresado` |

**Invariante:**  
`disponible + reservado + gastado == total_ingresado`  
Ninguna operación deja saldos negativos.

Compras de soldados y costos de helicóptero pasan por reserva/confirmación según el flujo del grafo GE.

---

## 8. Reloj de simulación (`Simulacion.avanzar`)

Cada llamada externa puede partirse en varios pasos lógicos hasta el próximo evento (llegada de tropa, fin de tramo del convoy, cruce de frontera de alcance, fin de vuelo, etc.).

Orden típico de un paso `_avanzar_paso`:

1. Registrar entrada del convoy a un corredor (bitácora).  
2. Avanzar desplazamientos terrestres GE.  
3. Actualizar reconstrucción de puentes ya en curso al inicio del intervalo.  
4. Avanzar vuelos.  
5. Avanzar convoy `dt` y aplicar ataques de torres (con posición de muestreo).  
6. Acreditar recompensas.  
7. Evaluar fin: eliminación → salida → `tiempo_max`.

---

## 9. Esquema JSON

Claves de primer nivel:

- `presupuesto_inicial`, `k_torres`, `alpha`, `beta`, `d0`, `tiempo_max`  
- `gm`: `entrada`, `salida`, `vertices[]`, `aristas[]`  
- `ge`: `base`, `personal_disponible`, `vertices[]`, `aristas[]`  
- `convoy`: conteos `tanque`, `camion`, `soldado_robot`  
- `helicopteros[]` (opcional): `id`, `velocidad`, `costo`, `usos_maximos`, `vertice_inicial`

Escenarios incluidos: `escenario_minimo`, `escenario_demo`, `escenario_tutorial`, `escenario_emboscada`, `escenario_asedio`.  
La validación detallada está en `src/validador_escenario.py`.

---

## 10. Invariantes y decisiones de diseño

### 10.1 Invariantes

1. Presupuesto: suma de bolsillos = total ingresado.  
2. Torre: ocupantes + reservas ≤ 3.  
3. Helicóptero: ≤ 4 pasajeros por vuelo.  
4. Soldados en tránsito no disparan.  
5. Puente roto: sin nuevos cruces; cruces iniciados pueden completar.  
6. Una recompensa por máquina eliminada.  
7. Torres fijas tras iniciar el enfrentamiento (no se reubican).  
8. Orden de fin de partida como en §1.

### 10.2 Decisiones explícitas

| Tema | Decisión |
|------|----------|
| Representación | Listas de adyacencia (+ listas de aristas); grafos propios |
| Desempate Prim | `(tiempo_pie, id)` |
| Desempate torres | mayor S; luego menor t; luego menor id |
| Combate vs Rv | `min(Ref, Rv)` |
| Frecuencia | disparos discretos |
| Artillero | splash ≤ 2 objetivos |
| UI | combate inicia pausado; guía “qué hacer ahora” |

---

## 11. Análisis de complejidad (resumen)

Sea V, E el tamaño del GM o GE según el algoritmo; C candidatos a torre; K torres a elegir; A agentes activos (despachos/vuelos/soldados en torre).

| Operación | Complejidad | Notas de la implementación |
|-----------|-------------|----------------------------|
| Dijkstra GM (una ruta) | O(V² + E) | Mínimo por barrido, sin heap |
| Alternativas en intersección | O(deg(u) · (V² + E)) | Un Dijkstra por vecino candidato |
| Prim GE | O(V · E) | Corte por barrido; desempate O(1) por arista |
| Tiempos desde base en MST | O(V) | BFS sobre el árbol |
| Selección de torres | O(K · C · E_GM) | Score por candidato y corredor |
| Peligro P(e) | O(muestras · torres · soldados) | Por arista al recalcular pesos |
| Paso de simulación | O(A + combate local) | Partido en fronteras de evento |

Con los escenarios actuales (V ≈ 7–10, E ≈ 9–15) estos costos son despreciables frente a la UI; el análisis importa como garantía asintótica y como cumplimiento del enunciado.

---

## 12. Pruebas

```powershell
cd C:\Users\user\dev\ComandantPtardo
python src/test/run_all.py
```

Cubren: validador, GM/GE, Prim/desempates, convoy y peligro, presupuesto, helicóptero, puentes, independencia del `dt`, integración con JSON real.  
**16/16** scripts en la batería actual.

---

## 13. Interfaz (vista)

- Mapa: círculos = GM; cuadrados = GE (base, torres moradas, helipuertos, tránsito).  
- Controles: compra `1/2/3`, clic origen/destino, `D` enviar, `ESPACIO` pausa, heli desde panel, `R` reiniciar.  
- Overlays: MST (`T`), radios (`V`), pesos (`G`), leyenda (`L`), ayuda (`I`).  
- Animación breve de planificación (MST + torres) al cargar.

La vista **no** altera reglas de negocio: solo llama a la API de `Simulacion` / `GrafoGE`.

---

## 14. Uso de inteligencia artificial

Se empleó un modelo de IA como **apoyo a la toma de decisiones** del equipo: contrastar alternativas de diseño, revisar ambigüedades del enunciado y agilizar borradores. El criterio final, la implementación aceptada y la validación contra el PDF del curso fueron responsabilidad de los integrantes.

| Área | Apoyo del modelo | Decisión / revisión del equipo |
|------|------------------|--------------------------------|
| Esqueletos y refactors | Alternativas de estructura y estilo de documentación | Validación contra el enunciado y adopción de la variante elegida |
| Validador e integración | Ideas de casos límite y chequeos | Ejecución de `run_all`, corrección y aceptación de pruebas |
| Vista / UX | Sugerencias de textos de guía y flujo de menú | Ajuste fino en partida real y controles definitivos |
| Balance de escenarios | Comparación de conteos de convoy / presupuesto | Pruebas AFK vs despliegue y valores finales en JSON |
| Manuales | Organización de secciones y redacción de apoyo | Confirmación de autores, roles, fórmulas y decisiones de diseño |

En resumen: la IA sirvió como modelo de apoyo para decidir con más información; no sustituyó el análisis ni la autoría del equipo.

---

## 15. Cómo reproducir una verificación rápida

1. `python src/test/run_all.py` → 16/16.  
2. `python -m vista.main` desde `src` → cargar `escenario_demo.json`.  
3. Sin tropas: derrota AFK (convoy escapa).  
4. Con despliegue y heli en escenarios difíciles: la victoria exige plan, no spam.

---

## 16. Referencias internas

- Código de algoritmos: `src/modelos/gm/grafoGM.py`, `src/modelos/ge/grafoGE.py`, `src/modelos/gm/convoyGM.py`  
- Reloj: `src/modelos/simulacion.py`  
- Entrada: `src/validador_escenario.py`, `escenario_*.json`  
- Manual de usuario: `docs/manual_usuario.md`
