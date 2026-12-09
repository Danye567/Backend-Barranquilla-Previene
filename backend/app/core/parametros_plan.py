"""Reglas del plan por zona y de su simulación.

Fuente: PLAN.md, sección 9 ("Medidas del plan"), aprobadas por el equipo el 9 de
diciembre de 2026. Si una regla cambia, se cambia aquí y en PLAN.md, nunca dentro de la
lógica del plan.

La simulación no tiene fórmulas propias: cambia los datos del inmueble que una medida
mejoraría y vuelve a calcular con las mismas funciones de app/services/risk.py.
"""

from app.core.parametros_riesgo import RISK_LEVELS

# El equipo aprobó estas reglas. Las rutas lo informan a las pantallas.
PLAN_RULES_APPROVED = True

# Las cuatro medidas permitidas (PLAN.md, sección 10).
MEASURES = ("mitigar", "reubicar", "vigilar", "comunicar")

# El plan atiende primero los inmuebles de este nivel: es el que se simula y se cuenta en
# criticos_antes y criticos_despues.
TARGET_LEVEL = RISK_LEVELS[0]  # "critico"

# ---------------------------------------------------------------------------
# mitigar: obra según la amenaza + mejoramiento de la casa
# ---------------------------------------------------------------------------

# Obra que corresponde a cada amenaza, escrita como el dato que cambia. Solo se usan datos
# que el modelo ya tiene, para no inventar factores nuevos:
# - deslizamiento: muro de contención (el modelo ya le quita el 30 % a la amenaza);
# - inundación: alcantarillado (el modelo ya lo cuenta en la vulnerabilidad física).
# En incendio el modelo no tiene un dato de obra, como una franja cortafuego, así que
# mitigar solo mejora la casa.
HAZARD_WORKS = {
    "deslizamiento": {"tiene_muro_contencion": 1},
    "inundacion": {"tiene_alcantarillado": 1},
    "incendio_forestal": {},
}

# Mejoramiento de vivienda: el estado sube un solo paso. Es un mejoramiento creíble, no
# una casa nueva. Bueno se queda igual. Si el estado falta, sigue faltando: no se inventa.
STATE_IMPROVEMENT = {"Malo": "Regular", "Regular": "Bueno"}

# ---------------------------------------------------------------------------
# reubicar: amenaza alta, casa en mal estado y una obra no bastaría
# ---------------------------------------------------------------------------

# Se reubica un inmueble crítico solo si cumple las tres condiciones. "Una obra no
# bastaría" se comprueba con el cálculo: después de mitigar sigue en TARGET_LEVEL.
RELOCATION_HAZARD_LEVEL = "alta"
RELOCATION_STATE = "Malo"

# Las personas ya no viven ahí: la exposición pasa a 0 y el puntaje queda en 0.
RELOCATION_EXPOSURE = 0.0

# ---------------------------------------------------------------------------
# vigilar y comunicar: no cambian el puntaje
# ---------------------------------------------------------------------------

# Vigilar y comunicar no cambian la amenaza, la vulnerabilidad ni la exposición. Atribuirles
# una baja del puntaje sería inventar un efecto, por eso no bajan ningún crítico.
# - vigilar: medida de la zona cuando ni mitigar ni reubicar bajan sus críticos.
# - comunicar: va como apoyo en la justificación de todas las zonas, solo para hogares con
#   acepta_notificaciones en verdadero.
FALLBACK_MEASURE = "vigilar"
SUPPORT_MEASURE = "comunicar"

# ---------------------------------------------------------------------------
# Medida principal de cada zona
# ---------------------------------------------------------------------------

# Cada zona tiene una sola medida (plan_zonas.medida). Es la que saca más personas de
# TARGET_LEVEL. Si empatan, gana la primera de esta lista: mitigar es más barata y menos
# traumática que reubicar. Solo se simula la medida principal de la zona.
MAIN_MEASURE_CANDIDATES = ("mitigar", "reubicar")

# ---------------------------------------------------------------------------
# Orden de las zonas
# ---------------------------------------------------------------------------

# De mayor a menor, por este orden de criterios. Primero las personas en inmuebles
# críticos, porque el impacto en las personas y en las poblaciones vulnerables es el
# criterio de mayor peso (25 %). Si empatan: menores de 5, adultos mayores y personas con
# discapacidad en esos inmuebles; después, la suma de sus puntajes. Si aún empatan, por
# id_zona.
ZONE_ORDER_CRITERIA = ("personas_antes", "poblacion_vulnerable", "suma_puntajes")
VULNERABLE_FIELDS = ("menores_5", "adultos_mayores", "personas_discapacidad")
