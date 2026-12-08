"""Validate scenario JSON structure before Simulacion builds the graphs."""

import math


TIPOS_POSICION_VALIDOS = (
    "base",
    "candidato a torre",
    "transito",
    "helipuerto",
)


def _es_numero_finito(valor) -> bool:
    """Return True if value is a finite int/float (not bool)."""
    if not isinstance(valor, (int, float)) or isinstance(valor, bool):
        return False
    try:
        return math.isfinite(valor)
    except (OverflowError, TypeError, ValueError):
        return False


def _es_entero(valor) -> bool:
    """Return True if value is an int (not bool)."""
    return isinstance(valor, int) and not isinstance(valor, bool)


def _id_valido(valor) -> bool:
    """Scenario identifiers are non-empty strings or integers (never booleans)."""
    if isinstance(valor, bool) or not isinstance(valor, (str, int)):
        return False
    return not isinstance(valor, str) or bool(valor.strip())


def _ids_vertices(vertices):
    """Collect vertex ids and report duplicates."""
    vistos = set()
    duplicados = set()
    for v in vertices:
        if not isinstance(v, dict):
            continue
        vid = v.get("id")
        if not _id_valido(vid):
            continue
        if vid in vistos:
            duplicados.add(vid)
        vistos.add(vid)
    return vistos, duplicados


def _validar_aristas(nombre, aristas, ids_vertices, errores):
    """Validate edge endpoints and unique edge ids."""
    if not isinstance(aristas, list):
        errores.append(f"{nombre}.aristas debe ser una lista")
        return set()
    ids_arista = set()
    for i, a in enumerate(aristas):
        if not isinstance(a, dict):
            errores.append(f"{nombre}.aristas[{i}] debe ser un objeto")
            continue
        aid = a.get("id")
        if not _id_valido(aid):
            errores.append(f"{nombre}.aristas[{i}] sin id valido")
        elif aid in ids_arista:
            errores.append(f"{nombre}.aristas id duplicado: {aid}")
        else:
            ids_arista.add(aid)

        inicio = a.get("inicio")
        fin = a.get("fin")
        if not _id_valido(inicio):
            errores.append(f"{nombre}.aristas[{i}] inicio debe ser un identificador valido")
        elif inicio not in ids_vertices:
            errores.append(f"{nombre}.aristas[{i}] inicio '{inicio}' no esta en vertices")
        if not _id_valido(fin):
            errores.append(f"{nombre}.aristas[{i}] fin debe ser un identificador valido")
        elif fin not in ids_vertices:
            errores.append(f"{nombre}.aristas[{i}] fin '{fin}' no esta en vertices")
        if _id_valido(inicio) and _id_valido(fin) and inicio == fin:
            errores.append(f"{nombre}.aristas[{i}] no puede conectar un vertice consigo mismo")
    return ids_arista


