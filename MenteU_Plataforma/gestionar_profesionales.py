"""Approve a professional profile from the server after verifying the operator."""

import argparse
from pathlib import Path

from dotenv import load_dotenv

from app.infrastructure.db import Database
from app.infrastructure.security import DISABLED_PASSWORD


def approve_professional(db, email, institutional=False):
    with db.connect(write=True) as conn:
        lock = ' FOR UPDATE' if db.driver == 'mysql' else ''
        profile = db.one(conn, '''
            SELECT p.id,p.opcion_id
            FROM profesionales p JOIN usuarios u ON p.usuario_id=u.id
            WHERE u.correo=? AND u.rol='profesional' AND u.password_hash<>?
        ''' + lock, (email.strip().lower(), DISABLED_PASSWORD))
        if profile is None:
            return False
        state = db.one(conn, 'SELECT estado FROM verificacion_profesional WHERE profesional_id=?' + lock,
                       (profile['id'],))
        if state is None:
            db.run(conn, 'INSERT INTO verificacion_profesional VALUES (?,?)', (profile['id'], 'aprobado'))
        else:
            db.run(conn, "UPDATE verificacion_profesional SET estado='aprobado' WHERE profesional_id=?",
                   (profile['id'],))
        if institutional:
            db.run(conn, "UPDATE opciones_atencion SET tipo='institucional',costo=0 WHERE id=?",
                   (profile['opcion_id'],))
            db.run(conn, "UPDATE profesionales SET categoria='bienestar_universitario' WHERE id=?",
                   (profile['id'],))
        return True


def main():
    parser = argparse.ArgumentParser(description='Revisa o aprueba perfiles profesionales en la base de MenteU.')
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('listar', help='Muestra cuentas profesionales registradas.')
    approve = commands.add_parser('aprobar', help='Publica el perfil después de verificar al profesional.')
    approve.add_argument('correo')
    approve.add_argument('--institucional', action='store_true', help='Ofrece atención institucional gratuita.')
    args = parser.parse_args()
    load_dotenv(Path(__file__).resolve().parent / '.env')
    db = Database()
    db.initialize()
    if args.action == 'aprobar':
        if not approve_professional(db, args.correo, args.institucional):
            parser.exit(1, 'No se encontró una cuenta profesional habilitada.\n')
        print('Perfil aprobado.')
        return
    with db.connect() as conn:
        accounts = db.rows(conn, '''
            SELECT p.nombre,u.correo,COALESCE(v.estado,'aprobado') AS estado
            FROM profesionales p JOIN usuarios u ON p.usuario_id=u.id
            LEFT JOIN verificacion_profesional v ON v.profesional_id=p.id
            WHERE u.rol='profesional' AND u.password_hash<>?
            ORDER BY p.nombre,u.correo
        ''', (DISABLED_PASSWORD,))
    for item in accounts:
        print(f"{item['estado']}\t{item['nombre']}\t{item['correo']}")


if __name__ == '__main__':
    main()
