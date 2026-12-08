# Manual de usuario — Comandante P. Tardo

## 1. Instalación

1. Abre PowerShell.
2. Ve al proyecto (recomendado fuera de OneDrive):

```powershell
cd C:\Users\user\dev\ComandantPtardo
pip install -r requirements.txt
```

3. Arranca el juego:

```powershell
cd src
python -m vista.main
```

## 2. Cargar un escenario

- En el menú elige un JSON (`escenario_tutorial`, `minimo`, `demo`, `emboscada`, `asedio`, etc.).
- O pulsa **O** / el botón de subir JSON para abrir un archivo desde el PC.
- El juego **valida** el JSON; si hay error, verás un mensaje y volverás al selector.

## 3. Cómo jugar (3 pasos)

### Objetivo

Eres la defensa humana. El **convoy rojo** avanza por el **laberinto** (círculos).  
Si llega a **SALIDA**, pierdes. Si lo destruyes o aguantas el tiempo límite, ganas.

- **Círculos** = laberinto del enemigo (GM)  
- **Cuadrados** = tu red elevada (GE): base, torres, helipuertos

### Paso 1 — Comprar

Al iniciar el combate el juego está **en pausa**.

- Tecla **1**: infantería ($100)  
- Tecla **2**: francotirador ($300)  
- Tecla **3**: artillero ($500)  

Los soldados aparecen en la **BASE** (cuadrado amarillo).

### Paso 2 — Enviar a torres

1. Clic **izquierdo** en el origen (normalmente la BASE).  
2. Clic **derecho** en una **TORRE** morada.  
3. Pulsa **D** o el botón **ENVIAR**.  

Máximo **3 soldados por torre**.

### Paso 3 — Combatir

- **ESPACIO**: reanuda / pausa el tiempo.  
- Con tropas en torre, atacan solas cuando el convoy está en alcance.  
- Sigue la caja amarilla **QUE HACER AHORA** / **SIGUIENTE PASO**.

## 4. Controles

| Tecla / acción | Efecto |
|----------------|--------|
| `1` `2` `3` | Comprar soldados |
| Clic izq / der | Origen / destino en GE |
| `D` | Enviar tropas |
| `A` `S` `H` | Pie / moto / helicóptero |
| `ESPACIO` | Pausa / reanudar |
| `+` `-` | Velocidad del tiempo |
| `I` | Abrir ayuda |
| `L` | Leyenda del mapa |
| `T` `V` `G` | MST / radios / pesos |
| `R` | Reiniciar escenario |
| `O` | Cargar otro JSON |
| `M` / `ESC` | Volver al menú |

## 5. Indicadores útiles

- **Presupuesto** en el panel derecho.  
- **Convoy**: punto rojo grande + barra de vida.  
- **Puentes**: verde OK, naranja dañado, rojo roto.  
- **Bitácora**: eventos recientes (compras, ataques, puentes, vuelos).

## 6. Condiciones de fin

| Situación | Resultado |
|-----------|-----------|
| Todas las máquinas enemigas destruidas | Victoria por eliminación |
| Al menos una máquina viva llega a la salida | Derrota |
| Se llega al tiempo máximo sin llegada enemiga | Victoria por resistencia |
