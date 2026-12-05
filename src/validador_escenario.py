def _ids_vertices(vertices):
    ids = []
    vistos = set()
    duplicados = set()
    for v in vertices:
        if not isinstance(v, dict):
            continue
        vid = v.get("id")
        if vid is None:
            continue
        if vid in vistos:
            duplicados.add(vid)
        vistos.add(vid)
        ids.append(vid)
    return vistos, duplicados


def _validar_aristas(nombre, aristas, ids_vertices, errores):
    if not isinstance(aristas, list):
        errores.append(f"{nombre}.aristas debe ser una lista")
        return

    ids_arista = set()
    for i, a in enumerate(aristas):
        if not isinstance(a, dict):
            errores.append(f"{nombre}.aristas[{i}] debe ser un objeto")
            continue
        aid = a.get("id")
        if aid is None:
            errores.append(f"{nombre}.aristas[{i}] sin id")
        elif aid in ids_arista:
            errores.append(f"{nombre}.aristas id duplicado: {aid}")
        else:
            ids_arista.add(aid)

        inicio = a.get("inicio")
        fin = a.get("fin")
        if inicio not in ids_vertices:
            errores.append(f"{nombre}.aristas[{i}] inicio '{inicio}' no esta en vertices")
        if fin not in ids_vertices:
            errores.append(f"{nombre}.aristas[{i}] fin '{fin}' no esta en vertices")


def validar_escenario(datos: dict) -> list[str]:
    errores = []
    if not isinstance(datos, dict):
        return ["El escenario debe ser un objeto JSON"]

    for clave in ("tiempo_max", "gm", "ge", "convoy"):
        if clave not in datos:
            errores.append(f"Falta clave: {clave}")

    tiempo_max = datos.get("tiempo_max")
    if tiempo_max is not None:
        if not isinstance(tiempo_max, (int, float)) or tiempo_max <= 0:
            errores.append("tiempo_max debe ser un numero > 0")

    presupuesto = datos.get("presupuesto_inicial")
    if presupuesto is not None:
        if not isinstance(presupuesto, (int, float)) or presupuesto < 0:
            errores.append("presupuesto_inicial debe ser un numero >= 0")

    for clave_num in ("k_torres", "d0", "alpha", "beta"):
        if clave_num in datos and not isinstance(datos[clave_num], (int, float)):
            errores.append(f"{clave_num} debe ser numerico")

    gm = datos.get("gm")
    if isinstance(gm, dict):
        for clave in ("entrada", "salida", "vertices", "aristas"):
            if clave not in gm:
                errores.append(f"Falta clave en gm: {clave}")

        vertices = gm.get("vertices")
        if isinstance(vertices, list):
            ids, duplicados = _ids_vertices(vertices)
            for d in sorted(duplicados, key=str):
                errores.append(f"gm.vertices id duplicado: {d}")
            entrada = gm.get("entrada")
            salida = gm.get("salida")
            if entrada is not None and entrada not in ids:
                errores.append(f"gm.entrada '{entrada}' no está en vertices")
            if salida is not None and salida not in ids:
                errores.append(f"gm.salida '{salida}' no está en vertices")
            if entrada is not None and salida is not None and entrada == salida:
                errores.append("gm.entrada y gm.salida no pueden ser el mismo vertice")
            _validar_aristas("gm", gm.get("aristas"), ids, errores)
        elif "vertices" in gm:
            errores.append("gm.vertices debe ser una lista")

        for a in gm.get("aristas") or []:
            if not isinstance(a, dict):
                continue
            for campo in ("longitud", "velocidad"):
                if campo in a and (not isinstance(a[campo], (int, float)) or a[campo] <= 0):
                    errores.append(f"gm.arista {a.get('id')} {campo} debe ser > 0")

    elif "gm" in datos:
        errores.append("gm debe ser un objeto")

    ge = datos.get("ge")
    if isinstance(ge, dict):
        for clave in ("base", "vertices", "aristas"):
            if clave not in ge:
                errores.append(f"Falta clave en ge: {clave}")

        personal = ge.get("personal_disponible")
        if personal is not None and (not isinstance(personal, int) or personal < 0):
            errores.append("ge.personal_disponible debe ser un entero >= 0")

        vertices_ge = ge.get("vertices")
        if isinstance(vertices_ge, list):
            ids_ge, duplicados = _ids_vertices(vertices_ge)
            for d in sorted(duplicados, key=str):
                errores.append(f"ge.vertices id duplicado: {d}")
            base = ge.get("base")
            if base is not None and base not in ids_ge:
                errores.append(f"ge.base '{base}' no está en vertices")
            for v in vertices_ge:
                if not isinstance(v, dict):
                    continue
                tipo = v.get("tipo")
                if tipo is not None and tipo not in (
                    "base",
                    "candidato a torre",
                    "transito",
                    "helipuerto",
                ):
                    errores.append(f"ge.vertice {v.get('id')} tipo invalido: {tipo}")
            _validar_aristas("ge", ge.get("aristas"), ids_ge, errores)
        elif "vertices" in ge:
            errores.append("ge.vertices debe ser una lista")

    elif "ge" in datos:
        errores.append("ge debe ser un objeto")

    convoy = datos.get("convoy")
    if isinstance(convoy, dict):
        for clave in ("tanque", "camion", "soldado_robot"):
            if clave not in convoy:
                errores.append(f"Falta clave en convoy: {clave}")
            else:
                val = convoy[clave]
                if not isinstance(val, int) or val < 0:
                    errores.append(f"convoy.{clave} debe ser un entero >= 0")
        total = sum(
            convoy.get(k, 0)
            for k in ("tanque", "camion", "soldado_robot")
            if isinstance(convoy.get(k), int)
        )
        if total <= 0 and all(k in convoy for k in ("tanque", "camion", "soldado_robot")):
            errores.append("convoy debe tener al menos una unidad")
    elif "convoy" in datos:
        errores.append("convoy debe ser un objeto")

    return errores
