-- MenteU: esquema MySQL/MariaDB. No contiene información clínica ni claves.
CREATE DATABASE IF NOT EXISTS bd_menteu CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE bd_menteu;
CREATE TABLE IF NOT EXISTS usuarios (
 id VARCHAR(36) PRIMARY KEY, alias VARCHAR(100) NOT NULL,
 correo VARCHAR(190) NOT NULL UNIQUE, password_hash VARCHAR(255) NOT NULL,
 rol VARCHAR(20) NOT NULL CHECK(rol IN ('estudiante','profesional'))
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS opciones_atencion (
 id VARCHAR(36) PRIMARY KEY, nombre VARCHAR(150) NOT NULL, tipo VARCHAR(20) NOT NULL,
 modalidad VARCHAR(20) NOT NULL, descripcion TEXT, costo DECIMAL(10,2) NOT NULL CHECK(costo>=0), es_demo INT NOT NULL DEFAULT 1
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS profesionales (
 id VARCHAR(36) PRIMARY KEY, usuario_id VARCHAR(36) NOT NULL UNIQUE, opcion_id VARCHAR(36) NOT NULL, nombre VARCHAR(150) NOT NULL,
 especialidad VARCHAR(150) NOT NULL, categoria VARCHAR(50) NOT NULL,
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id), FOREIGN KEY(opcion_id) REFERENCES opciones_atencion(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS verificacion_profesional (
 profesional_id VARCHAR(36) PRIMARY KEY,
 estado VARCHAR(12) NOT NULL CHECK(estado IN ('pendiente','aprobado')),
 FOREIGN KEY(profesional_id) REFERENCES profesionales(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS contactos_confianza (
 usuario_id VARCHAR(36) PRIMARY KEY, nombre VARCHAR(100) NOT NULL, telefono VARCHAR(16) NOT NULL,
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS disponibilidad (
 id VARCHAR(36) PRIMARY KEY, profesional_id VARCHAR(36) NOT NULL, inicio VARCHAR(25) NOT NULL, fin VARCHAR(25) NOT NULL,
 estado VARCHAR(20) NOT NULL DEFAULT 'libre' CHECK(estado IN ('libre','reservada','bloqueada')),
 UNIQUE(profesional_id,inicio), CHECK(inicio<fin), FOREIGN KEY(profesional_id) REFERENCES profesionales(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS sesiones_orientacion (
 id VARCHAR(36) PRIMARY KEY, usuario_id VARCHAR(36) NOT NULL, estado VARCHAR(20) NOT NULL DEFAULT 'abierta',
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS consentimientos (
 sesion_id VARCHAR(36) NOT NULL, tipo VARCHAR(40) NOT NULL, autorizado INT NOT NULL CHECK(autorizado IN (0,1)),
 PRIMARY KEY(sesion_id,tipo), FOREIGN KEY(sesion_id) REFERENCES sesiones_orientacion(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS recomendaciones (
 id VARCHAR(36) PRIMARY KEY, sesion_id VARCHAR(36) NOT NULL, categoria VARCHAR(50) NOT NULL, modelo_version VARCHAR(80) NOT NULL,
 FOREIGN KEY(sesion_id) REFERENCES sesiones_orientacion(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS citas (
 id VARCHAR(36) PRIMARY KEY, usuario_id VARCHAR(36) NOT NULL, disponibilidad_id VARCHAR(36) NOT NULL UNIQUE,
 modalidad VARCHAR(20) NOT NULL CHECK(modalidad IN ('virtual','presencial')), costo DECIMAL(10,2) NOT NULL,
 estado VARCHAR(20) NOT NULL CHECK(estado IN ('confirmada','realizada')), pago_demo INT NOT NULL CHECK(pago_demo IN (0,1)),
 FOREIGN KEY(usuario_id) REFERENCES usuarios(id), FOREIGN KEY(disponibilidad_id) REFERENCES disponibilidad(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS resenas (
 id VARCHAR(36) PRIMARY KEY, cita_id VARCHAR(36) NOT NULL UNIQUE, puntuacion INT NOT NULL CHECK(puntuacion BETWEEN 1 AND 5), comentario VARCHAR(500) NOT NULL,
 FOREIGN KEY(cita_id) REFERENCES citas(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS consultas (
 id VARCHAR(36) PRIMARY KEY, usuario_id VARCHAR(36) NOT NULL, profesional_id VARCHAR(36) NOT NULL,
 UNIQUE(usuario_id,profesional_id), FOREIGN KEY(usuario_id) REFERENCES usuarios(id), FOREIGN KEY(profesional_id) REFERENCES profesionales(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS mensajes_profesional (
 id VARCHAR(36) PRIMARY KEY, consulta_id VARCHAR(36) NOT NULL, emisor_id VARCHAR(36) NOT NULL, contenido VARCHAR(1000) NOT NULL, fecha VARCHAR(30) NOT NULL,
 FOREIGN KEY(consulta_id) REFERENCES consultas(id), FOREIGN KEY(emisor_id) REFERENCES usuarios(id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS propuestas (
 id VARCHAR(36) PRIMARY KEY, consulta_id VARCHAR(36) NOT NULL, disponibilidad_id VARCHAR(36) NOT NULL,
 estado VARCHAR(20) NOT NULL CHECK(estado IN ('pendiente','aceptada','rechazada')),
 FOREIGN KEY(consulta_id) REFERENCES consultas(id), FOREIGN KEY(disponibilidad_id) REFERENCES disponibilidad(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pagos_cita (
 cita_id VARCHAR(36) PRIMARY KEY, metodo VARCHAR(20) NOT NULL CHECK(metodo='directo'),
 estado VARCHAR(20) NOT NULL CHECK(estado IN ('pendiente','confirmado')),
 FOREIGN KEY(cita_id) REFERENCES citas(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS contexto_cita (
 cita_id VARCHAR(36) PRIMARY KEY, contenido TEXT NOT NULL,
 FOREIGN KEY(cita_id) REFERENCES citas(id)
) ENGINE=InnoDB;
