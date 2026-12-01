import pytest
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from app.infrastructure.db import Database
from app.infrastructure.security import Tokens,hash_password
from app.adapters.entrada.api import create_app
from gestionar_profesionales import approve_professional

PASSWORD='Prueba-MenteU-123!'
STUDENT_EMAIL='estudiante@menteu.test'

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('PAYMENT_TEST_MODE','1')
    db=Database('sqlite',str(tmp_path/'menteu.sqlite3'))
    app=create_app(db,secret='test-only',ai_mode='demo')
    password_hash=hash_password(PASSWORD)
    profiles=[
        ('p1','Bienestar Universitario','Psicología para estudiantes','bienestar_universitario','institucional',0),
        ('p2','Psic. Ana Torres','Ansiedad y estrés académico','estres_academico','particular',20),
        ('p3','Psic. Luis Mendoza','Orientación universitaria','situaciones_personales','particular',35),
        ('p4','Psic. Carla Rojas','Situaciones personales','situaciones_personales','particular',45),
    ]
    day=(datetime.now(timezone(timedelta(hours=-5)))+timedelta(days=1)).date().isoformat()
    with db.connect(write=True) as conn:
        db.run(conn,'INSERT INTO usuarios VALUES (?,?,?,?,?)',('test-student','Estudiante',STUDENT_EMAIL,password_hash,'estudiante'))
        for i,(pid,name,specialty,category,kind,price) in enumerate(profiles,1):
            owner=f'test-owner-{i}'
            option=f'test-option-{i}'
            db.run(conn,'INSERT INTO usuarios VALUES (?,?,?,?,?)',(owner,name,f'pro{i}@menteu.test',password_hash,'profesional'))
            db.run(conn,'INSERT INTO opciones_atencion VALUES (?,?,?,?,?,?,?)',(option,specialty,kind,'mixta','',price,0))
            db.run(conn,'INSERT INTO profesionales VALUES (?,?,?,?,?,?)',(pid,owner,option,name,specialty,category))
            db.run(conn,'INSERT INTO verificacion_profesional VALUES (?,?)',(pid,'aprobado'))
            for hour,minute in ((10,0),(11,30),(14,0),(15,30)):
                start=f'{day}T{hour:02}:{minute:02}'
                end=(datetime.fromisoformat(start)+timedelta(minutes=45)).isoformat(timespec='minutes')
                db.run(conn,'INSERT INTO disponibilidad VALUES (?,?,?,?,?)',(f'{pid}-{hour}-{minute}',pid,start,end,'libre'))
    return TestClient(app,raise_server_exceptions=False)

def auth(c,email=STUDENT_EMAIL):
    role='estudiante' if email==STUDENT_EMAIL else 'profesional'
    r=c.post('/api/auth/login',json={'correo':email,'password':PASSWORD,'rol':role})
    assert r.status_code==200,r.text
    return {'Authorization':'Bearer '+r.json()['token']}
def test_chat(client):
    h=auth(client); s=client.post('/api/sesiones',headers=h).json()['id']; b={'session_id':s,'messages':[{'role':'user','text':'Necesito organizar los estudios.'}]}
    assert client.post('/api/chat',headers=h,json=b).json()['mode']=='demo'
    assert client.post('/api/resumen',headers=h,json=b).status_code==200
    r={'session_id':s,'contexto':'Tengo muchos exámenes','autorizado':False}; assert client.post('/api/recomendaciones',headers=h,json=r).status_code==403
    r['autorizado']=True; assert client.post('/api/recomendaciones',headers=h,json=r).status_code==200
    assert client.post('/api/chat',headers=h,json=b).status_code==409

