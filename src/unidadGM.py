class UnidadEnemiga:
    def __init__(self, id, tipo):
        self.id = id
        self.tipo = tipo
        self.resistencia_max = self._determinar_hp()
        self.resistencia_actual = self.resistencia_max
        self.recompensa = self._determinar_recompensa()
        self.viva = True

    def _determinar_hp(self):
        if self.tipo == "tanque":
            return 200
        elif self.tipo == "camion":
            return 100
        else:
            return 50

    def _determinar_recompensa(self):
        if self.tipo == "tanque":
            return 150
        elif self.tipo == "camion":
            return 100
        else:
            return 50

    def recibir_dano(self, cantidad):
        if not self.viva:
            return False
        self.resistencia_actual -= cantidad
        if self.resistencia_actual <= 0:
            self.resistencia_actual = 0
            self.viva = False
            return True
        return False
