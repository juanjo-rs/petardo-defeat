import math

from .ge.soldado import Soldado


COSTOS_SOLDADO = {
    "infanteria": 100,
    "francotirador": 300,
    "artillero": 500,
}


def costo_soldado(tipo_unidad: str) -> int:
    """Return the configured soldier cost; reject unknown specialities."""
    try:
        return COSTOS_SOLDADO[tipo_unidad]
    except (KeyError, TypeError):
        raise ValueError(f"especialidad de soldado desconocida: {tipo_unidad!r}") from None


class Presupuesto:
    def __init__(self, monto_inicial: float = 0):
        if (
            not isinstance(monto_inicial, (int, float))
            or isinstance(monto_inicial, bool)
            or not math.isfinite(monto_inicial)
            or monto_inicial < 0
        ):
            raise ValueError("El presupuesto inicial debe ser finito y no negativo")
        self.disponible = monto_inicial
        self.reservado = 0
        self.gastado = 0
        self.total_ingresado = monto_inicial

    @staticmethod
    def _monto_valido(monto):
        return (
            isinstance(monto, (int, float))
            and not isinstance(monto, bool)
            and math.isfinite(monto)
            and monto >= 0
        )

    def puede_gastar(self, monto: float) -> bool:
        return self._monto_valido(monto) and self.disponible >= monto

    def reservar(self, monto: float) -> bool:
        if not self.puede_gastar(monto):
            return False
        self.disponible -= monto
        self.reservado += monto
        return True

    def confirmar(self, monto: float) -> None:
        if not self._monto_valido(monto) or monto > self.reservado + 1e-9:
            raise ValueError("Monto inválido para confirmar")
        monto_real = min(monto, self.reservado)
        self.reservado -= monto_real
        if self.reservado < 1e-9:
            self.reservado = 0
        self.gastado += monto_real

    def liberar(self, monto: float) -> None:
        if not self._monto_valido(monto) or monto > self.reservado + 1e-9:
            raise ValueError("Monto inválido para liberar")
        monto_real = min(monto, self.reservado)
        self.reservado -= monto_real
        if self.reservado < 1e-9:
            self.reservado = 0
        self.disponible += monto_real

    def ingresar(self, monto: float) -> None:
        if not self._monto_valido(monto):
            raise ValueError("El monto a ingresar debe ser finito y no negativo")
        self.disponible += monto
        self.total_ingresado += monto

    def resumen(self) -> dict:
        return {
            "disponible": self.disponible,
            "reservado": self.reservado,
            "gastado": self.gastado,
            "total_ingresado": self.total_ingresado,
        }

    def comprar_soldado(self, tipo_unidad: str, base=None, grafo_ge=None, confirmar: bool = False):
        # Validate the speciality before reserving any money or creating an entity.
        costo = costo_soldado(tipo_unidad)
        if not self.reservar(costo):
            return None

        soldado = Soldado(tipo_unidad)
        if grafo_ge is not None and hasattr(grafo_ge, "registrar_soldado"):
            if not grafo_ge.registrar_soldado(soldado):
                self.liberar(costo)
                return None
        elif base is not None and hasattr(base, "soldados_presentes"):
            if soldado not in base.soldados_presentes:
                base.soldados_presentes.append(soldado)

        if confirmar or grafo_ge is not None:
            self.confirmar(costo)
        return soldado


def comprar_soldado(presupuesto: Presupuesto, tipo_unidad: str, base=None, grafo_ge=None, confirmar: bool = False):
    return presupuesto.comprar_soldado(tipo_unidad, base=base, grafo_ge=grafo_ge, confirmar=confirmar)
