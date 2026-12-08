from collections import deque

from modelos.grafo import Grafo
from .desplazamiento import Desplazamiento
from .helicoptero import Helicoptero
from .soldado import Soldado
from .torre import Torre
from .verticeGE import VerticeGE, TIPO_BASE, TIPO_CANDIDATO


class GrafoGE(Grafo):
    """Elevated defense graph: MST, tower selection, ground moves, bridges, flights."""

    def __init__(self, base: VerticeGE, cantidad_k, personal_disponible,d0=1.0, beta=0.0):
        """Create the elevated graph rooted at a single base."""
        super().__init__(dirigido=False)
        if base.tipo_posicion != TIPO_BASE:
            raise ValueError("el vertice base debe ser de tipo base")
        self.base = base
        self.cantidad_k = cantidad_k
        self.d0 = d0
        self.beta = beta
        self.torres = []
        self.arbol_minimo = {}
        self.diccionario_tiempo={}
        self.personal_disponible = personal_disponible
        self.puentes_en_reconstruccion = []
        self.cola_reconstruccion = deque()
        self.soldados = []
        self.desplazamientos = []
        self.registro_eventos = []  # (logical time, message) so the GUI can explain what happened
        self.tiempo_actual = 0.0  # logical clock (the simulation will drive it)
        self._contador_desplazamientos = 0
        self.helicopteros = []
        # Clock used by the flights. It advances by dt on every avanzar_vuelos call, exactly like the
        # ground movements, so both stay aligned with the simulation clock in any call order.
        self.reloj_vuelos = 0.0

    def _validar_vertice_para_registro(self, vertice: VerticeGE):
        """Enforce the single-base invariant before inserting a vertex."""
        # Validate the single-base invariant during edge preflight as well as
        # direct vertex insertion, before any endpoint can be added partially.
        if not isinstance(vertice, VerticeGE):
            raise TypeError("GrafoGE solo admite vertices VerticeGE")
        if vertice.tipo_posicion == TIPO_BASE and vertice is not self.base:
            raise ValueError("el escenario solo puede tener una base")

    def agregarVertice(self, vertice: VerticeGE):
        """Register a GE vertex after validating its type constraints."""
        return super().agregarVertice(vertice)

    def registrar_soldado(self, soldado: Soldado):
        """Place a newly purchased soldier at the base."""
        # A purchased soldier appears at the base
        if soldado in self.soldados:
            return False
        self.soldados.append(soldado)
        self.base.soldados_presentes.append(soldado)
        return True

    def _registrar_evento(self, mensaje, tiempo=None):
        """Append an event to the GE event log."""
        if tiempo is None:
            tiempo = self.tiempo_actual
        self.registro_eventos.append((tiempo, mensaje))

    def prim(self, vertice_inicial):
        """Build the minimum spanning tree of the base component using foot times."""
        if vertice_inicial not in self.vertices or vertice_inicial != self.base:
            return None
        else:
            arbol_minimo = {vertice_inicial: []}
            vertices_vistos = []
            vertices_vistos.append(vertice_inicial)
            aristas_vistas = []
            
            self.arbol_minimo = self._prim(vertice_inicial, arbol_minimo, vertices_vistos, aristas_vistas)
            return self.arbol_minimo

    def _clave_prim(self, arista):
        """Tie-break key for Prim: foot time, then edge id."""
        # Tie-break for equivalent minimum trees (documented):
        # 1) smaller walking time, 2) lexicographically smaller edge id.
        # Edge ids are unique, so the choice is always deterministic.
        return (arista.tiempo_pie, str(arista.id))

    def _prim(self, vertice_inicial, arbol_minimo, vertices_vistos, aristas_vistas):
        """Internal Prim growth loop for the reachable component."""
        # Only the connected component that contains the base is reached:
        # when no enabled edge leaves the visited set the loop stops.
        while len(vertices_vistos) < len(self.vertices):
            arista_menor = None
            for n in vertices_vistos:
                adyacentes = self.lista_adyacencia[n]
                for m in adyacentes:
                    if m[0] in vertices_vistos or not m[1].habilitado or m[1].tiempo_pie is None or m[1].tiempo_pie <= 0:
                        continue
                    else:
                        if arista_menor is None or self._clave_prim(m[1]) < self._clave_prim(arista_menor):
                            proveniente = n
                            if m[1].vertice_inicio == n:
                                vertice_menor = m[1].vertice_fin
                            else:
                                vertice_menor = m[1].vertice_inicio
                            arista_menor = m[1]
                            tupla_menor = m

            if arista_menor is None:
                break

            aristas_vistas.append(arista_menor)
            if proveniente in arbol_minimo:
                arbol_minimo[proveniente].append(tupla_menor)
            else:
                arbol_minimo[proveniente] = []
                arbol_minimo[proveniente].append(tupla_menor)
                
            if vertice_menor not in arbol_minimo:
                arbol_minimo[vertice_menor] = []
            arbol_minimo[vertice_menor].append((proveniente, arista_menor))
            
            vertices_vistos.append(vertice_menor)
        self.arbol_minimo=arbol_minimo
        return arbol_minimo
    
    
    def _calcular_tiempos(self):
        """Compute tree travel times from the base along the MST."""
        
        cola=deque([self.base])
        marcas=[]
        diccionario_tiempos={}
        diccionario_tiempos[self.base]=0
        while cola:
            
           vertice= cola.popleft()
           marcas.append(vertice)
           if len(self.arbol_minimo[vertice])>0:
            for n in self.arbol_minimo[vertice]:
                
               adyacente=n[0]
               tiempo=diccionario_tiempos[vertice]+n[1].tiempo_pie
               if adyacente not in cola and adyacente not in marcas:
                   cola.append(adyacente)
                   diccionario_tiempos[adyacente]=tiempo
        self.diccionario_tiempo=diccionario_tiempos
        return diccionario_tiempos
                   
            
    def _determinar_torres(self, lista_aristaGM):
            """Greedily select up to K towers by coverage score S(p)."""
            torres_elegidas = []
            if not self.diccionario_tiempo:
                self.prim(self.base)
                self._calcular_tiempos()
            
            while len(torres_elegidas) < self.cantidad_k:
                mayor = 0
                vertice_elegido = None
                
                for v in self.vertices:
                    if v.tipo_posicion != TIPO_CANDIDATO or v not in self.diccionario_tiempo or v in torres_elegidas:
                        continue
                    
                    cp = self.longitud_total_torre(v, lista_aristaGM)
                    if cp <= 0:
                        continue
                    
                    Sp = cp / (1 + (self.diccionario_tiempo[v] / self.d0))
                    
                    if Sp > mayor:
                        mayor = Sp
                        vertice_elegido = v
                    elif Sp == mayor and vertice_elegido is not None:
                        
                        if self.diccionario_tiempo[v] < self.diccionario_tiempo[vertice_elegido]:
                            vertice_elegido = v
                        
                        elif self.diccionario_tiempo[v] == self.diccionario_tiempo[vertice_elegido]:
                            if str(v.id) < str(vertice_elegido.id):
                                vertice_elegido = v
                
                
                if vertice_elegido is None:
                    break
                    
                torres_elegidas.append(vertice_elegido)
                
          
                for arista in lista_aristaGM:
                    if not arista.vigilado and vertice_elegido.alcanza_corredor(arista):
                        arista.vigilado = True
            self.torres=torres_elegidas 
            for v in torres_elegidas:
                v.torre=Torre(v.altura,self.beta,radio_vigilancia=v.radio_vigilancia)
                 
            return torres_elegidas
                            
                    
                
                    
                    
    def longitud_total_torre(self,vertice:VerticeGE,lista_aristasGM):
        """Sum uncovered GM corridor length watched by a candidate."""
        contador=0
        for n in lista_aristasGM:
            
            if not n.vigilado and vertice.alcanza_corredor(n):
                contador+=n.longitud
        return contador
    
    
    def dijkstra_terrestre(self, origen: VerticeGE, destino: VerticeGE, medio: str):
        """Shortest foot/moto path on enabled GE edges."""
        if origen not in self.vertices or destino not in self.vertices:
            return ([], None)

        distancias = {}
        caminos = {}
        adyacencias = {}
        vistos = []

        
        for vertice in self.vertices:
            distancias[vertice] = float('inf')
            caminos[vertice] = []
            adyacencias[vertice] = self.lista_adyacencia[vertice]

        distancias[origen] = 0
        actual = origen
        cantidad_vertices = len(self.vertices)
        N = 0

     
        while N < cantidad_vertices:
            vistos.append(actual)

          
            for adyacente in adyacencias[actual]:
                vecino = adyacente[0]
                arista = adyacente[1]

                
                if medio == "pie":
                    peso = arista.tiempo_pie
                elif medio == "moto":
                    peso = arista.tiempo_moto
                else:
                    return ([], None)

                if vecino not in vistos and arista.habilitado and peso is not None and peso > 0:
                    suma = distancias[actual] + peso

                    if suma < distancias[vecino]:
                        distancias[vecino] = suma

                        ruta_actualizada = caminos[actual].copy()
                        ruta_actualizada.append((actual, vecino, arista))
                        caminos[vecino] = ruta_actualizada

            menor = float('inf')
            siguiente_nodo = None

            for nodo in distancias:
                if nodo not in vistos:
                    if distancias[nodo] < menor:
                        menor = distancias[nodo]
                        siguiente_nodo = nodo

            if siguiente_nodo == None:
                break

            actual = siguiente_nodo
            N = N + 1

        
        if distancias[destino] == float('inf'):
            return ([], None)

        ruta = caminos[destino]
        costo_total = distancias[destino]
        return (ruta, costo_total)
    

    def solicitar_desplazamiento(self, origen: VerticeGE, destino: VerticeGE, soldados: list[Soldado], medio: str):
        """Authorize a ground move if route and capacity allow."""
        # All checks come first: if one fails the state is not modified
        if origen not in self.vertices or destino not in self.vertices or origen == destino:
            return (False, [], None)

        if medio == "pie" and len(soldados) != 1:
            return (False, [], None)
        elif medio == "moto" and len(soldados) not in (1, 2):
            return (False, [], None)
        elif medio not in ("pie", "moto"):
            return (False, [], None)

        # A candidate position that was not selected as tower cannot receive soldiers
        if destino.tipo_posicion == TIPO_CANDIDATO and destino.torre is None:
            return (False, [], None)

        for i in range(len(soldados)):
            s = soldados[i]
            if s not in self.soldados:
                return (False, [], None)
            if s not in origen.soldados_presentes or s.en_transito:
                return (False, [], None)
            for j in range(i + 1, len(soldados)):
                if soldados[j] is s:
                    return (False, [], None)

        ruta, tiempo_total = self.dijkstra_terrestre(origen, destino, medio)
        if tiempo_total is None or len(ruta) == 0:
            return (False, [], None)

        if destino.torre is not None:
            if not destino.torre.reservar(soldados):
                return (False, [], None)

        for s in soldados:
            origen.soldados_presentes.remove(s)
            if origen.torre is not None:
                origen.torre.retirar_soldado(s)
            s.en_transito = True

        self._contador_desplazamientos += 1
        desplazamiento = Desplazamiento(self._contador_desplazamientos, soldados, medio, origen, destino, ruta, tiempo_total)
        self.desplazamientos.append(desplazamiento)
        self._registrar_evento(f"desplazamiento {desplazamiento.id} iniciado de {origen.id} a {destino.id} en {medio}")
        return (True, ruta, tiempo_total)

    def tiempo_hasta_siguiente_evento_desplazamiento(self):
        """Smallest positive time until an active ground movement reaches a vertex."""
        tiempos = []
        for desplazamiento in self.desplazamientos:
            if desplazamiento.estado != "en_curso":
                continue
            if desplazamiento.en_tramo:
                restante = desplazamiento.tiempo_restante_tramo
            elif desplazamiento.indice_tramo < len(desplazamiento.ruta):
                arista = desplazamiento.ruta[desplazamiento.indice_tramo][2]
                if not arista.habilitado:
                    continue
                restante = desplazamiento.tiempo_tramo(arista)
            else:
                continue
            if isinstance(restante, (int, float)) and restante > 1e-10:
                tiempos.append(restante)
        return min(tiempos) if tiempos else None

    def avanzar_desplazamientos(self, dt: float) -> list:
        """Advance active ground movements by dt and emit events."""
        # Advances every active movement by dt seconds, leg by leg, in chronological order.
        # Returns the events generated during this call.
        inicio_registro = len(self.registro_eventos)
        restante = dt
        while restante > 0:
            for d in self.desplazamientos:
                if d.estado == "en_curso" and not d.en_tramo:
                    self._iniciar_tramo(d)

            activos = [d for d in self.desplazamientos if d.estado == "en_curso" and d.en_tramo]
            if not activos:
                self.tiempo_actual += restante
                break

            paso = min(restante, min(d.tiempo_restante_tramo for d in activos))
            for d in activos:
                d.tiempo_restante_tramo -= paso
            self.tiempo_actual += paso
            restante -= paso

            for d in activos:
                if d.tiempo_restante_tramo <= 1e-9:
                    self._terminar_tramo(d)
        return self.registro_eventos[inicio_registro:]

    def _iniciar_tramo(self, d: Desplazamiento):
        """Start the next leg of a ground movement."""
        if d.indice_tramo >= len(d.ruta):
            self._finalizar_ruta(d)
            return
        arista = d.ruta[d.indice_tramo][2]
        peso = d.tiempo_tramo(arista)
        if not arista.habilitado or peso is None or peso <= 0:
            # A destroyed bridge does not allow new crossings: recalculate from the current vertex
            self._recalcular_ruta(d)
            if d.estado != "en_curso" or d.indice_tramo >= len(d.ruta):
                if d.estado == "en_curso":
                    self._finalizar_ruta(d)
                return
            arista = d.ruta[d.indice_tramo][2]
            peso = d.tiempo_tramo(arista)
        d.en_tramo = True
        d.tiempo_restante_tramo = peso

    def _terminar_tramo(self, d: Desplazamiento):
        """Finish the current ground leg and handle bridge wear."""
        vertice, vecino, arista = d.ruta[d.indice_tramo]
        d.en_tramo = False
        d.tiempo_restante_tramo = 0.0
        d.indice_tramo += 1
        d.vertice_actual = vecino
        # One decrement per motorcycle, regardless of its occupants (walking does not wear bridges)
        if self.registrar_paso_puente(arista, d.medio):
            self._registrar_evento(f"el puente {arista.id} colapso tras el cruce del desplazamiento {d.id}")
            self._recalcular_afectados(arista, d)
        if d.indice_tramo >= len(d.ruta):
            self._finalizar_ruta(d)

    def _finalizar_ruta(self, d: Desplazamiento):
        """Arrive at destination and disembark soldiers."""
        if d.vertice_actual == d.destino:
            self._completar_desplazamiento(d)
        else:
            d.estado = "detenido"
            self._registrar_evento(f"desplazamiento {d.id} detenido en {d.vertice_actual.id}: no hay ruta hacia {d.destino.id}")

    def _completar_desplazamiento(self, d: Desplazamiento):
        """Mark a movement completed and free transit flags."""
        d.estado = "completado"
        destino = d.destino
        for s in d.soldados:
            if destino.torre is not None:
                destino.torre.agregar_soldado(s, self.tiempo_actual)
            else:
                s.en_transito = False
            destino.soldados_presentes.append(s)
        self._registrar_evento(f"desplazamiento {d.id} llego a {destino.id}")

    def _recalcular_ruta(self, d: Desplazamiento, silencioso=False) -> bool:
        """Recompute a movement route after connectivity changes."""
        # Recalculates from the next valid vertex: the end of the leg in progress, or the current vertex
        if d.en_tramo:
            corte = d.indice_tramo + 1
            vertice = d.ruta[d.indice_tramo][1]
        else:
            corte = d.indice_tramo
            vertice = d.vertice_actual

        if vertice == d.destino:
            d.ruta = d.ruta[:corte]
            return True

        ruta, tiempo = self.dijkstra_terrestre(vertice, d.destino, d.medio)
        if tiempo is None or len(ruta) == 0:
            d.ruta = d.ruta[:corte]
            if not d.en_tramo:
                d.estado = "detenido"
                if not silencioso:
                    self._registrar_evento(f"desplazamiento {d.id} detenido en {vertice.id}: no hay ruta hacia {d.destino.id}")
            return False

        d.ruta = d.ruta[:corte] + ruta
        self._registrar_evento(f"desplazamiento {d.id} recalculo su ruta desde {vertice.id}")
        return True

    def _recalcular_afectados(self, arista, excepto=None):
        """Recalculate movements that have not entered a collapsed bridge."""
        # Only the movements that have not entered the affected leg recalculate their route
        for d in self.desplazamientos:
            if d is excepto or d.estado != "en_curso":
                continue
            for tramo in d.tramos_pendientes():
                if tramo[2] is arista:
                    self._recalcular_ruta(d)
                    break

    def reintentar_detenidos(self) -> list:
        """Retry stopped movements when connectivity improves."""
        # Called when connectivity changes (a bridge was rebuilt): stopped movements try again
        reanudados = []
        for d in self.desplazamientos:
            if d.estado != "detenido":
                continue
            d.estado = "en_curso"
            if self._recalcular_ruta(d, silencioso=True):
                reanudados.append(d)
                if d.indice_tramo >= len(d.ruta):
                    self._finalizar_ruta(d)
                self._registrar_evento(f"desplazamiento {d.id} reanudado desde {d.vertice_actual.id}")
            else:
                d.estado = "detenido"
        return reanudados
    
    def registrar_paso_puente(self, arista, medio: str) -> bool:
        """Register that a motorcycle finished crossing a bridge."""
        # Call this when a unit finishes crossing an edge
        colapso = arista.desgastar_puente(medio)
        if colapso:
            self._solicitar_reconstruccion(arista)
        return colapso

    def _solicitar_reconstruccion(self, arista):
        """Queue or start reconstruction for a destroyed bridge."""
        # Prevent duplicate entries in reconstruction lists
        if arista in self.puentes_en_reconstruccion or arista in self.cola_reconstruccion:
            return

        if self.personal_disponible >= arista.personas_reconstruccion:
            self.personal_disponible -= arista.personas_reconstruccion
            arista.en_reconstruccion = True
            self.puentes_en_reconstruccion.append(arista)
        else:
            self.cola_reconstruccion.append(arista)

    def actualizar_puentes(self, dt: float, puentes_a_actualizar=None) -> list:
        """Advance bridge repairs.

        `puentes_a_actualizar` lets the simulation pass the bridges that were already
        being repaired at the beginning of a logical interval. Bridges that collapse
        during that same interval must not consume reconstruction time retroactively.
        Direct callers may omit it to retain the original all-active behavior.
        """
        if not isinstance(dt, (int, float)) or isinstance(dt, bool) or dt < 0:
            raise ValueError("dt debe ser un numero no negativo")
        rehabilitados = []
        candidatas = (
            list(self.puentes_en_reconstruccion)
            if puentes_a_actualizar is None
            else list(puentes_a_actualizar)
        )

        for arista in candidatas:
            if arista not in self.puentes_en_reconstruccion:
                continue
            if arista.avanzar_reconstruccion(dt):
                self.puentes_en_reconstruccion.remove(arista)
                self.personal_disponible += arista.personas_reconstruccion
                rehabilitados.append(arista)

        # Assign freed maintenance staff to queued bridges
        if rehabilitados and self.cola_reconstruccion:
            for _ in range(len(self.cola_reconstruccion)):
                arista_espera = self.cola_reconstruccion.popleft()
                if self.personal_disponible >= arista_espera.personas_reconstruccion:
                    self.personal_disponible -= arista_espera.personas_reconstruccion
                    arista_espera.en_reconstruccion = True
                    self.puentes_en_reconstruccion.append(arista_espera)
                else:
                    self.cola_reconstruccion.append(arista_espera)

        if rehabilitados:
            for arista in rehabilitados:
                self._registrar_evento(f"el puente {arista.id} fue reconstruido")
            self.reintentar_detenidos()

        return rehabilitados


    # ------------------------------------------------------------------
    # Air transport (section 9 of the statement)
    #
    # Design decisions:
    # - The helicopter must already be at `origen` to take off (no empty pickup leg).
    #   After an operation it stays where it landed. This keeps the authorization atomic.
    # - The fee is paid once through a budget object (reservar + confirmar) and exactly one
    #   use is consumed, no matter how many legs the operation has.
    # - Slots in towers are reserved when a leg starts, so simultaneous flights and ground
    #   movements can never exceed Torre.CAPACIDAD_MAXIMA.
    # ------------------------------------------------------------------

    def registrar_helicoptero(self, helicoptero: Helicoptero):
        """Attach a helicopter to this graph (default at base)."""
        # A helicopter belongs to one graph and starts at the base unless a vertex was given
        for h in self.helicopteros:
            if h is helicoptero or h.id == helicoptero.id:
                return False
        if helicoptero.vertice_actual is None:
            helicoptero.vertice_actual = self.base
        elif helicoptero.vertice_actual not in self.vertices:
            return False
        self.helicopteros.append(helicoptero)
        return True

    def solicitar_vuelo(self, helicoptero: Helicoptero, origen: VerticeGE, destino: VerticeGE, soldados: list[Soldado], presupuesto=None):
        """Authorize a helicopter operation if budget and troops allow."""
        # Returns (True, duration of the first leg) or (False, None).
        # Every check comes first: if one fails the state is not modified.
        if helicoptero not in self.helicopteros or not helicoptero.esta_disponible():
            return (False, None)
        if helicoptero.vertice_actual is not origen:
            return (False, None)
        if origen not in self.vertices or destino not in self.vertices or origen is destino:
            return (False, None)
        # A candidate position that was not selected as tower cannot receive soldiers
        if destino.tipo_posicion == TIPO_CANDIDATO and destino.torre is None:
            return (False, None)

        if len(soldados) < 1 or len(soldados) > helicoptero.capacidad_maxima:
            return (False, None)
        for i in range(len(soldados)):
            s = soldados[i]
            if s not in self.soldados:
                return (False, None)
            if s not in origen.soldados_presentes or s.en_transito:
                return (False, None)
            for j in range(i + 1, len(soldados)):
                if soldados[j] is s:
                    return (False, None)

        # Without a budget object only a free helicopter can fly
        if presupuesto is None:
            if helicoptero.costo > 0:
                return (False, None)
        elif not presupuesto.puede_gastar(helicoptero.costo):
            return (False, None)

        # From here on nothing can fail
        if presupuesto is not None:
            presupuesto.reservar(helicoptero.costo)
            presupuesto.confirmar(helicoptero.costo)
        helicoptero.usos_restantes -= 1
        helicoptero.en_vuelo = True
        helicoptero.soldados_abordo = list(soldados)
        for s in soldados:
            origen.soldados_presentes.remove(s)
            if origen.torre is not None:
                origen.torre.retirar_soldado(s)
            s.en_transito = True

        self._registrar_evento(f"helicoptero {helicoptero.id} despego de {origen.id} con {len(soldados)} soldados hacia {destino.id}", self.reloj_vuelos)
        self._iniciar_tramo_vuelo(helicoptero, destino)
        return (True, helicoptero.tiempo_restante_tramo)

    def avanzar_vuelos(self, dt: float) -> list:
        """Advance active flights by dt and process landings."""
        # Advances every active flight by dt seconds in chronological order, so several landings
        # and takeoffs can happen inside one dt. Landings at the same instant are processed by
        # helicopter id. Returns the events generated during this call.
        inicio_registro = len(self.registro_eventos)
        restante = dt
        while True:
            activos = [h for h in self.helicopteros if h.en_vuelo]
            listos = [h for h in activos if h.tiempo_restante_tramo <= 1e-9]
            if len(listos) > 0:
                for h in sorted(listos, key=lambda h: str(h.id)):
                    self._aterrizar_helicoptero(h)
                continue
            if len(activos) == 0 or restante <= 1e-12:
                break
            paso = min(restante, min(h.tiempo_restante_tramo for h in activos))
            for h in activos:
                h.tiempo_restante_tramo -= paso
            self.reloj_vuelos += paso
            restante -= paso
        if restante > 0:
            self.reloj_vuelos += restante
        return self.registro_eventos[inicio_registro:]

    def _iniciar_tramo_vuelo(self, h: Helicoptero, destino: VerticeGE):
        """Begin the next flight leg of a helicopter operation."""
        h.destino_actual = destino
        h.plan_paradas = [destino]
        h.tiempo_restante_tramo = h.calcular_tiempo_vuelo(h.vertice_actual, destino)
        h.reservas_destino = 0
        if destino.torre is not None:
            # Reserve only what fits: the surplus will be redistributed after landing
            cupos = min(len(h.soldados_abordo), destino.torre.cupos_libres())
            if cupos > 0:
                destino.torre.reservar(h.soldados_abordo[:cupos])
                h.reservas_destino = cupos

    def _aterrizar_helicoptero(self, h: Helicoptero):
        """Handle landing at the current destination."""
        destino = h.plan_paradas.pop(0)
        h.vertice_actual = destino
        h.destino_actual = None
        h.tiempo_restante_tramo = 0.0
        self._registrar_evento(f"helicoptero {h.id} aterrizo en {destino.id}", self.reloj_vuelos)

        if destino.torre is not None:
            self._desembarcar_en_torre(h, destino)
        else:
            self._desembarcar_todos(h, destino)

        if len(h.soldados_abordo) == 0:
            h.en_vuelo = False
            self._registrar_evento(f"helicoptero {h.id} termino su operacion en {destino.id}", self.reloj_vuelos)
            return
        self._redirigir_excedentes(h)

    def _desembarcar_en_torre(self, h: Helicoptero, destino: VerticeGE):
        """Disembark as many soldiers as the tower capacity allows."""
        torre = destino.torre
        reservados = h.reservas_destino
        h.reservas_destino = 0
        # Our own reservation is already counted inside torre.reservas
        disponibles = torre.cupos_libres() + reservados
        cantidad = min(len(h.soldados_abordo), disponibles)
        if cantidad > reservados:
            # Slots freed after takeoff: reserve them so agregar_soldado keeps the counts exact
            torre.reservar(h.soldados_abordo[reservados:cantidad])
        desembarcados = h.soldados_abordo[:cantidad]
        h.soldados_abordo = h.soldados_abordo[cantidad:]
        for s in desembarcados:
            torre.agregar_soldado(s, self.reloj_vuelos)
            destino.soldados_presentes.append(s)
        if cantidad > 0:
            self._registrar_evento(f"helicoptero {h.id} desembarco {cantidad} soldados en {destino.id}", self.reloj_vuelos)

    def _desembarcar_todos(self, h: Helicoptero, destino: VerticeGE):
        """Disembark all aboard soldiers at a non-tower destination."""
        # Non-tower positions (base, transit, heliport) accept every soldier on board
        for s in h.soldados_abordo:
            s.en_transito = False
            destino.soldados_presentes.append(s)
        if len(h.soldados_abordo) > 0:
            self._registrar_evento(f"helicoptero {h.id} desembarco {len(h.soldados_abordo)} soldados en {destino.id}", self.reloj_vuelos)
        h.soldados_abordo = []

    def _redirigir_excedentes(self, h: Helicoptero):
        """Send surplus passengers to other towers or back to base."""
        # Surplus goes to the closest enabled tower with free slots (distance from the
        # helicopter's current position, ties by lexicographic id); with none, back to the base
        actual = h.vertice_actual
        candidatas = []
        for v in self.vertices:
            if v is not actual and v.torre is not None and v.torre.cupos_libres() > 0:
                candidatas.append(v)
        if len(candidatas) > 0:
            candidatas.sort(key=lambda v: (actual._calcular_distancia(v.coordenadas), str(v.id)))
            siguiente = candidatas[0]
            self._registrar_evento(f"helicoptero {h.id} redirige {len(h.soldados_abordo)} excedentes hacia {siguiente.id}", self.reloj_vuelos)
        else:
            siguiente = self.base
            self._registrar_evento(f"helicoptero {h.id} sin cupo en torres: regresa a la base con {len(h.soldados_abordo)} soldados", self.reloj_vuelos)

        if siguiente is actual:
            self._desembarcar_todos(h, actual)
            h.en_vuelo = False
            return
        self._iniciar_tramo_vuelo(h, siguiente)

    def cobertura_total(self, lista_aristasGM) -> dict:
        """Returns watched corridor length, total corridor length, and coverage percentage."""
        longitud_total = 0.0
        longitud_vigilada = 0.0
        corredores_vigilados = []

        for arista in lista_aristasGM:
            longitud_total += arista.longitud
            esta_vigilado = getattr(arista, "vigilado", False) or any(
                torre_v.alcanza_corredor(arista) for torre_v in self.torres
            )
            if esta_vigilado:
                longitud_vigilada += arista.longitud
                corredores_vigilados.append(arista.id)

        porcentaje = (longitud_vigilada / longitud_total * 100.0) if longitud_total > 0 else 0.0
        return {
            "longitud_vigilada": longitud_vigilada,
            "longitud_total": longitud_total,
            "porcentaje": porcentaje,
            "corredores_vigilados": corredores_vigilados,
            "cantidad_vigilados": len(corredores_vigilados),
            "total_corredores": len(lista_aristasGM),
        }