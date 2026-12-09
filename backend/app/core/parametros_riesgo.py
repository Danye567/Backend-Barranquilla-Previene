"""Valores y pesos del modelo de riesgo.

Fuente: PLAN.md, sección 9, y docs/modelo_riesgo.pdf, sección 8 ("Tabla completa de
valores y pesos"). Si un valor cambia, se cambia aquí y en esos dos documentos, nunca
dentro de la lógica de app/services/risk.py.

Escalas: la amenaza y las vulnerabilidades van de 0 a 100; la exposición, de 0 a 1.
"""

# El equipo aprobó los valores de la sección 9. Las rutas lo informan a las pantallas.
MODEL_APPROVED = True

# ---------------------------------------------------------------------------
# Fórmula general
# Riesgo = (Amenaza ÷ 100) × (w1 × física + w2 × social) × Exposición
# ---------------------------------------------------------------------------

# w1 y w2. La casa decide si la estructura aguanta; la familia, si las personas logran
# salir y recuperarse. Una no reemplaza a la otra y no hay base para que una pese más.
# Si la vulnerabilidad social no aplica (inmueble sin hogares), queda solo la física.
VULNERABILITY_WEIGHTS = {
    "fisica": 0.50,
    "social": 0.50,
}

# ---------------------------------------------------------------------------
# Amenaza: qué tan peligroso es el lugar
# ---------------------------------------------------------------------------

# Rango de puntos de cada nivel. Van uno detrás del otro para que, antes del muro, una
# casa en amenaza media nunca supere a una en alta. Los tres miden 30 puntos porque no
# hay razón para hacer uno más ancho. Empieza en 10, no en 0: amenaza baja significa
# poco peligro, no que no exista, y un 0 anularía todo el producto.
LEVEL_RANGES = {
    "alta": (70.0, 100.0),
    "media": (40.0, 70.0),
    "baja": (10.0, 40.0),
}

# Límites reales de los 910 inmuebles, en metros. Quedan fijos para que una casa nueva
# no cambie el puntaje de las demás; si cae fuera, toma el extremo de su nivel.
# Más lejos significa menos peligro: se parte del máximo del rango y se restan puntos.
DISTANCE_RANGES = {
    "inundacion": {  # distancia_cauce_m
        "alta": (0.0, 90.0),
        "media": (91.0, 220.0),
        "baja": (221.0, 388.0),
    },
    "incendio_forestal": {  # distancia_vegetacion_m
        "alta": (0.0, 68.0),
        "media": (42.0, 213.0),
        "baja": (133.0, 241.0),
    },
}

# Columna de distancia que usa cada tipo de amenaza.
DISTANCE_FIELDS = {
    "inundacion": "distancia_cauce_m",
    "incendio_forestal": "distancia_vegetacion_m",
}

# Pendiente del terreno en %, para deslizamiento. Más pendiente significa más peligro:
# se parte del mínimo del rango y se suman puntos. Mismos límites fijos.
SLOPE_RANGES = {
    "alta": (18.8, 54.6),
    "media": (4.0, 49.1),
    "baja": (4.0, 38.7),
}

# El muro de contención sostiene la ladera: hace menos peligroso el lugar, por eso
# cuenta en la amenaza y solo en deslizamiento. Quita el 30 %; no baja a cero porque un
# muro puede fallar. Es un supuesto del equipo que debe validar Gestión del Riesgo.
RETAINING_WALL_HAZARD = "deslizamiento"
RETAINING_WALL_FACTOR = 0.70

# ---------------------------------------------------------------------------
# Vulnerabilidad física: qué tan frágil es la casa (cada dato va de 20 a 100)
# ---------------------------------------------------------------------------

# Estado 35 %: dice cómo está la casa hoy; un buen material deteriorado ya no protege.
# Material 30 %: dice cuánto puede resistir.
# Eventos previos 20 %: puede haber daños ocultos, aunque algunas casas se repararon.
# Alcantarillado 10 %: afecta el terreno, no la estructura directamente.
# Ocupación 5 %: es solo una pista; un papel no hace más fuerte una pared.
PHYSICAL_WEIGHTS = {
    "estado_estructural": 0.35,
    "material_predominante": 0.30,
    "eventos_previos": 0.20,
    "tiene_alcantarillado": 0.10,
    "tipo_ocupacion": 0.05,
}

# Bueno conserva su resistencia; Regular está en la mitad entre 20 y 100; Malo ya está
# debilitada antes de la emergencia.
STATE_SCORES = {"Bueno": 20.0, "Regular": 60.0, "Malo": 100.0}

# Bloque/concreto es el más resistente. Mixto mezcla fuertes y débiles sin saber cuánto
# de cada uno. Bahareque (débil ante el agua) y madera (débil ante el fuego) valen
# igual. Los materiales recuperados no se hicieron para sostener una vivienda.
MATERIAL_SCORES = {
    "Bloque/concreto": 20.0,
    "Mixto": 50.0,
    "Bahareque": 80.0,
    "Madera": 80.0,
    "Materiales recuperados": 100.0,
}

