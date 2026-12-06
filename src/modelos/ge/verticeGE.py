import math
from modelos.vertice import Vertice

# Valid position types for GE (section 3 of the statement)
TIPO_BASE = "base"
TIPO_CANDIDATO = "candidato a torre"
TIPO_TRANSITO = "transito"
TIPO_HELIPUERTO = "helipuerto"
TIPOS_POSICION = (TIPO_BASE, TIPO_CANDIDATO, TIPO_TRANSITO, TIPO_HELIPUERTO)


def normalizar_tipo_posicion(tipo_posicion):
    # Accepts "Tránsito", " BASE ", etc. and returns the canonical value
    if not isinstance(tipo_posicion, str):
        raise ValueError("el tipo de posicion debe ser un texto")
    tipo = tipo_posicion.strip().lower().replace("á", "a")
    if tipo not in TIPOS_POSICION:
        raise ValueError(f"tipo de posicion invalido: {tipo_posicion}")
    return tipo


class VerticeGE(Vertice):
    def __init__(self, id, coordenadas, tipo_posicion, radio_vigilancia=0.0,altura=0.0):
        super().__init__(id, coordenadas)
        for valor in coordenadas:
            if not math.isfinite(valor) or valor <= 0:
                raise ValueError("las coordenadas de GE deben ser finitas y positivas")
        if radio_vigilancia < 0:
            raise ValueError("el radio de vigilancia no puede ser negativo")
        if altura < 0:
            raise ValueError("la altura no puede ser negativa")
        self.tipo_posicion = normalizar_tipo_posicion(tipo_posicion)
        self.radio_vigilancia = radio_vigilancia
        self.altura = altura
        self.torre=None
        self.soldados_presentes=[]

        
        
    def _calcular_distancia(self,punto:tuple[float,float]):
      factorx=punto[0]-self.coordenadas[0]
      factory=punto[1]-self.coordenadas[1]
      distancia=(factorx**2 + factory**2)**0.5
      return distancia

    def alcanza_punto(self,punto:tuple[float,float]):
        # Horizontal distance from the position to the point must not exceed RV
        return self._calcular_distancia(punto)<=self.radio_vigilancia
  
    def alcanza_corredor(self,arista):
        # Any corridor object that offers _calcular_punto_medio() works (no import of GM needed)
        punto_medio=arista._calcular_punto_medio()
        return self.alcanza_punto(punto_medio)
