class Soldado:
    """Defensive unit with one of the three specialities defined by the project."""

    CARACTERISTICAS = {
        "infanteria": {"costo": 100, "dano": 10, "alcance": 5, "frecuencia": 1.0},
        "francotirador": {"costo": 300, "dano": 50, "alcance": 20, "frecuencia": 0.5},
        "artillero": {"costo": 500, "dano": 100, "alcance": 15, "frecuencia": 0.2},
    }

    def __init__(self, unidad):
        """Create a soldier of a known speciality with combat stats."""
        if not isinstance(unidad, str) or unidad not in self.CARACTERISTICAS:
            raise ValueError(f"especialidad de soldado desconocida: {unidad!r}")
        datos = self.CARACTERISTICAS[unidad]
        self.unidad = unidad
        self.costo = datos["costo"]
        self.daño = datos["dano"]
        self.alcance_base = datos["alcance"]
        self.frecuencia = datos["frecuencia"]
        self.en_transito = False
        self.tiempo_llegada = None
        # Discrete fire clock: 0 means ready to shoot; reloads for 1/frecuencia seconds.
        self.cooldown_restante = 0.0

    def determinar_costo(self):
        """Return the purchase cost for this speciality."""
        return self.CARACTERISTICAS[self.unidad]["costo"]

    def determinar_daño(self):
        """Return damage per attack for this speciality."""
        return self.CARACTERISTICAS[self.unidad]["dano"]

    def determinar_alcance_base(self):
        """Return base attack range for this speciality."""
        return self.CARACTERISTICAS[self.unidad]["alcance"]

    def determinar_frecuencia(self):
        """Return attacks-per-second for this speciality."""
        return self.CARACTERISTICAS[self.unidad]["frecuencia"]

    def puede_atacar(self, tiempo_actual=None):
        """Return True if the soldier may fire at the given logical time."""
        # A soldier in transit never attacks. It may attack only in an update strictly
        # later than its arrival timestamp.
        if self.en_transito:
            return False
        if self.tiempo_llegada is None or tiempo_actual is None:
            return True
        return tiempo_actual > self.tiempo_llegada
