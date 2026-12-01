from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.adapters.entrada.api import create_app
from app.infrastructure.db import Database


def test_payment_recorded_by_assigned_professional(tmp_path, monkeypatch):
    monkeypatch.delenv('PAYMENT_TEST_MODE', raising=False)
    database = Database('sqlite', str(tmp_path / 'directo.sqlite3'))
    with TestClient(create_app(database, secret='test-only', ai_mode='local')) as client:
        def register(alias, email, role, **profile):
            result = client.post('/api/auth/registro', json={
                'alias': alias, 'correo': email, 'rol': role, 'password': 'Test-MenteU-123',
                **profile,
            })
            assert result.status_code == 201, result.text
            return {'Authorization': 'Bearer ' + result.json()['token']}

        student = register('Estudiante', 'estudiante@payments.test', 'estudiante')
        profile_data = {'especialidad': 'Orientación universitaria', 'costo': 35}
        professional = register('Profesional', 'asignado@payments.test', 'profesional', **profile_data)
        outsider = register('Otra profesional', 'otra@payments.test', 'profesional', **profile_data)
        profile = client.get('/api/profesionales/mi-perfil', headers=professional).json()
        assert client.get('/api/profesionales', headers=student).json() == []
        with database.connect(write=True) as conn:
            database.run(conn, "UPDATE verificacion_profesional SET estado='aprobado' WHERE profesional_id=?", (profile['id'],))

        future = datetime.now(timezone(timedelta(hours=-5))) + timedelta(days=2)
        start = future.strftime('%Y-%m-%dT%H:%M')
        end = (future + timedelta(minutes=45)).strftime('%Y-%m-%dT%H:%M')
        slot = client.post('/api/profesionales/mi-agenda', headers=professional, json={'inicio': start, 'fin': end})
        assert slot.status_code == 201, slot.text
        request = {'slot_id': slot.json()['id'], 'modalidad': 'virtual', 'condiciones': True}
        assert client.post('/api/citas', headers=student, json={**request, 'pago_demo': True}).status_code == 400
        receipt = client.post('/api/citas', headers=student, json={
            **request, 'metodo_pago': 'directo', 'compartir_contexto': True, 'contexto': 'Busco orientación académica.',
        })
        assert receipt.status_code == 201, receipt.text
        assert receipt.json()['pago_estado'] == 'pendiente'
        assert receipt.json()['costo'] == 35
        assert client.post('/api/citas', headers=student, json={**request, 'metodo_pago': 'directo'}).status_code == 409

        route = f"/api/citas/{receipt.json()['id']}/pago/confirmar"
        assert client.post(route, headers=student).status_code == 403
        assert client.post(route, headers=outsider).status_code == 404
        status = client.post(route, headers=professional)
        assert status.json()['pago_estado'] == 'confirmado'
        appointment = client.get('/api/citas', headers=student).json()[0]
        assert appointment['pago_estado'] == 'confirmado'
        assert appointment['contexto_autorizado'] == 'Busco orientación académica.'
        assert client.get('/api/citas', headers=outsider).json() == []