def test_booking_review(client):
    h=auth(client); p=auth(client,'pro1@menteu.test'); slot=client.get('/api/disponibilidad?profesional_id=p1',headers=h).json()[0]['id']; b={'slot_id':slot,'modalidad':'virtual','condiciones':True}
    r=client.post('/api/citas',headers=h,json=b); assert r.status_code==201,r.text; cid=r.json()['id']
    assert client.post('/api/citas',headers=h,json=b).status_code==409
    assert client.post(f'/api/citas/{cid}/resena',headers=h,json={'puntuacion':5}).status_code==409
    assert client.get('/api/citas',headers=h).json()[0]['valorada'] is False
    assert client.post(f'/api/citas/{cid}/realizar',headers=p).status_code==200
    assert client.post(f'/api/citas/{cid}/resena',headers=p,json={'puntuacion':5}).status_code==403
    assert client.post(f'/api/citas/{cid}/resena',headers=h,json={'puntuacion':5,'comentario':'Atención puntual.'}).status_code==201
    assert client.post(f'/api/citas/{cid}/resena',headers=h,json={'puntuacion':5}).status_code==409
    assert client.get('/api/citas',headers=h).json()[0]['valorada'] is True
    assert 'valorada' not in client.get('/api/citas',headers=p).json()[0]

    slot=client.get('/api/disponibilidad?profesional_id=p1',headers=h).json()[0]['id']
    assert slot!=b['slot_id']
    another=client.post('/api/citas',headers=h,json={**b,'slot_id':slot})
    assert another.status_code==201
    other_id=another.json()['id']
    assert client.post(f'/api/citas/{other_id}/realizar',headers=p).status_code==200
    assert client.post(f'/api/citas/{other_id}/resena',headers=h,json={'puntuacion':3}).status_code==201
    profile=next(p for p in client.get('/api/profesionales',headers=h).json() if p['id']=='p1')
    assert (profile['rating'],profile['reviews'])==(4.0,2)
    assert client.get('/api/profesionales/p1/resenas').status_code==401
    assert client.get('/api/profesionales/p1/resenas',headers=h).json()==[
        {'puntuacion':3,'comentario':''},
        {'puntuacion':5,'comentario':'Atención puntual.'},
    ]
    assert client.get('/api/profesionales/p2/resenas',headers=h).json()==[]

def test_professional(client):
    h=auth(client); p=auth(client,'pro2@menteu.test'); q=client.post('/api/consultas/p2',headers=h).json()['id']; assert client.post(f'/api/consultas/{q}/mensajes',headers=h,json={'text':'Consulta ficticia'}).status_code==201
    assert client.post(f'/api/consultas/{q}/mensajes',headers=p,json={'text':'Respuesta de prueba'}).status_code==201
    assert len(client.get(f'/api/consultas/{q}',headers=h).json()['mensajes'])==2
    slot=client.get('/api/disponibilidad?profesional_id=p2',headers=p).json()[0]['id']; prop=client.post(f'/api/consultas/{q}/propuestas',headers=p,json={'slot_id':slot}).json()['id']; b={'slot_id':slot,'modalidad':'virtual','condiciones':True,'proposal_id':prop}
    assert client.post('/api/citas',headers=h,json=b).status_code==400
    b['pago_demo']=True; assert client.post('/api/citas',headers=h,json=b).status_code==201
    assert client.get(f'/api/consultas/{q}',headers=h).json()['propuestas'][0]['estado']=='aceptada'

def test_access(client):
    assert client.get('/api/citas').status_code==401
    assert client.post('/api/auth/registro',json={'alias':'Prueba','correo':'prueba@demo.test','password':'Passworddemo1!'}).status_code==201
    h=auth(client); q=client.post('/api/consultas/p1',headers=h).json()['id']; p=auth(client,'pro2@menteu.test'); assert client.get(f'/api/consultas/{q}',headers=p).status_code==404

def test_mockup_directory(client):
    h=auth(client)
    profiles=client.get('/api/profesionales',headers=h).json()
    assert [(p['nombre'],float(p['costo'])) for p in profiles]==[('Bienestar Universitario',0),('Psic. Ana Torres',20),('Psic. Carla Rojas',45),('Psic. Luis Mendoza',35)]
    assert all(p['reviews']==0 and p['rating'] is None for p in profiles)
    slots=client.get('/api/disponibilidad?profesional_id=p2',headers=h).json()
    assert {s['inicio'][11:16] for s in slots}=={'10:00','11:30','14:00','15:30'}

def test_reject_proposal(client):
    h=auth(client); p=auth(client,'pro2@menteu.test')
    q=client.post('/api/consultas/p2',headers=h).json()['id']
    slot=client.get('/api/disponibilidad?profesional_id=p2',headers=p).json()[0]['id']
    prop=client.post(f'/api/consultas/{q}/propuestas',headers=p,json={'slot_id':slot}).json()['id']
    assert client.post(f'/api/propuestas/{prop}/rechazar',headers=h,json={}).status_code==200
    assert client.get(f'/api/consultas/{q}',headers=h).json()['propuestas'][0]['estado']=='rechazada'


