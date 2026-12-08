"""Step-by-step planning animation showing MST (T_E) construction and greedy tower selection."""

from __future__ import annotations

import math
from collections import deque


def extraer_aristas_mst_ordenadas(grafo_ge) -> list[tuple[str, str]]:
    """Returns undirected MST (T_E) vertex-id pairs ordered via BFS starting from base."""
    ady: dict[str, set[str]] = {}
    arbol = getattr(grafo_ge, "arbol_minimo", None)
    if not isinstance(arbol, dict):
        return []

    def _agregar(u: str, v: str):
        """Add an MST edge pair while animating planning."""
        if u != v:
            ady.setdefault(u, set()).add(v)
            ady.setdefault(v, set()).add(u)

    for clave, valor in arbol.items():
        id_u = str(getattr(clave, "id", clave))
        if hasattr(valor, "id"):
            _agregar(id_u, str(valor.id))
        elif isinstance(valor, (list, tuple, set)):
            for item in valor:
                if hasattr(item, "vertice_inicio") and hasattr(item, "vertice_fin"):
                    _agregar(str(item.vertice_inicio.id), str(item.vertice_fin.id))
                elif isinstance(item, tuple) and len(item) >= 1 and hasattr(item[0], "id"):
                    _agregar(id_u, str(item[0].id))
                elif hasattr(item, "id"):
                    _agregar(id_u, str(item.id))

    if not ady:
        return []

    raiz = str(grafo_ge.base.id) if getattr(grafo_ge, "base", None) else next(iter(ady))
    if raiz not in ady:
        raiz = next(iter(ady))

    visitados = {raiz}
    cola = deque([raiz])
    ordenadas: list[tuple[str, str]] = []

    while cola:
        u = cola.popleft()
        for v in sorted(ady.get(u, ())):
            if v not in visitados:
                visitados.add(v)
                ordenadas.append((u, v))
                cola.append(v)

    # Include any remaining disconnected components just in case
    for u, vecinos in ady.items():
        for v in sorted(vecinos):
            par = tuple(sorted((u, v)))
            if not any(tuple(sorted(x)) == par for x in ordenadas):
                ordenadas.append((u, v))

    return ordenadas


def corredores_cubiertos_por_torre(torre_vertice, aristas_gm) -> set[str]:
    """Returns IDs of GM corridors whose midpoint lies within torre_vertice's surveillance radius Rv."""
    rv = getattr(torre_vertice, "radio_vigilancia", getattr(torre_vertice, "radio", 0.0)) or 0.0
    if rv <= 0:
        return set()
    tx, ty = torre_vertice.coordenadas
    cubiertos: set[str] = set()
    for a in aristas_gm:
        mx = (a.vertice_inicio.coordenadas[0] + a.vertice_fin.coordenadas[0]) / 2.0
        my = (a.vertice_inicio.coordenadas[1] + a.vertice_fin.coordenadas[1]) / 2.0
        if math.hypot(tx - mx, ty - my) <= rv + 1e-9:
            cubiertos.add(a.id)
    return cubiertos


class AnimadorPlanificacion:
    """Controls progressive reveal of T_E edges and selected towers during PLANIFICACION."""

    def __init__(self, sim):
        """Prepare MST/tower planning animation state."""
        self.aristas_mst = extraer_aristas_mst_ordenadas(sim.grafo_ge)
        self.torres = list(getattr(sim.grafo_ge, "torres", []))
        self.aristas_gm = list(sim.grafo_gm.obtener_aristas())
        self.cob_por_torre = [corredores_cubiertos_por_torre(t, self.aristas_gm) for t in self.torres]

        self.dur_mst = max(1.2, 0.28 * len(self.aristas_mst)) if self.aristas_mst else 0.4
        self.dur_por_torre = 1.15
        self.dur_total = self.dur_mst + self.dur_por_torre * len(self.torres)
        self.tiempo = 0.0
        self.activa = True

    def reiniciar(self):
        """Restarts the planning animation from t=0."""
        self.tiempo = 0.0
        self.activa = True

    def completar(self):
        """Immediately finishes the animation so all MST edges and towers are visible."""
        self.tiempo = self.dur_total
        self.activa = False

    def actualizar(self, dt: float):
        """Advances animation timer."""
        if not self.activa:
            return
        self.tiempo += dt
        if self.tiempo >= self.dur_total:
            self.completar()

    def estado_visual(self) -> dict:
        """Returns currently visible MST pairs, active towers, radius scale factors, and caption."""
        if not self.activa or self.dur_total <= 0:
            todas_mst = {tuple(sorted(p)) for p in self.aristas_mst}
            todos_corr = set().union(*self.cob_por_torre) if self.cob_por_torre else set()
            return {
                "en_animacion": False,
                "pares_mst": todas_mst,
                "torres_visibles": self.torres,
                "escala_radio": {t.id: 1.0 for t in self.torres},
                "corredores_vigilados": todos_corr,
                "descripcion": "Planificacion completa: inspecciona el MST (T_E) y las torres seleccionadas.",
            }

        # Stage 1: Growing MST edges from BASE
        if self.tiempo < self.dur_mst:
            frac = self.tiempo / max(self.dur_mst, 1e-6)
            n_vis = min(len(self.aristas_mst), int(frac * len(self.aristas_mst)) + 1)
            pares = {tuple(sorted(p)) for p in self.aristas_mst[:n_vis]}
            return {
                "en_animacion": True,
                "pares_mst": pares,
                "torres_visibles": [],
                "escala_radio": {},
                "corredores_vigilados": set(),
                "descripcion": f"Paso 1/2: Construyendo Arbol de Expansion Minima T_E ({n_vis}/{len(self.aristas_mst)} aristas)...",
            }

        # Stage 2: Selecting towers iteratively by S(p)
        todas_mst = {tuple(sorted(p)) for p in self.aristas_mst}
        t_torres = self.tiempo - self.dur_mst
        idx_actual = min(len(self.torres) - 1, int(t_torres // self.dur_por_torre))
        progreso_local = min(1.0, (t_torres - idx_actual * self.dur_por_torre) / self.dur_por_torre)

        visibles = self.torres[: idx_actual + 1]
        escalas = {}
        corredores = set()
        for i, t in enumerate(visibles):
            if i < idx_actual:
                escalas[t.id] = 1.0
                corredores |= self.cob_por_torre[i]
            else:
                escalas[t.id] = 0.25 + 0.75 * progreso_local
                if progreso_local >= 0.45:
                    corredores |= self.cob_por_torre[i]

        torre_act = self.torres[idx_actual]
        desc = (
            f"Paso 2/2: Seleccionando Torre #{idx_actual + 1}/{len(self.torres)} -> {torre_act.id} "
            f"(mayor puntuacion S(p)) [ENTER para saltar]"
        )
        return {
            "en_animacion": True,
            "pares_mst": todas_mst,
            "torres_visibles": visibles,
            "escala_radio": escalas,
            "corredores_vigilados": corredores,
            "descripcion": desc,
        }