def validar_escenario(datos: dict) -> list[str]:
    """Validates all scenario rules for GE, GM, convoy, and parameters."""
    errores = []
    if not isinstance(datos, dict):
        return ["El escenario debe ser un objeto JSON"]

    for clave in ("tiempo_max", "k_torres", "d0", "alpha", "beta", "presupuesto_inicial", "gm", "ge", "convoy"):
        if clave not in datos:
            errores.append(f"Falta clave obligatoria: {clave}")

    if "tiempo_max" in datos:
        tiempo_max = datos.get("tiempo_max")
        if not _es_numero_finito(tiempo_max) or tiempo_max <= 0:
            errores.append("tiempo_max debe ser un numero finito > 0")

    if "presupuesto_inicial" in datos:
        presupuesto = datos.get("presupuesto_inicial")
        if not _es_numero_finito(presupuesto) or presupuesto < 0:
            errores.append("presupuesto_inicial debe ser un numero finito >= 0")

    if "k_torres" in datos:
        k_torres = datos.get("k_torres")
        if not _es_entero(k_torres) or k_torres <= 0:
            errores.append("k_torres debe ser un entero positivo > 0")

    if "d0" in datos:
        d0 = datos.get("d0")
        if not _es_numero_finito(d0) or d0 <= 0:
            errores.append("d0 debe ser un numero finito > 0")

    for clave_no_neg in ("alpha", "beta"):
        if clave_no_neg in datos:
            val = datos.get(clave_no_neg)
            if not _es_numero_finito(val) or val < 0:
                errores.append(f"{clave_no_neg} debe ser un numero finito >= 0")

    # Validate GM
    gm = datos.get("gm")
    gm_estructuralmente_valido = False
    if isinstance(gm, dict):
        errores_antes_gm = len(errores)
        for clave in ("entrada", "salida", "vertices", "aristas"):
            if clave not in gm:
                errores.append(f"Falta clave en gm: {clave}")

        vertices = gm.get("vertices")
        ids_gm = set()
        if isinstance(vertices, list):
            if len(vertices) < 2:
                errores.append("gm.vertices debe contener al menos 2 vertices")
            ids_gm, duplicados = _ids_vertices(vertices)
            for d in sorted(duplicados, key=str):
                errores.append(f"gm.vertices id duplicado: {d}")

            entradas_marcadas = []
            salidas_marcadas = []
            for i, v in enumerate(vertices):
                if not isinstance(v, dict):
                    errores.append(f"gm.vertices[{i}] debe ser un objeto")
                    continue
                vid = v.get("id")
                if not _id_valido(vid):
                    errores.append(f"gm.vertices[{i}] sin id valido")
                if not _es_numero_finito(v.get("x")) or not _es_numero_finito(v.get("y")):
                    errores.append(f"gm.vertice '{vid}' debe tener coordenadas x, y finitas")
                if not isinstance(v.get("es_entrada"), bool) or not isinstance(v.get("es_salida"), bool):
                    errores.append(f"gm.vertice '{vid}' debe definir booleanos es_entrada y es_salida")
                else:
                    if v["es_entrada"]:
                        entradas_marcadas.append(vid)
                    if v["es_salida"]:
                        salidas_marcadas.append(vid)

            entrada = gm.get("entrada")
            salida = gm.get("salida")
            if not _id_valido(entrada) or entrada not in ids_gm:
                errores.append(f"gm.entrada '{entrada}' no es un identificador valido de vertices")
            if not _id_valido(salida) or salida not in ids_gm:
                errores.append(f"gm.salida '{salida}' no es un identificador valido de vertices")
            if entrada is not None and salida is not None and entrada == salida:
                errores.append("gm.entrada y gm.salida no pueden ser el mismo vertice")
            if len(entradas_marcadas) != 1 or (entrada is not None and entradas_marcadas != [entrada]):
                errores.append("gm debe tener exactamente un vertice con es_entrada=True coincidente con gm.entrada")
            if len(salidas_marcadas) != 1 or (salida is not None and salidas_marcadas != [salida]):
                errores.append("gm debe tener exactamente un vertice con es_salida=True coincidente con gm.salida")

            aristas_gm = gm.get("aristas")
            _validar_aristas("gm", aristas_gm, ids_gm, errores)
            if isinstance(aristas_gm, list):
                if len(aristas_gm) == 0:
                    errores.append("gm.aristas no puede estar vacia")
                for a in aristas_gm:
                    if not isinstance(a, dict):
                        continue
                    for campo in ("longitud", "velocidad"):
                        if campo not in a or not _es_numero_finito(a[campo]) or a[campo] <= 0:
                            errores.append(f"gm.arista '{a.get('id')}' {campo} debe ser > 0")
                    if "habilitado" in a and a["habilitado"] is not True:
                        errores.append(f"gm.arista '{a.get('id')}' debe iniciar habilitada")
        elif "vertices" in gm:
            errores.append("gm.vertices debe ser una lista")

        gm_estructuralmente_valido = len(errores) == errores_antes_gm
    elif "gm" in datos:
        errores.append("gm debe ser un objeto")

    # Validate GE
    ge = datos.get("ge")
    if isinstance(ge, dict):
        for clave in ("base", "personal_disponible", "vertices", "aristas"):
            if clave not in ge:
                errores.append(f"Falta clave en ge: {clave}")

        if "personal_disponible" in ge:
            personal = ge.get("personal_disponible")
            if not _es_entero(personal) or personal < 0:
                errores.append("ge.personal_disponible debe ser un entero >= 0")

        vertices_ge = ge.get("vertices")
        if isinstance(vertices_ge, list):
            if len(vertices_ge) == 0:
                errores.append("ge.vertices no puede estar vacia")
            ids_ge, duplicados = _ids_vertices(vertices_ge)
            for d in sorted(duplicados, key=str):
                errores.append(f"ge.vertices id duplicado: {d}")

            bases_encontradas = []
            tipos_por_id = {}
            for i, v in enumerate(vertices_ge):
                if not isinstance(v, dict):
                    errores.append(f"ge.vertices[{i}] debe ser un objeto")
                    continue
                vid = v.get("id")
                if not _id_valido(vid):
                    errores.append(f"ge.vertices[{i}] sin id valido")

                x = v.get("x")
                y = v.get("y")
                if not _es_numero_finito(x) or x <= 0 or not _es_numero_finito(y) or y <= 0:
                    errores.append(f"ge.vertice '{vid}' debe tener coordenadas x, y finitas y > 0")

                tipo = v.get("tipo")
                if tipo not in TIPOS_POSICION_VALIDOS:
                    errores.append(f"ge.vertice '{vid}' tipo invalido: {tipo}")
                elif _id_valido(vid):
                    tipos_por_id[vid] = tipo
                    if tipo == "base":
                        bases_encontradas.append(vid)

                if "radio_vigilancia" in v:
                    rv = v["radio_vigilancia"]
                    if not _es_numero_finito(rv) or rv < 0:
                        errores.append(f"ge.vertice '{vid}' radio_vigilancia debe ser >= 0")
                if "altura" in v:
                    alt = v["altura"]
                    if not _es_numero_finito(alt) or alt < 0:
                        errores.append(f"ge.vertice '{vid}' altura debe ser >= 0")

            if len(bases_encontradas) != 1:
                errores.append(f"ge debe tener exactamente una base (se encontraron {len(bases_encontradas)})")

            base = ge.get("base")
            if not _id_valido(base) or base not in ids_ge:
                errores.append(f"ge.base '{base}' no es un identificador valido de vertices")
            elif tipos_por_id.get(base) != "base":
                errores.append(f"ge.base '{base}' debe tener tipo 'base'")

            aristas_ge = ge.get("aristas")
            _validar_aristas("ge", aristas_ge, ids_ge, errores)
            if isinstance(aristas_ge, list):
                for a in aristas_ge:
                    if not isinstance(a, dict):
                        continue
                    aid = a.get("id")
                    t_pie = a.get("tiempo_pie")
                    t_moto = a.get("tiempo_moto")
                    pie_valido = t_pie is not None and _es_numero_finito(t_pie) and t_pie > 0
                    moto_valido = t_moto is not None and _es_numero_finito(t_moto) and t_moto > 0

                    if t_pie is not None and not pie_valido:
                        errores.append(f"ge.arista '{aid}' tiempo_pie debe ser > 0")
                    if t_moto is not None and not moto_valido:
                        errores.append(f"ge.arista '{aid}' tiempo_moto debe ser > 0")
                    if not pie_valido and not moto_valido:
                        errores.append(f"ge.arista '{aid}' debe permitir pie o moto con tiempo > 0")

                    if "habilitado" in a and not isinstance(a["habilitado"], bool):
                        errores.append(f"ge.arista '{aid}' habilitado debe ser booleano")

                    es_puente = a.get("es_puente", False)
                    if not isinstance(es_puente, bool):
                        errores.append(f"ge.arista '{aid}' es_puente debe ser booleano")
                    elif es_puente:
                        rmax = a.get("resistencia_max")
                        ract = a.get("resistencia_actual", rmax)
                        trec = a.get("tiempo_reconstruccion")
                        pers = a.get("personas_reconstruccion")
                        if not _es_entero(rmax) or rmax <= 0:
                            errores.append(f"ge.puente '{aid}' resistencia_max debe ser entero > 0")
                        if not _es_entero(ract) or ract <= 0 or (_es_entero(rmax) and ract > rmax):
                            errores.append(f"ge.puente '{aid}' resistencia_actual debe ser entero > 0 y <= resistencia_max")
                        if not _es_numero_finito(trec) or trec <= 0:
                            errores.append(f"ge.puente '{aid}' tiempo_reconstruccion debe ser > 0")
                        if not _es_entero(pers) or pers <= 0:
                            errores.append(f"ge.puente '{aid}' personas_reconstruccion debe ser entero > 0")
        elif "vertices" in ge:
            errores.append("ge.vertices debe ser una lista")
    elif "ge" in datos:
        errores.append("ge debe ser un objeto")

    # Validate Convoy
    convoy = datos.get("convoy")
    if isinstance(convoy, dict):
        for clave in ("tanque", "camion", "soldado_robot"):
            if clave not in convoy:
                errores.append(f"Falta clave en convoy: {clave}")
            else:
                val = convoy[clave]
                if not _es_entero(val) or val < 0:
                    errores.append(f"convoy.{clave} debe ser un entero >= 0")
        if all(_es_entero(convoy.get(k)) for k in ("tanque", "camion", "soldado_robot")):
            total = convoy["tanque"] + convoy["camion"] + convoy["soldado_robot"]
            if total <= 0:
                errores.append("convoy debe tener al menos una unidad")
    elif "convoy" in datos:
        errores.append("convoy debe ser un objeto")

    # Collect GE vertex ids for helicopter placement checks
    ids_ge_para_heli = set()
    if isinstance(ge, dict) and isinstance(ge.get("vertices"), list):
        ids_ge_para_heli, _ = _ids_vertices(ge["vertices"])

    # Optional helicopters: top-level or inside ge.helicopteros
    lista_helis = None
    if "helicopteros" in datos:
        lista_helis = datos["helicopteros"]
        if not isinstance(lista_helis, list):
            errores.append("helicopteros debe ser una lista")
            lista_helis = None
    elif isinstance(ge, dict) and "helicopteros" in ge:
        lista_helis = ge["helicopteros"]
        if not isinstance(lista_helis, list):
            errores.append("ge.helicopteros debe ser una lista")
            lista_helis = None

    if isinstance(lista_helis, list):
        ids_heli = set()
        for i, h in enumerate(lista_helis):
            if not isinstance(h, dict):
                errores.append(f"helicopteros[{i}] debe ser un objeto")
                continue
            hid = h.get("id")
            if not _id_valido(hid):
                errores.append(f"helicopteros[{i}] sin id valido")
            elif hid in ids_heli:
                errores.append(f"helicopteros id duplicado: {hid}")
            else:
                ids_heli.add(hid)
            if not _es_numero_finito(h.get("velocidad")) or h["velocidad"] <= 0:
                errores.append(f"helicoptero '{hid}' velocidad debe ser > 0")
            if not _es_numero_finito(h.get("costo")) or h["costo"] < 0:
                errores.append(f"helicoptero '{hid}' costo debe ser >= 0")
            if not _es_entero(h.get("usos_maximos")) or h["usos_maximos"] <= 0:
                errores.append(f"helicoptero '{hid}' usos_maximos debe ser entero > 0")
            vertice_inicial = h.get("vertice_inicial")
            if vertice_inicial is not None and (
                not _id_valido(vertice_inicial)
                or (ids_ge_para_heli and vertice_inicial not in ids_ge_para_heli)
            ):
                errores.append(
                    f"helicoptero '{hid}' vertice_inicial '{vertice_inicial}' no es un identificador valido de ge.vertices"
                )

    # K is a maximum, not an exact requirement. The tower-selection algorithm
    # already stops when no candidate contributes additional corridor coverage.

    # Validate entry -> exit path in GM using GrafoGM.validar_entrada_salida
    if gm_estructuralmente_valido:
        from modelos.gm.verticeGM import VerticeGM
        from modelos.gm.aristaGM import AristaGM
        from modelos.gm.grafoGM import GrafoGM

        gm_prueba = GrafoGM(dirigido=False)
        vertices_gm = {}
        for v in gm["vertices"]:
            vertice = VerticeGM(v["id"], (v["x"], v["y"]), v["es_entrada"], v["es_salida"])
            vertices_gm[v["id"]] = vertice
            gm_prueba.agregarVertice(vertice)

        for a in gm["aristas"]:
            arista = AristaGM(
                a["id"],
                vertices_gm[a["inicio"]],
                vertices_gm[a["fin"]],
                a.get("habilitado", True),
                a["longitud"],
                a["velocidad"],
            )
            gm_prueba.agregarArista(arista)

        entrada_v = vertices_gm[gm["entrada"]]
        salida_v = vertices_gm[gm["salida"]]
        if not gm_prueba.validar_entrada_salida(entrada_v, salida_v):
            errores.append("gm no tiene un camino habilitado entre entrada y salida")

    return errores