def test_editable_consultation_draft(client):
    h=auth(client)
    p=auth(client,'pro2@menteu.test')
    q=client.post('/api/consultas/p2',headers=h).json()['id']
    url=f'/api/consultas/{q}/borrador'
    text='¿Hay disponibilidad para una cita virtual?'
    assert client.post(url,headers=h,json={'texto':text}).status_code==403
    assert client.post(url,headers=p,json={'texto':text,'autorizado':True}).status_code==403
    result=client.post(url,headers=h,json={'texto':text,'autorizado':True})
    assert result.status_code==200
    assert text in result.json()['texto']
    assert result.json()['texto']!=text
    assert client.get(f'/api/consultas/{q}',headers=p).json()['mensajes']==[]
    edited='¿Podría atenderme de forma virtual?'
    assert client.post(f'/api/consultas/{q}/mensajes',headers=h,json={'text':edited}).status_code==201
    messages=client.get(f'/api/consultas/{q}',headers=p).json()['mensajes']
    assert [m['contenido'] for m in messages]==[edited]


def test_contextual_resources(client):
    h=auth(client)
    s=client.post('/api/sesiones',headers=h).json()['id']
    context='Me preocupa desaprobar porque tengo exámenes y entregas de trabajos.'
    data={'session_id':s,'contexto':context,'autorizado':True}
    assert client.post('/api/recursos',headers=h,json=data).status_code==409
    assert client.post('/api/resumen',headers=h,json={'session_id':s,'messages':[{'role':'user','text':context}]}).status_code==200
    assert client.post('/api/recursos',headers=h,json={**data,'autorizado':False}).status_code==403
    other=client.post('/api/auth/registro',json={'alias':'Otra','correo':'otra@demo.test','password':'Passworddemo1!'}).json()
    assert client.post('/api/recursos',headers={'Authorization':'Bearer '+other['token']},json=data).status_code==404
    generic=client.post('/api/recursos',headers=h,json={'session_id':s,'autorizado':True}).json()
    assert generic['recursos'][0]['titulo']=='Buscar orientación universitaria'
    response=client.post('/api/recursos',headers=h,json=data)
    assert response.status_code==200
    assert response.json()['recursos'][0]['titulo']=='Ordenar pendientes académicos'


def test_registered_roles_profile_approval_and_agenda(tmp_path):
    db=Database('sqlite',str(tmp_path/'roles.sqlite3'))
    client=TestClient(create_app(db,secret='test-only',ai_mode='local'))
    student=client.post('/api/auth/registro',json={
        'alias':'Estudiante','correo':STUDENT_EMAIL,'password':PASSWORD,'rol':'estudiante',
    })
    assert student.status_code==201
    student_headers={'Authorization':'Bearer '+student.json()['token']}
    credentials={'correo':'pro@menteu.test','password':PASSWORD,'rol':'profesional'}
    profile={
        **credentials,'alias':'Psicóloga','especialidad':'Orientación',
        'categoria':'situaciones_personales','modalidad':'virtual','costo':35,
    }
    for cost in (19,46):
        assert client.post('/api/auth/registro',json={**profile,'costo':cost}).status_code==422
    professional=client.post('/api/auth/registro',json=profile)
    assert professional.status_code==201,professional.text
    assert client.post('/api/auth/login',json={**credentials,'rol':'estudiante'}).status_code==403
    login=client.post('/api/auth/login',json=credentials)
    assert login.status_code==200
    assert login.json()['usuario']['rol']=='profesional'
    headers={'Authorization':'Bearer '+login.json()['token']}
    own=client.get('/api/profesionales/mi-perfil',headers=headers).json()
    assert own['estado']=='pendiente'
    assert client.get('/api/profesionales',headers=student_headers).json()==[]
    assert client.get('/api/profesionales/mi-perfil',headers=student_headers).status_code==403
    assert client.get('/api/disponibilidad',headers=student_headers,params={'profesional_id':own['id']}).status_code==404

    day=(datetime.now(timezone(timedelta(hours=-5)))+timedelta(days=3)).date().isoformat()
    times={'inicio':f'{day}T10:00','fin':f'{day}T11:00'}
    agenda='/api/profesionales/mi-agenda'
    assert client.post(agenda,headers=student_headers,json=times).status_code==403
    slot=client.post(agenda,headers=headers,json=times)
    assert slot.status_code==201
    assert client.post(agenda,headers=headers,json={**times,'inicio':f'{day}T10:30'}).status_code==409
    assert approve_professional(db,credentials['correo'],institutional=True)
    directory=client.get('/api/profesionales',headers=student_headers).json()
    assert len(directory)==1
    assert (directory[0]['id'],directory[0]['tipo'],directory[0]['costo'])==(own['id'],'institucional',0)
    assert client.get('/api/disponibilidad',headers=student_headers,params={'profesional_id':own['id']}).json()[0]['id']==slot.json()['id']
    assert client.post(f"{agenda}/{slot.json()['id']}/eliminar",headers=headers,json={}).status_code==200
    assert client.get(agenda,headers=headers).json()==[]


