<<<<<<< HEAD:src/presupuesto.py
"""
Costos de soldados y reglas de gasto (Presupuesto):
- Costos por unidad: infanteria = 100, francotirador = 300, artillero = 500.
- Saldo dividido en: disponible (usable), reservado (comprometido) y gastado (confirmado).
- Invariante contable: disponible + reservado + gastado == total_ingresado.
- puede_gastar(monto): True solo si 0 <= monto <= disponible.
- reservar(monto): mueve monto de disponible a reservado; falla (False) si no alcanza.
- confirmar(monto): pasa monto de reservado a gastado cuando la accion se concreta.
- liberar(monto): devuelve monto de reservado a disponible si la accion se cancela/falla.
- ingresar(monto): suma recompensas o fondos al disponible y al total_ingresado.
- comprar_soldado(tipo, base): primero ejecuta reservar(costo); si ok crea el Soldado
  (y lo agrega a base.soldados_presentes si se pasa base); si falla retorna None sin crear nada.
"""

from soldado import Soldado
=======
from .ge.soldado import Soldado
>>>>>>> ccdabc5ab9456d96b844824ec1463d443035e89d:src/modelos/presupuesto.py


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

<<<<<<< HEAD:src/presupuesto.py
    def resumen(self) -> dict:
        """Retorna el estado contable del presupuesto para HUD y validaciones."""
        return {
            "disponible": self.disponible,
            "reservado": self.reservado,
            "gastado": self.gastado,
            "total_ingresado": self.total_ingresado,
        }

    def comprar_soldado(self, tipo_unidad: str, base=None, confirmar: bool = False):
        """Usa reservar(monto): si alcanza crea y retorna el Soldado; si falla, no crea nada."""
=======
    def comprar_soldado(self, tipo_unidad: str, base=None, grafo_ge=None):
        """Deducts the cost immediately to spent and registers the soldier once in GrafoGE."""
>>>>>>> ccdabc5ab9456d96b844824ec1463d443035e89d:src/modelos/presupuesto.py
        costo = costo_soldado(tipo_unidad)
        if not self.reservar(costo):
            return None
        self.confirmar(costo)

        soldado = Soldado(tipo_unidad)
<<<<<<< HEAD:src/presupuesto.py
        if base is not None and hasattr(base, "soldados_presentes"):
            base.soldados_presentes.append(soldado)
        if confirmar:
            self.confirmar(costo)
=======
        if grafo_ge is not None and hasattr(grafo_ge, "registrar_soldado"):
            grafo_ge.registrar_soldado(soldado)
        elif base is not None and hasattr(base, "soldados_presentes"):
            if soldado not in base.soldados_presentes:
                base.soldados_presentes.append(soldado)
>>>>>>> ccdabc5ab9456d96b844824ec1463d443035e89d:src/modelos/presupuesto.py
        return soldado


def comprar_soldado(presupuesto: Presupuesto, tipo_unidad: str, base=None, grafo_ge=None):
    """Functional wrapper to buy a soldier using a Presupuesto instance."""
    return presupuesto.comprar_soldado(tipo_unidad, base=base, grafo_ge=grafo_ge)