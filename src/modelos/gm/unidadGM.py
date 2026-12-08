class UnidadEnemiga:
    """Enemy machine in the convoy with HP and a one-time kill reward."""

    CARACTERISTICAS = {
        "tanque": {"resistencia": 200, "recompensa": 150},
        "camion": {"resistencia": 100, "recompensa": 100},
        "soldado_robot": {"resistencia": 50, "recompensa": 50},
    }

    def __init__(self, id, tipo):
        """Create an enemy unit of a known type with full HP."""
        if not isinstance(id, (str, int)) or isinstance(id, bool) or (isinstance(id, str) and not id.strip()):
            raise ValueError("id de unidad enemiga debe ser texto o entero no vacio")
        if not isinstance(tipo, str) or tipo not in self.CARACTERISTICAS:
            raise ValueError(f"tipo de unidad enemiga desconocido: {tipo!r}")
        self.id = id
        self.tipo = tipo
        self.resistencia_max = self._determinar_hp()
        self.resistencia_actual = self.resistencia_max
        self.recompensa = self._determinar_recompensa()
        self.viva = True

    def _determinar_hp(self):
        """Return max HP for this unit type."""
        return self.CARACTERISTICAS[self.tipo]["resistencia"]

    def _determinar_recompensa(self):
        """Return the budget reward granted when this unit is destroyed."""
        return self.CARACTERISTICAS[self.tipo]["recompensa"]

    def recibir_dano(self, cantidad):
        """Apply damage; return True the first time the unit is eliminated."""
        if not self.viva:
            return False
        self.resistencia_actual -= cantidad
        if self.resistencia_actual <= 0:
            self.resistencia_actual = 0
            self.viva = False
            return True
        return False
