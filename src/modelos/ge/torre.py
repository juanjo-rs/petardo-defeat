from .soldado import Soldado

class Torre:

    CAPACIDAD_MAXIMA = 3  # soldiers per tower (occupants + confirmed reservations)
    
    def __init__(self,altura,beta):
        self.altura=altura
        self.soldados=[]
        self.beta=beta
        self.reservas=0
        
    def alcance_efectivo(self, soldado:Soldado):
        return soldado.alcance_base * (1 + self.beta * self.altura)
    
    def cupos_libres(self):
        # Free slots once occupants and confirmed reservations are counted
        return self.CAPACIDAD_MAXIMA - len(self.soldados) - self.reservas

    def reservar(self, soldados_a_llegar: list[Soldado]):
        suma = len(self.soldados) + self.reservas + len(soldados_a_llegar)
        if suma <= self.CAPACIDAD_MAXIMA:
         self.reservas += len(soldados_a_llegar)
         return True
        else:
         return False
        
    def agregar_soldado(self,soldado:Soldado,tiempo_llegada=None): ##llamar primero resevar
        if self.reservas > 0:
            self.reservas-=1
        soldado.en_transito = False
        soldado.tiempo_llegada = tiempo_llegada
        self.soldados.append(soldado)

    def retirar_soldado(self,soldado:Soldado):
        if soldado in self.soldados:
            self.soldados.remove(soldado)
            soldado.tiempo_llegada = None
