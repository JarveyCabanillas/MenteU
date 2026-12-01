# Registro técnico de validación

## Resultados ejecutados localmente

Backend: trece pruebas automatizadas con SQLite superadas. Se comprobaron el acceso por rol, la revocación de cuentas compartidas, la aprobación profesional, la agenda, la privacidad del contacto de confianza, la autorización del resumen, las reservas, el pago directo y las reseñas.

Interfaz: compilación de React con Vite y recorrido de la copia extraída del ZIP en Edge con cuentas ficticias. Se comprobaron registro, inicio por rol, destino telefónico SOS con marco móvil, agenda, reserva por calendario y por propuesta, registro del pago directo y publicación de la reseña.

Modelo: ejecución nueva con CSV sintético del equipo (54/18).

| Algoritmo | Accuracy | Precision macro | Recall macro | F1 macro |
|---|---:|---:|---:|---:|
| regresion_logistica | 94.44% | 95.24% | 94.44% | 94.41% |
| random_forest | 77.78% | 80.83% | 77.78% | 78.35% |
| arbol_decision | 50.00% | 50.95% | 50.00% | 50.23% |

Ver resultados.json para matrices de confusión. No son resultados clínicos.

## Pendiente de ejecución externa

- Importación y ejecución con MySQL/MariaDB.
- Gemini con clave propia.
- Evaluación de usabilidad con tres usuarios y revisión completa de accesibilidad.
- Capturas reales de Swagger y phpMyAdmin, revisión por experto, video y publicación GitHub/Vercel.

## Trazabilidad de pantallas

| Mockup | Vista implementada |
|---|---|
| 1 | Bienvenida, registro y login |
| 2 | Inicio de conversación |
| 3 | Chat IA |
| 4 | Resumen |
| 5 | Directorio |
| 6–7 | Perfil institucional o particular, autorización y elección de vía |
| 8 | Calendario |
| 9 | Chat con profesional |
| 10 | Propuestas de horario en chat |
| 11 | Confirmación y registro del pago directo |
| 12 | Confirmación, citas y reseña |

## Nota para el informe PA

PMV1: orientación, opciones y agenda. PMV2: mensajería, borrador y propuestas. PMV3: pago directo, detalle, reseñas y recursos. Trece pruebas de pytest y el recorrido en Edge respaldan la revisión. Una llamada real desde un teléfono y la conexión con Gemini requieren una comprobación en el dispositivo y la cuenta de uso.
