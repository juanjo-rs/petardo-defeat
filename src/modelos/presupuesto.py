from .ge.soldado import Soldado


COSTOS_SOLDADO = {
    "infanteria": 100,
    "francotirador": 300,
    "artillero": 500,
}


def costo_soldado(tipo_unidad: str) -> int:
    """Retorna el costo de un soldado según su tipo, sin instanciarlo."""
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

    def comprar_soldado(self, tipo_unidad: str, base=None):
        """Usa reservar(monto): si alcanza crea y retorna el Soldado; si falla, no crea nada."""
        costo = costo_soldado(tipo_unidad)
        if not self.reservar(costo):
            return None
        soldado = Soldado(tipo_unidad)
        if base is not None and hasattr(base, "soldados_presentes"):
            base.soldados_presentes.append(soldado)
        return soldado


def comprar_soldado(presupuesto: Presupuesto, tipo_unidad: str, base=None):
    """Wrapper funcional para comprar un soldado usando un Presupuesto."""
    return presupuesto.comprar_soldado(tipo_unidad, base=base)
