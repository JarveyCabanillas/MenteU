RESOURCES = {
    'bienestar_universitario': (
        ('Buscar orientación universitaria', 'Consulta los canales de bienestar de tu institución y revisa cómo solicitar una cita.'),
        ('Preparar una consulta', 'Anota qué te gustaría conversar, tus horarios disponibles y las preguntas que quieras hacer.'),
    ),
    'estres_academico': (
        ('Ordenar pendientes académicos', 'Anota tus próximas entregas, elige una prioridad y divídela en pasos pequeños.'),
        ('Consultar apoyo académico', 'Pregunta por tutorías, asesoría o alternativas para organizar tu carga de estudio.'),
    ),
    'situaciones_personales': (
        ('Identificar una persona de confianza', 'Piensa con quién te sentirías cómodo hablando y qué te gustaría compartir.'),
        ('Explorar opciones de apoyo', 'Revisa las opciones disponibles y elige el horario y la modalidad que prefieras.'),
    ),
}


def support_resources(category):
    entries = RESOURCES.get(category, RESOURCES['bienestar_universitario'])
    return [{'titulo': title, 'descripcion': description} for title, description in entries]


def consultation_draft(text, max_length=1000):
    greeting = 'Hola, quisiera consultar por una orientación.\n\n'
    closing = '\n\nGracias por su tiempo.'
    draft = greeting + text
    if len(draft) + len(closing) <= max_length:
        return draft + closing
    return draft if len(draft) <= max_length else text
