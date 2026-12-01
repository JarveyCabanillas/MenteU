# MenteU

Aplicación web de orientación universitaria, directorio y gestión de citas. React y Vite construyen la interfaz, FastAPI gestiona la API y SQLite guarda los datos de la instalación local.

## Abrir en Windows

1. Extrae el ZIP en una carpeta nueva.
2. Instala Python 3.11 o 3.12 si hace falta.
3. Ejecuta `INICIAR.bat` y visita http://127.0.0.1:8020/. La interfaz compilada está incluida.
4. Selecciona Estudiante o Psicólogo/a al registrarte y al iniciar sesión.

El lanzador crea `.env` a partir de `.env.example` la primera vez. Conserva el archivo de configuración y la base SQLite local fuera del repositorio. Usa `INICIAR.bat --recompilar` con Node.js para reconstruir el frontend después de editarlo.

## Profesional y agenda

El registro profesional crea un perfil pendiente. El operador debe comprobar sus datos antes de aprobarlo. Desde la carpeta del proyecto, con el mismo archivo .env del servidor:

```powershell
.\.venv\Scripts\python.exe gestionar_profesionales.py listar
.\.venv\Scripts\python.exe gestionar_profesionales.py aprobar profesional@ejemplo.com
.\.venv\Scripts\python.exe gestionar_profesionales.py aprobar bienestar@ejemplo.com --institucional
```

La opción institucional corresponde a un perfil autorizado para ofrecer atención gratuita. Los precios de perfiles particulares oscilan entre S/ 20 y S/ 45. El profesional gestiona su disponibilidad desde el panel. Los accesos compartidos antiguos se revocan al actualizar una base existente. Los registros vinculados se conservan por integridad referencial.

## Orientación y SOS

Con `AI_MODE=local` el clasificador selecciona orientación y recursos mediante el modelo local. Para activar las respuestas generativas ajusta el .env del servidor y vuelve a iniciarlo:

```env
AI_MODE=gemini
GEMINI_API_KEY=PEGA_AQUI_TU_CLAVE
GEMINI_MODEL=gemini-3.1-flash-lite
```

Gemini requiere un proyecto de Google AI Studio, una clave válida y autorización del estudiante antes de enviar el texto. Usa mensajes ficticios durante las pruebas. La clave permanece en el servidor.

En la cuenta de estudiante, guarda un contacto de confianza. El botón SOS del chat y el resumen abre el marcador del teléfono con el número guardado. El usuario confirma la llamada si el dispositivo lo solicita. En equipos sin marcador, se puede copiar el número. El número no se envía a Gemini. El botón está disponible con la orientación local.

## Reservas, pago y reseñas

La cita se puede coordinar por agenda o por propuesta en la consulta. Un horario confirmado deja de estar libre. Las citas particulares ofrecen pago directo al profesional. El sistema registra el estado pendiente y la persona asignada registra la recepción efectiva del pago. La aplicación no realiza cargos en línea. Las citas institucionales son gratuitas.

Las valoraciones con estrellas se habilitan después de una cita realizada. El directorio muestra el promedio y los perfiles muestran los comentarios asociados.

## Estructura y pruebas

- `frontend-react/src`: pantallas React y estilos.
- `app/adapters/entrada/api.py`: API HTTP.
- `app/application`, `app/domain`, `app/ports`: casos de uso, reglas y contratos.
- `app/adapters/salida` y `app/infrastructure`: reservas, orientación, seguridad y conexión SQL.
- `database`: esquemas SQLite y MySQL. Si actualizas una instalación MySQL, importa el esquema revisado con un usuario autorizado para crear las tablas nuevas y conserva un respaldo. La verificación local se realiza con SQLite.
- `models`: entrenamiento y métricas sintéticas del clasificador.
- `tests`: pruebas automatizadas. Ejecuta `.\.venv\Scripts\python.exe -m pytest -q` desde la raíz.

Los accesos de prueba se crean en bases temporales dentro de las pruebas. Antes de publicar la aplicación para uso con datos reales, verifica la operación del servicio, el alta profesional y la protección de los datos que recibirá el servidor.