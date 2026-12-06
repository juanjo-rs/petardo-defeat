"""Tower occupancy + reservations never exceed the three-soldier capacity."""

from modelos.ge.soldado import Soldado
from modelos.ge.torre import Torre


torre = Torre(altura=1.0, beta=0.1)
soldados = [Soldado("infanteria") for _ in range(4)]
assert torre.reservar(soldados[:3])
assert torre.reservas == 3 and torre.cupos_libres() == 0
assert not torre.reservar([soldados[3]])
for soldado in soldados[:3]:
    torre.agregar_soldado(soldado)
assert len(torre.soldados) == 3 and torre.reservas == 0 and torre.cupos_libres() == 0
try:
    torre.agregar_soldado(soldados[3])
    raise AssertionError("La torre acepto un soldado sin reserva")
except ValueError:
    pass
print("OK: la torre impide sobreocupacion y entradas sin reserva")
