def validar_escenario(datos: dict) -> list[str]:
    errores = []
    for clave in ("tiempo_max", "gm", "ge", "convoy"):
        if clave not in datos:
            errores.append(f"Falta clave: {clave}")

    gm = datos.get("gm")
    if isinstance(gm, dict):
        for clave in ("entrada", "salida", "vertices", "aristas"):
            if clave not in gm:
                errores.append(f"Falta clave en gm: {clave}")

        vertices = gm.get("vertices")
        if isinstance(vertices, list):
            ids = {v.get("id") for v in vertices if isinstance(v, dict)}
            entrada = gm.get("entrada")
            salida = gm.get("salida")
            if entrada is not None and entrada not in ids:
                errores.append(f"gm.entrada '{entrada}' no está en vertices")
            if salida is not None and salida not in ids:
                errores.append(f"gm.salida '{salida}' no está en vertices")

    ge = datos.get("ge")
    if isinstance(ge, dict):
        for clave in ("base", "vertices", "aristas"):
            if clave not in ge:
                errores.append(f"Falta clave en ge: {clave}")

        vertices_ge = ge.get("vertices")
        if isinstance(vertices_ge, list):
            ids_ge = {v.get("id") for v in vertices_ge if isinstance(v, dict)}
            base = ge.get("base")
            if base is not None and base not in ids_ge:
                errores.append(f"ge.base '{base}' no está en vertices")

    convoy = datos.get("convoy")
    if isinstance(convoy, dict):
        for clave in ("tanque", "camion", "soldado_robot"):
            if clave not in convoy:
                errores.append(f"Falta clave en convoy: {clave}")

    return errores