def test_trusted_contact_is_private_and_student_only(client):
    path='/api/perfil/contacto-emergencia'
    headers=auth(client)
    professional=auth(client,'pro2@menteu.test')
    other=client.post('/api/auth/registro',json={
        'alias':'Otra estudiante','correo':'separate@menteu.test','password':PASSWORD,
    }).json()
    other_headers={'Authorization':'Bearer '+other['token']}
    assert client.get(path).status_code==401
    assert client.get(path,headers=professional).status_code==403
    assert client.post(path,headers=headers,json={'nombre':'Familiar','telefono':'555<script>'}).status_code==400
    saved=client.post(path,headers=headers,json={'nombre':'Familiar','telefono':'+51 912-345-678'})
    assert saved.json()=={'contacto':{'nombre':'Familiar','telefono':'+51912345678'}}
    assert saved.headers['cache-control']=='no-store'
    assert client.get(path,headers=headers).json()==saved.json()
    assert client.get(path,headers=other_headers).json()=={'contacto':None}
    assert client.post(path+'/eliminar',headers=headers,json={}).status_code==200
    assert client.get(path,headers=headers).json()=={'contacto':None}


def test_existing_demo_login_and_tokens_retired_without_history_loss(tmp_path):
    db=Database('sqlite',str(tmp_path/'legacy.sqlite3'))
    db.initialize()
    old_hash=hash_password(PASSWORD)
    with db.connect(write=True) as conn:
        db.run(conn,'INSERT INTO usuarios VALUES (?,?,?,?,?)',('est-demo','Anterior','estudiante@demo.test',old_hash,'estudiante'))
        db.run(conn,'INSERT INTO sesiones_orientacion VALUES (?,?,?)',('previous-session','est-demo','cerrada'))
        db.run(conn,'INSERT INTO usuarios VALUES (?,?,?,?,?)',('account-p2','Anterior','prof2@demo.test',old_hash,'profesional'))
    client=TestClient(create_app(db,secret='test-only',ai_mode='demo'))
    for account, email, role in [('est-demo','estudiante@demo.test','estudiante'),('account-p2','prof2@demo.test','profesional')]:
        assert client.post('/api/auth/login',json={'correo':email,'password':PASSWORD,'rol':role}).status_code==401
        headers={'Authorization':'Bearer '+Tokens('test-only').issue(account)}
        assert client.get('/api/citas',headers=headers).status_code==401
    with db.connect() as conn:
        assert db.one(conn,'SELECT usuario_id FROM sesiones_orientacion WHERE id=?',('previous-session',))=={'usuario_id':'est-demo'}


def test_consultation_only_shares_explicit_summary(client):
    headers=auth(client)
    text='Resumen compartido voluntariamente.'
    options={'compartir_contexto':False,'contexto':text}
    consultation=client.post('/api/consultas/p2',headers=headers,json=options).json()['id']
    detail=f'/api/consultas/{consultation}'
    assert client.get(detail,headers=headers).json()['mensajes']==[]
    options['compartir_contexto']=True
    for _ in range(2):
        assert client.post('/api/consultas/p2',headers=headers,json=options).json()['id']==consultation
    read=client.get(detail,headers=auth(client,'pro2@menteu.test')).json()['mensajes']
    assert [entry['contenido'] for entry in read]==[text]
