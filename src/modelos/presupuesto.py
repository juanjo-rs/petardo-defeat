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
        self.total_ingresado = monto_inicial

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
        if monto < 0 or monto > self.reservado + 1e-9:
            raise ValueError("Monto inválido para confirmar")
        monto_real = min(monto, self.reservado)
        self.reservado -= monto_real
        if self.reservado < 1e-9:
            self.reservado = 0
        self.gastado += monto_real

    def liberar(self, monto: float) -> None:
        if monto < 0 or monto > self.reservado + 1e-9:
            raise ValueError("Monto inválido para liberar")
        monto_real = min(monto, self.reservado)
        self.reservado -= monto_real
        if self.reservado < 1e-9:
            self.reservado = 0
        self.disponible += monto_real

    def ingresar(self, monto: float) -> None:
        if monto < 0:
            raise ValueError("El monto a ingresar no puede ser negativo")
        self.disponible += monto
        self.total_ingresado += monto

    def resumen(self) -> dict:
        """Retorna el estado contable del presupuesto para HUD y validaciones."""
        return {
            "disponible": self.disponible,
            "reservado": self.reservado,
            "gastado": self.gastado,
            "total_ingresado": self.total_ingresado,
        }

    def comprar_soldado(self, tipo_unidad: str, base=None, grafo_ge=None, confirmar: bool = False):
        """Reserva el costo, crea el Soldado y lo registra en GrafoGE o en base."""
        costo = costo_soldado(tipo_unidad)
        if not self.reservar(costo):
            return None

        soldado = Soldado(tipo_unidad)
        if grafo_ge is not None and hasattr(grafo_ge, "registrar_soldado"):
            grafo_ge.registrar_soldado(soldado)
        elif base is not None and hasattr(base, "soldados_presentes"):
            if soldado not in base.soldados_presentes:
                base.soldados_presentes.append(soldado)

        if confirmar or grafo_ge is not None:
            self.confirmar(costo)
        return soldado


def comprar_soldado(presupuesto: Presupuesto, tipo_unidad: str, base=None, grafo_ge=None, confirmar: bool = False):
    """Functional wrapper to buy a soldier using a Presupuesto instance."""
    return presupuesto.comprar_soldado(tipo_unidad, base=base, grafo_ge=grafo_ge, confirmar=confirmar)