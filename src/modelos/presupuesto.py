from .ge.soldado import Soldado


COSTOS_SOLDADO = {
    "infanteria": 100,
    "francotirador": 300,
    "artillero": 500,
}


def costo_soldado(tipo_unidad: str) -> int:
    """Returns the cost of a soldier by unit type without instantiating it."""
    return COSTOS_SOLDADO.get(tipo_unidad, 500)


class Presupuesto:
    def __init__(self, monto_inicial: float = 0):
        if monto_inicial < 0:
            raise ValueError("El presupuesto inicial no puede ser negativo")
        self.disponible = monto_inicial
        self.reservado = 0
        self.gastado = 0

    def puede_gastar(self, monto: float) -> bool:
        if monto < 0:
            return False
        return self.disponible >= monto

    def reservar(self, monto: float) -> bool:
        if not self.puede_gastar(monto):
            return False
        self.disponible -= monto
        self.reservado += monto
        return True

    def confirmar(self, monto: float) -> None:
        if monto < 0 or monto > self.reservado:
            raise ValueError("Monto inválido para confirmar")
        self.reservado -= monto
        self.gastado += monto

    def liberar(self, monto: float) -> None:
        if monto < 0 or monto > self.reservado:
            raise ValueError("Monto inválido para liberar")
        self.reservado -= monto
        self.disponible += monto

    def ingresar(self, monto: float) -> None:
        if monto < 0:
            raise ValueError("El monto a ingresar no puede ser negativo")
        self.disponible += monto

    def comprar_soldado(self, tipo_unidad: str, base=None, grafo_ge=None):
        """Deducts the cost immediately to spent and registers the soldier once in GrafoGE."""
        costo = costo_soldado(tipo_unidad)
        if not self.reservar(costo):
            return None
        self.confirmar(costo)

        soldado = Soldado(tipo_unidad)
        if grafo_ge is not None and hasattr(grafo_ge, "registrar_soldado"):
            grafo_ge.registrar_soldado(soldado)
        elif base is not None and hasattr(base, "soldados_presentes"):
            if soldado not in base.soldados_presentes:
                base.soldados_presentes.append(soldado)
        return soldado


def comprar_soldado(presupuesto: Presupuesto, tipo_unidad: str, base=None, grafo_ge=None):
    """Functional wrapper to buy a soldier using a Presupuesto instance."""
    return presupuesto.comprar_soldado(tipo_unidad, base=base, grafo_ge=grafo_ge)