# Cada evento suma 20 puntos. El tope está en 4 o más porque hay casas con hasta 6;
# con un tope menor, casi la mitad quedaría igual y no se podrían distinguir.
EVENT_SCORES = {0: 20.0, 1: 40.0, 2: 60.0, 3: 80.0, 4: 100.0}
EVENTS_CAP = 4

# Sin alcantarillado las aguas usadas caen al terreno: ablandan la ladera o empeoran
# una inundación. En incendio no se cuenta, porque no cambia qué tan fácil se quema la
# casa; su peso se reparte entre los otros cuatro y la casa NO queda incompleta.
SEWER_SCORES = {True: 20.0, False: 100.0}
SEWER_NOT_APPLICABLE = ("incendio_forestal",)

# Formal: es más probable que tuviera permisos y revisión técnica. Informal: muchas
# veces se construye sin un técnico que revise el terreno o la estructura.
OCCUPATION_SCORES = {"Formal": 20.0, "Informal": 100.0}

# ---------------------------------------------------------------------------
# Vulnerabilidad social: qué tan frágil es la familia (cada dato va de 20 a 100)
# Se calcula por hogar y el inmueble toma el hogar más frágil.
# ---------------------------------------------------------------------------

# Personas que necesitan ayuda 50 %: decide si la familia logra salir a tiempo.
# SISBÉN 30 %: decide qué tan rápido se recupera después.
# Tenencia 20 %: decide si accede a ayudas; en parte ya lo mide el SISBÉN.
SOCIAL_WEIGHTS = {
    "necesita_ayuda": 0.50,
    "grupo_sisben": 0.30,
    "tenencia": 0.20,
}

# Valor = 20 + 80 × (menores_5 + adultos_mayores + personas_discapacidad) ÷ num_personas,
# con un máximo de 100. Mide qué parte de la familia necesita ayuda, no cuántas personas
# son: el tamaño ya cuenta en la exposición. Nadie da 20, la mitad 60 y todos 100.
NEED_HELP_BASE = 20.0
NEED_HELP_SPAN = 80.0
SCORE_MAX = 100.0

# A pobreza extrema, B pobreza moderada, C vulnerable, D no pobre ni vulnerable (baja a
# 20 para mantener el mínimo de la escala). "Sin encuesta" no es un grupo: es un dato
# faltante, por eso no aparece aquí.
SISBEN_SCORES = {"A": 100.0, "B": 75.0, "C": 50.0, "D": 20.0}

# Propia: puede demostrar que es suya y pedir ayudas. Arriendo: no decide si se repara.
# Familiar/cedida: vive ahí porque alguien se lo permite. Posesión sin título: le cuesta
# acceder a ayudas y puede quedar por fuera de una reubicación.
TENURE_SCORES = {
    "Propia": 20.0,
    "Arriendo": 60.0,
    "Familiar/cedida": 60.0,
    "Posesión sin título": 100.0,
}

# ---------------------------------------------------------------------------
# Exposición: cuántas personas hay (de 0 a 1)
# ---------------------------------------------------------------------------

# Viviendas y uso mixto: 0,5 + 0,5 × (num_personas − 1) ÷ 9, con un máximo de 1.
# Empieza en 0,5 para que una casa de una persona no desaparezca de la lista; la de 10
# pesa el doble, no diez veces más. El máximo llega en 10 porque 9 de cada 10 casas
# tienen menos.
RESIDENTIAL_USES = ("Residencial", "Mixto")
EXPOSURE_BASE = 0.50
EXPOSURE_SPAN = 0.50
EXPOSURE_FULL_AT_PEOPLE = 10
EXPOSURE_MAX = 1.0

# Locales comerciales: no tienen residentes. Tienen gente de día pero nadie duerme ahí,
# por eso quedan por debajo de cualquier vivienda habitada. No se inventa cuántas
# personas hay. Supuesto del equipo que debe validar Gestión del Riesgo.
COMMERCIAL_USE = "Comercial"
COMMERCIAL_EXPOSURE = 0.40

# ---------------------------------------------------------------------------
# Niveles de riesgo
# ---------------------------------------------------------------------------

# Cortes fijos, no "el 10 % peor": así la simulación del plan puede mostrar críticos que
# bajan de nivel. Cada corte es una casa de referencia con 4 personas (exposición 0,67):
# 40 = amenaza alta con casa y familia muy frágiles; 25 = amenaza alta con fragilidad
# media; 15 = amenaza media con fragilidad regular. Por debajo de 15 es "bajo".
RISK_THRESHOLDS = (
    ("critico", 40.0),
    ("alto", 25.0),
    ("medio", 15.0),
)
LOWEST_RISK_LEVEL = "bajo"
RISK_LEVELS = tuple(level for level, _ in RISK_THRESHOLDS) + (LOWEST_RISK_LEVEL,)

# ---------------------------------------------------------------------------
# Explicación del puntaje
# ---------------------------------------------------------------------------

# La explicación nombra la amenaza si su nivel es este, y los datos de la casa y de la
# familia con este valor o más, del de mayor peso al de menor.
EXPLAIN_HAZARD_LEVEL = "alta"
EXPLAIN_MIN_SCORE = 80.0
