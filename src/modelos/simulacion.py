import json
from validador_escenario import validar_escenario


class Simulacion:

    def __init__(self, grafo_ge, grafo_gm, convoy, alpha=0.0, presupuesto=None):
        self.tiempo = 0.0
        self.tiempo_max = 300.0
        self.estado = "en_curso"
        self.grafo_ge = grafo_ge
        self.grafo_gm = grafo_gm
        self.convoy = convoy
        self.alpha = alpha
        self.presupuesto = presupuesto

    def avanzar(self, dt):
        if self.estado != "en_curso":
            return []
        if dt <= 0:
            return []

        self.tiempo = self.tiempo + dt

        eventos = []

        eventos_puentes = self.grafo_ge.actualizar_puentes(dt)
        for arista in eventos_puentes:
            eventos.append("puente reconstruido: " + str(arista.id))

        eventos_desp = self.grafo_ge.avanzar_desplazamientos(dt)
        for e in eventos_desp:
            eventos.append(str(e))

        eventos_vuelos = self.grafo_ge.avanzar_vuelos(dt)
        for e in eventos_vuelos:
            eventos.append(str(e))

        torres = self.grafo_ge.torres
        self.convoy.avanzar_tiempo(dt, torres, self.alpha)
        self.convoy.aplicar_ataques_torres(torres, dt, self.tiempo)

        if len(self.convoy.unidades_vivas()) == 0:
            self.estado = "victoria_eliminacion"
            eventos.append("victoria por eliminacion")
            return eventos

        if self.convoy.llego_a_salida() and len(self.convoy.unidades_vivas()) > 0:
            self.estado = "derrota"
            eventos.append("derrota: el convoy llego a la salida")
            return eventos

        if self.tiempo >= self.tiempo_max:
            self.tiempo = self.tiempo_max
            self.estado = "victoria_resistencia"
            eventos.append("victoria por resistencia")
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
        gm.validar_entrada_salida(entrada, salida)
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
        return sim