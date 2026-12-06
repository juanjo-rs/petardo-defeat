import json
from validador_escenario import validar_escenario


class Simulacion:
    """Core simulation coordinator linking GE, GM, convoy, budget, and event history."""

    def __init__(self, grafo_ge, grafo_gm, convoy, alpha=0.0, presupuesto=None):
        self.tiempo = 0.0
        self.tiempo_max = 300.0
        self.estado = "en_curso"
        self.grafo_ge = grafo_ge
        self.grafo_gm = grafo_gm
        self.convoy = convoy
        self.alpha = alpha
        self.presupuesto = presupuesto
        # Unified chronological log of (logical_time, message) for UI explanation
        self.historial_eventos: list[tuple[float, str]] = []
        self._indice_eventos_ge = 0
        self._sincronizar_eventos_ge()

    def _agregar_log(self, mensaje: str, tiempo: float | None = None):
        t = self.tiempo if tiempo is None else tiempo
        self.historial_eventos.append((t, str(mensaje)))

    def _sincronizar_eventos_ge(self):
        """Pulls any newly appended events from GrafoGE into the unified log."""
        registro = getattr(self.grafo_ge, "registro_eventos", None)
        if not registro:
            return
        while self._indice_eventos_ge < len(registro):
            item = registro[self._indice_eventos_ge]
            if isinstance(item, tuple) and len(item) == 2:
                self.historial_eventos.append((float(item[0]), str(item[1])))
            else:
                self.historial_eventos.append((self.tiempo, str(item)))
            self._indice_eventos_ge += 1

    def comprar_soldado(self, tipo_unidad: str):
        """Purchases a soldier, charges the budget as spent, and registers it in GrafoGE."""
        if self.presupuesto is None:
            return None
        soldado = self.presupuesto.comprar_soldado(tipo_unidad, grafo_ge=self.grafo_ge)
        if soldado is not None and hasattr(self.grafo_ge, "_registrar_evento"):
            self.grafo_ge._registrar_evento(
                f"Soldado {soldado.unidad} comprado por ${soldado.costo} en base {self.grafo_ge.base.id}",
                self.tiempo,
            )
            self._sincronizar_eventos_ge()
        return soldado

    def despachar_terrestre(self, origen, destino, soldados: list, medio: str):
        """Requests a ground movement (foot or moto) and records feedback in the log."""
        ok, ruta, tiempo_total = self.grafo_ge.solicitar_desplazamiento(
            origen, destino, soldados, medio
        )
        self._sincronizar_eventos_ge()
        if ok:
            return True, f"Enviados {len(soldados)} en {medio}: {origen.id} -> {destino.id} ({tiempo_total:.1f}s)"
        return False, f"No se pudo enviar en {medio} de {origen.id} a {destino.id} (ruta, cupo o tropas invalidas)"

    def despachar_helicoptero(self, helicoptero, origen, destino, soldados: list):
        """Requests a helicopter transport and records feedback in the log."""
        ok, duracion = self.grafo_ge.solicitar_vuelo(
            helicoptero, origen, destino, soldados, presupuesto=self.presupuesto
        )
        self._sincronizar_eventos_ge()
        if ok:
            return True, f"Helicoptero {helicoptero.id} hacia {destino.id} ({duracion:.1f}s)"
        return False, f"Vuelo rechazado para {helicoptero.id} (ubicacion, usos, presupuesto o tropas)"

    def avanzar(self, dt):
        """Advances all simulation subsystems by logical delta dt."""
        if self.estado != "en_curso":
            return []
        if dt <= 0:
            return []

        self.tiempo = self.tiempo + dt
        eventos = []

        arista_convoy_previa = getattr(self.convoy, "arista_actual", None)
        vivas_antes = len(self.convoy.unidades_vivas())

        eventos_puentes = self.grafo_ge.actualizar_puentes(dt)
        for arista in eventos_puentes:
            msg = "puente reconstruido: " + str(arista.id)
            eventos.append(msg)
            self._agregar_log(f"Puente {arista.id} reconstruido y habilitado")

        eventos_desp = self.grafo_ge.avanzar_desplazamientos(dt)
        for e in eventos_desp:
            eventos.append(str(e))

        eventos_vuelos = self.grafo_ge.avanzar_vuelos(dt)
        for e in eventos_vuelos:
            eventos.append(str(e))

        self._sincronizar_eventos_ge()

        torres = self.grafo_ge.torres
        self.convoy.avanzar_tiempo(dt, torres, self.alpha)

        # Log convoy corridor decision to explain dynamic rerouting
        arista_convoy_nueva = getattr(self.convoy, "arista_actual", None)
        if arista_convoy_nueva is not None and arista_convoy_nueva is not arista_convoy_previa:
            peligro = getattr(arista_convoy_nueva, "peligro", 0.0)
            tiempo_base = getattr(arista_convoy_nueva, "tiempo_base", 0.0)
            peso = tiempo_base + self.alpha * peligro
            self._agregar_log(
                f"Convoy entro a {arista_convoy_nueva.id} "
                f"({arista_convoy_nueva.vertice_inicio.id}-{arista_convoy_nueva.vertice_fin.id}) "
                f"[W={peso:.1f}, P={peligro:.1f}]"
            )

        resultado_ataques = self.convoy.aplicar_ataques_torres(torres, dt, self.tiempo)
        vivas_despues = len(self.convoy.unidades_vivas())
        if vivas_despues < vivas_antes:
            bajas = vivas_antes - vivas_despues
            self._agregar_log(f"Torres destruyeron {bajas} unidad(es) enemiga(s)")

        recompensa = (
            resultado_ataques.get("recompensa_total", 0)
            if isinstance(resultado_ataques, dict)
            else 0
        )
        if recompensa > 0 and self.presupuesto is not None:
            self.presupuesto.ingresar(recompensa)
            msg = f"recompensa acreditada: +{recompensa}"
            eventos.append(msg)
            self._agregar_log(f"Recompensa acreditada: +${recompensa}")

        # Tie-breaking order: attacks/elimination -> exit -> time limit
        if len(self.convoy.unidades_vivas()) == 0:
            self.estado = "victoria_eliminacion"
            eventos.append("victoria por eliminacion")
            self._agregar_log("VICTORIA: todas las maquinas enemigas fueron eliminadas")
            return eventos

        if self.convoy.llego_a_salida() and len(self.convoy.unidades_vivas()) > 0:
            self.estado = "derrota"
            eventos.append("derrota: el convoy llego a la salida")
            self._agregar_log("DERROTA: el convoy alcanzo la salida del laberinto")
            return eventos

        if self.tiempo >= self.tiempo_max:
            self.tiempo = self.tiempo_max
            self.estado = "victoria_resistencia"
            eventos.append("victoria por resistencia")
            self._agregar_log("VICTORIA: defensa exitosa hasta el limite de tiempo")
            return eventos

        return eventos

    @staticmethod
    def cargar_json(ruta):
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        return datos

    @staticmethod
    def construir_gm(datos_gm):
        from modelos.gm.verticeGM import VerticeGM
        from modelos.gm.aristaGM import AristaGM
        from modelos.gm.grafoGM import GrafoGM

        gm = GrafoGM(dirigido=False)
        vertices = {}

        for v in datos_gm["vertices"]:
            vertice = VerticeGM(
                v["id"],
                (v["x"], v["y"]),
                v["es_entrada"],
                v["es_salida"],
            )
            vertices[v["id"]] = vertice
            gm.agregarVertice(vertice)

        for a in datos_gm["aristas"]:
            arista = AristaGM(
                a["id"],
                vertices[a["inicio"]],
                vertices[a["fin"]],
                True,
                a["longitud"],
                a["velocidad"],
            )
            gm.agregarArista(arista)

        entrada = vertices[datos_gm["entrada"]]
        salida = vertices[datos_gm["salida"]]
        if not gm.validar_entrada_salida(entrada, salida):
            raise ValueError("No existe camino habilitado entre entrada y salida en GM")
        return gm

    @staticmethod
    def construir_convoy(grafo_gm, datos_convoy):
        from modelos.gm.unidadGM import UnidadEnemiga
        from modelos.gm.convoyGM import Convoy

        unidades = []
        contador = 1

        for _ in range(datos_convoy.get("tanque", 0)):
            unidades.append(UnidadEnemiga("t" + str(contador), "tanque"))
            contador += 1

        for _ in range(datos_convoy.get("camion", 0)):
            unidades.append(UnidadEnemiga("c" + str(contador), "camion"))
            contador += 1

        for _ in range(datos_convoy.get("soldado_robot", 0)):
            unidades.append(UnidadEnemiga("r" + str(contador), "soldado_robot"))
            contador += 1

        return Convoy(grafo_gm, unidades)

    @staticmethod
    def construir_ge(datos_ge, k_torres, d0, beta):
        from modelos.ge.verticeGE import VerticeGE
        from modelos.ge.grafoGE import GrafoGE
        from modelos.ge.aristaGE import AristaGE

        vertices = {}
        for v in datos_ge["vertices"]:
            vertice = VerticeGE(
                v["id"],
                (v["x"], v["y"]),
                v["tipo"],
                v.get("radio_vigilancia", 0.0),
                v.get("altura", 0.0),
            )
            vertices[v["id"]] = vertice

        base = vertices[datos_ge["base"]]
        ge = GrafoGE(
            base,
            cantidad_k=k_torres,
            personal_disponible=datos_ge["personal_disponible"],
            d0=d0,
            beta=beta,
        )

        for v in vertices.values():
            ge.agregarVertice(v)

        for a in datos_ge["aristas"]:
            arista = AristaGE(
                vertices[a["inicio"]],
                vertices[a["fin"]],
                a.get("habilitado", True),
                a["id"],
                a.get("tiempo_pie"),
                a.get("tiempo_moto"),
                a.get("tiempo_reconstruccion", 0),
                a.get("resistencia_max", 1),
                a.get("resistencia_actual", 1),
                a.get("personas_reconstruccion", 1),
                a.get("es_puente", False),
            )
            ge.agregarArista(arista)

        return ge

    @staticmethod
    def _registrar_helicopteros(ge, datos):
        """Registers optional helicopters defined at top-level or inside datos['ge']."""
        lista_helis = datos.get("helicopteros")
        if lista_helis is None:
            lista_helis = datos.get("ge", {}).get("helicopteros", [])
        if not lista_helis:
            return

        from modelos.ge.helicoptero import Helicoptero

        por_id = {v.id: v for v in ge.vertices}
        for h in lista_helis:
            vertice_inicial = por_id.get(h.get("vertice_inicial")) if h.get("vertice_inicial") else None
            heli = Helicoptero(
                h["id"],
                float(h["velocidad"]),
                float(h.get("costo", 0.0)),
                int(h.get("usos_maximos", 1)),
                vertice_actual=vertice_inicial,
            )
            ge.registrar_helicoptero(heli)

    @staticmethod
    def desde_json(ruta):
        datos = Simulacion.cargar_json(ruta)
        errores = validar_escenario(datos)
        if errores:
            raise ValueError("Escenario invalido: " + "; ".join(errores))

        gm = Simulacion.construir_gm(datos["gm"])
        ge = Simulacion.construir_ge(
            datos["ge"],
            datos["k_torres"],
            datos["d0"],
            datos["beta"],
        )

        # Build MST from base, compute tree travel times, and select defensive towers up to K
        ge.prim(ge.base)
        ge._calcular_tiempos()
        ge._determinar_torres(list(gm.obtener_aristas()))
        Simulacion._registrar_helicopteros(ge, datos)

        convoy = Simulacion.construir_convoy(gm, datos["convoy"])
        from modelos.presupuesto import Presupuesto

        presupuesto = Presupuesto(datos.get("presupuesto_inicial", 0))
        sim = Simulacion(
            ge,
            gm,
            convoy,
            alpha=datos.get("alpha", 0.0),
            presupuesto=presupuesto,
        )
        sim.tiempo_max = datos.get("tiempo_max", 300.0)

        cob = ge.cobertura_total(list(gm.obtener_aristas()))
        torres_ids = ", ".join(str(t.id) for t in ge.torres) or "ninguna"
        sim._agregar_log(
            f"Planificacion lista: torres=[{torres_ids}], cobertura={cob['porcentaje']:.1f}%",
            0.0,
        )
        return sim