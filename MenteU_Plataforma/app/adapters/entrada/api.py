import os, secrets, re, logging
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from typing import Literal
from uuid import uuid4
from functools import lru_cache
from fastapi import FastAPI, Depends, Header, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from app.domain.rules import RuleError
from app.domain.support import consultation_draft,support_resources
from app.infrastructure.accounts import retire_demo_accounts
from app.infrastructure.security import DISABLED_PASSWORD,Tokens,hash_password,verify_password
from app.adapters.salida.booking import SqlBooking
from app.adapters.salida.ai import DemoAI,GeminiAI,LocalAI
from app.application.use_cases import BookAppointment,OrientStudent
from models.train import fit_model
uid=lambda:str(uuid4())
Role = Literal['estudiante','profesional']
Modality = Literal['virtual','presencial','mixta']
Category = Literal['bienestar_universitario','estres_academico','situaciones_personales']
ACTIVE_PROFESSIONAL = '''
    u.password_hash<>?
    AND (v.estado='aprobado' OR v.estado IS NULL)
'''

class Register(BaseModel):
    alias:str=Field(min_length=2,max_length=100); correo:str=Field(max_length=190); password:str=Field(min_length=10,max_length=128)
    rol:Role='estudiante'
    especialidad:str|None=Field(default=None,max_length=150)
    categoria:Category='situaciones_personales'
    modalidad:Modality='mixta'
    costo:Decimal|None=Field(default=None,ge=20,le=45,max_digits=4,decimal_places=2)
class Login(BaseModel):
    correo:str=Field(max_length=190); password:str=Field(max_length=128)
    rol:Role='estudiante'
class ProfessionalSettings(BaseModel):
    especialidad:str=Field(min_length=2,max_length=150)
    categoria:Category
    modalidad:Modality
    costo:Decimal=Field(ge=0,le=45,max_digits=4,decimal_places=2)
class Availability(BaseModel):
    inicio:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$')
    fin:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$')
class TrustedContact(BaseModel):
    nombre:str=Field(min_length=2,max_length=100)
    telefono:str=Field(min_length=7,max_length=40)
class ConsultationOptions(BaseModel):
    compartir_contexto:bool=False
    contexto:str|None=Field(default=None,max_length=1000)
class Message(BaseModel):
    role:str; text:str=Field(min_length=1,max_length=2000)
class Chat(BaseModel):
    session_id:str; messages:list[Message]=Field(min_length=1,max_length=20); api_consent:bool=False
class Recommend(BaseModel):
    session_id:str; contexto:str=Field(min_length=1,max_length=10000); autorizado:bool=False
class Resources(BaseModel):
    session_id:str
    contexto:str|None=Field(default=None,min_length=1,max_length=10000)
    autorizado:bool=False
class Booking(BaseModel):
    slot_id:str; modalidad:str; condiciones:bool=False; pago_demo:bool=False; proposal_id:str|None=None
    metodo_pago:str|None=Field(default=None,pattern='^directo$')
    compartir_contexto:bool=False
    contexto:str|None=Field(default=None,max_length=4000)
class Review(BaseModel):
    puntuacion:int=Field(ge=1,le=5); comentario:str=Field(default='',max_length=500)
class Text(BaseModel):
    text:str=Field(min_length=1,max_length=1000)
class Draft(BaseModel):
    texto:str=Field(min_length=1,max_length=1000)
    autorizado:bool=False
class Proposal(BaseModel):
    slot_id:str

def create_app(db,secret=None,ai_mode=None):
    db.initialize()
    retire_demo_accounts(db)
    mode=(ai_mode or os.getenv('AI_MODE','local')).strip().lower()
    if mode not in ('local','gemini','demo'):
        raise ValueError('AI_MODE debe ser local, gemini o demo.')
    tokens=Tokens(secret or os.getenv('APP_SECRET') or secrets.token_hex(32))

    @lru_cache(maxsize=1)
    def model(): return fit_model()

    if mode=='gemini':
        ai=OrientStudent(GeminiAI())
    elif mode=='demo':
        ai=OrientStudent(DemoAI())
    else:
        ai=OrientStudent(LocalAI(lambda text: str(model().predict([text])[0])))
    book=BookAppointment(SqlBooking(db))
    app=FastAPI(title='MenteU API',version='0.1.0'); app.add_middleware(CORSMiddleware,allow_origins=os.getenv('CORS_ORIGINS','http://localhost:5173,http://127.0.0.1:5173').split(','),allow_methods=['GET','POST'],allow_headers=['Authorization','Content-Type'])
    @app.exception_handler(RuleError)
    async def rule_handler(req,exc): return JSONResponse({'detail':exc.message},status_code=exc.status)
    @app.exception_handler(Exception)
    async def unexpected(req,exc):
        logging.error('Error interno: %s',type(exc).__name__); return JSONResponse({'detail':'Servicio temporalmente no disponible.'},status_code=503)
    def current(authorization:str=Header(default='')):
        if not authorization.startswith('Bearer '): raise RuleError('Inicia sesión.',401)
        id=tokens.read(authorization[7:])
        with db.connect() as c: u=db.one(c,'SELECT id,alias,correo,rol FROM usuarios WHERE id=? AND password_hash<>?',(id,DISABLED_PASSWORD))
        if not u: raise RuleError('Cuenta no disponible.',401)
        return u
    def student(u):
        if u['rol']!='estudiante': raise RuleError('Solo estudiantes.',403)
    def professional_profile(c,u,write=False):
        if u['rol']!='profesional': raise RuleError('Solo psicólogos.',403)
        lock=' FOR UPDATE' if write and db.driver=='mysql' else ''
        profile=db.one(c,'''
            SELECT p.id,p.nombre,p.especialidad,p.categoria,p.opcion_id,o.tipo,o.modalidad,
                   o.costo,COALESCE(v.estado,'aprobado') AS estado
            FROM profesionales p JOIN opciones_atencion o ON o.id=p.opcion_id
            LEFT JOIN verificacion_profesional v ON v.profesional_id=p.id
            WHERE p.usuario_id=?
        '''+lock,(u['id'],))
        if not profile: raise RuleError('Perfil no encontrado.',404)
        return profile
    def public_profile(c,pid):
        profile=db.one(c,f'''
            SELECT p.id FROM profesionales p JOIN usuarios u ON u.id=p.usuario_id
            LEFT JOIN verificacion_profesional v ON v.profesional_id=p.id
            WHERE p.id=? AND {ACTIVE_PROFESSIONAL}
        ''',(pid,DISABLED_PASSWORD))
        if not profile: raise RuleError('Perfil no disponible.',404)
    def owned_session(c,sid,u,closed=None):
        s=db.one(c,'SELECT * FROM sesiones_orientacion WHERE id=? AND usuario_id=?',(sid,u['id']))
        if not s: raise RuleError('Sesión no encontrada.',404)
        if closed is not None and (s['estado']=='cerrada')!=closed: raise RuleError('Estado de sesión inválido.',409)
        return s
    def consultation(c,cid,u):
        q=db.one(c,'SELECT q.*,p.usuario_id AS profesional_usuario FROM consultas q JOIN profesionales p ON p.id=q.profesional_id WHERE q.id=?',(cid,))
        if not q or u['id'] not in (q['usuario_id'],q['profesional_usuario']): raise RuleError('Consulta no encontrada.',404)
        return q
    @app.get('/api/health')
    def health():
        with db.connect() as c: db.one(c,'SELECT 1 AS ok')
        return {'status':'ok','db':db.driver,'ai_mode':mode}
    @app.post('/api/auth/registro',status_code=201)
    def register(b:Register):
        email=b.correo.strip().lower(); alias=b.alias.strip()
        if len(alias)<2 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email): raise RuleError('Nombre o correo inválido.')
        speciality=(b.especialidad or '').strip()
        if b.rol=='profesional' and (len(speciality)<2 or b.costo is None):
            raise RuleError('Indica tu especialidad y el precio por sesión (S/ 20 a S/ 45).')
        with db.connect(write=True) as c:
            if db.one(c,'SELECT id FROM usuarios WHERE correo=?',(email,)): raise RuleError('Correo ya registrado.',409)
            id=uid(); db.run(c,'INSERT INTO usuarios VALUES (?,?,?,?,?)',(id,alias,email,hash_password(b.password),b.rol))
            if b.rol=='profesional':
                option_id=uid(); profile_id=uid()
                db.run(c,'INSERT INTO opciones_atencion VALUES (?,?,?,?,?,?,?)',(option_id,speciality,'particular',b.modalidad,'',float(b.costo),0))
                db.run(c,'INSERT INTO profesionales VALUES (?,?,?,?,?,?)',(profile_id,id,option_id,alias,speciality,b.categoria))
                db.run(c,'INSERT INTO verificacion_profesional VALUES (?,?)',(profile_id,'pendiente'))
        return {'token':tokens.issue(id),'usuario':{'id':id,'alias':alias,'rol':b.rol}}
    @app.post('/api/auth/login')
    def login(b:Login):
        with db.connect() as c: u=db.one(c,'SELECT * FROM usuarios WHERE correo=?',(b.correo.strip().lower(),))
        if not u or not verify_password(b.password,u['password_hash']): raise RuleError('Credenciales incorrectas.',401)
        if u['rol']!=b.rol: raise RuleError('El tipo de cuenta no coincide.',403)
        return {'token':tokens.issue(u['id']),'usuario':{k:u[k] for k in ('id','alias','rol')}}
    @app.get('/api/perfil/contacto-emergencia')
    def trusted_contact(u=Depends(current)):
        student(u)
        with db.connect() as c:
            contact=db.one(c,'SELECT nombre,telefono FROM contactos_confianza WHERE usuario_id=?',(u['id'],))
        return JSONResponse({'contacto':contact},headers={'Cache-Control':'no-store'})
    @app.post('/api/perfil/contacto-emergencia')
    def save_trusted_contact(b:TrustedContact,u=Depends(current)):
        student(u)
        name=b.nombre.strip()
        phone=re.sub(r'[\s().-]','',b.telefono)
        if len(name)<2 or not re.fullmatch(r'\+?[1-9][0-9]{6,14}',phone):
            raise RuleError('Revisa el nombre y el número de teléfono.')
        with db.connect(write=True) as c:
            if db.driver=='mysql':
                db.one(c,'SELECT id FROM usuarios WHERE id=? FOR UPDATE',(u['id'],))
            if db.one(c,'SELECT usuario_id FROM contactos_confianza WHERE usuario_id=?',(u['id'],)):
                db.run(c,'UPDATE contactos_confianza SET nombre=?,telefono=? WHERE usuario_id=?',(name,phone,u['id']))
            else:
                db.run(c,'INSERT INTO contactos_confianza VALUES (?,?,?)',(u['id'],name,phone))
        return JSONResponse({'contacto':{'nombre':name,'telefono':phone}},headers={'Cache-Control':'no-store'})
    @app.post('/api/perfil/contacto-emergencia/eliminar')
    def delete_trusted_contact(u=Depends(current)):
        student(u)
        with db.connect(write=True) as c:
            db.run(c,'DELETE FROM contactos_confianza WHERE usuario_id=?',(u['id'],))
        return {'contacto':None}
    @app.post('/api/sesiones',status_code=201)
    def session(u=Depends(current)):
        student(u); id=uid()
        with db.connect(write=True) as c: db.run(c,'INSERT INTO sesiones_orientacion VALUES (?,?,?)',(id,u['id'],'abierta'))
        return {'id':id}
    def messages(b):
        if any(m.role not in ('user','assistant') or not m.text.strip() for m in b.messages) or not any(m.role=='user' for m in b.messages): raise RuleError('Conversación inválida.')
        if mode=='gemini' and not b.api_consent: raise RuleError('Autoriza el envío del texto al proveedor externo.',403)
        return [m.model_dump() for m in b.messages]
    @app.post('/api/chat')
    def chat(b:Chat,u=Depends(current)):
        with db.connect() as c: owned_session(c,b.session_id,u,False)
        return {'text':ai.execute(messages(b)), 'mode':mode}
    @app.post('/api/resumen')
    def summary(b:Chat,u=Depends(current)):
        with db.connect() as c: owned_session(c,b.session_id,u,False)
        result=ai.execute(messages(b),True)
        with db.connect(write=True) as c: owned_session(c,b.session_id,u,False); db.run(c,"UPDATE sesiones_orientacion SET estado='cerrada' WHERE id=?",(b.session_id,))
        return {'text':result,'mode':mode}
    @app.post('/api/recomendaciones')
    def recommend(b:Recommend,u=Depends(current)):
        if not b.autorizado: raise RuleError('Recomendación opcional no autorizada.',403)
        with db.connect() as c: owned_session(c,b.session_id,u,True)
        cat=str(model().predict([b.contexto])[0])
        with db.connect(write=True) as c:
            owned_session(c,b.session_id,u,True)
            if not db.one(c,'SELECT sesion_id FROM consentimientos WHERE sesion_id=? AND tipo=?',(b.session_id,'ver_opciones')): db.run(c,'INSERT INTO consentimientos VALUES (?,?,?)',(b.session_id,'ver_opciones',1))
            db.run(c,'INSERT INTO recomendaciones VALUES (?,?,?,?)',(uid(),b.session_id,cat,'logistica-sintetica-72'))
        return {'categoria':cat,'aviso':'Sugerencia experimental, no clínica. Puedes elegir cualquier opción.'}
    @app.post('/api/recursos')
    def resources(b:Resources,u=Depends(current)):
        student(u)
        if not b.autorizado: raise RuleError('Autoriza la selección de recursos.',403)
        context=(b.contexto or '').strip()
        category=None
        with db.connect() as c:
            owned_session(c,b.session_id,u,True)
            if not context:
                saved=db.one(c,'SELECT categoria FROM recomendaciones WHERE sesion_id=? ORDER BY id LIMIT 1',(b.session_id,))
                if saved: category=saved['categoria']
        if context: category=str(model().predict([context])[0])
        return {'recursos':support_resources(category)}
    @app.get('/api/profesionales')
    def professionals(tipo:str='',categoria:str='',u=Depends(current)):
        with db.connect() as c:
            rows=db.rows(c,f'''
                SELECT p.id,p.nombre,p.especialidad,p.categoria,o.tipo,o.modalidad,o.costo,o.descripcion
                FROM profesionales p JOIN opciones_atencion o ON o.id=p.opcion_id
                JOIN usuarios u ON u.id=p.usuario_id
                LEFT JOIN verificacion_profesional v ON v.profesional_id=p.id
                WHERE {ACTIVE_PROFESSIONAL}
                ORDER BY o.tipo,p.nombre,p.id
            ''',(DISABLED_PASSWORD,))
            for r in rows:
                stats=db.one(c,'SELECT AVG(r.puntuacion) AS rating,COUNT(r.id) AS reviews FROM resenas r JOIN citas t ON t.id=r.cita_id JOIN disponibilidad h ON h.id=t.disponibilidad_id WHERE h.profesional_id=?',(r['id'],))
                r['rating']=float(stats['rating']) if stats['rating'] is not None else None; r['reviews']=stats['reviews']
        return [r for r in rows if (not tipo or r['tipo']==tipo) and (not categoria or r['categoria']==categoria)]
    @app.get('/api/profesionales/{pid}/resenas')
    def professional_reviews(pid:str,u=Depends(current)):
        with db.connect() as c:
            public_profile(c,pid)
            return db.rows(c,'''
                SELECT r.puntuacion,r.comentario
                FROM resenas r
                JOIN citas t ON t.id=r.cita_id
                JOIN disponibilidad h ON h.id=t.disponibilidad_id
                WHERE h.profesional_id=?
                ORDER BY h.inicio DESC,r.id
            ''',(pid,))
    @app.get('/api/profesionales/mi-perfil')
    def own_profile(u=Depends(current)):
        with db.connect() as c:
            profile=professional_profile(c,u)
        profile.pop('opcion_id')
        return profile
    @app.post('/api/profesionales/mi-perfil')
    def update_own_profile(b:ProfessionalSettings,u=Depends(current)):
        specialty=b.especialidad.strip()
        if len(specialty)<2: raise RuleError('Indica tu especialidad.')
        with db.connect(write=True) as c:
            profile=professional_profile(c,u,write=True)
            if (profile['tipo']=='institucional' and b.costo!=0) or (profile['tipo']!='institucional' and b.costo<20):
                raise RuleError('El precio debe ser S/ 0 para atención institucional, o de S/ 20 a S/ 45 por sesión particular.')
            db.run(c,'UPDATE profesionales SET especialidad=?,categoria=? WHERE id=?',(specialty,b.categoria,profile['id']))
            db.run(c,'UPDATE opciones_atencion SET nombre=?,modalidad=?,costo=? WHERE id=?',(specialty,b.modalidad,float(b.costo),profile['opcion_id']))
            updated=professional_profile(c,u)
        updated.pop('opcion_id')
        return updated
    @app.get('/api/profesionales/mi-agenda')
    def own_availability(u=Depends(current)):
        with db.connect() as c:
            profile=professional_profile(c,u)
            return db.rows(c,"SELECT id,inicio,fin,estado FROM disponibilidad WHERE profesional_id=? AND fin>? AND estado<>'bloqueada' ORDER BY inicio",
                           (profile['id'],datetime.now(timezone(timedelta(hours=-5))).strftime('%Y-%m-%dT%H:%M')))
    @app.post('/api/profesionales/mi-agenda',status_code=201)
    def add_availability(b:Availability,u=Depends(current)):
        try:
            start=datetime.fromisoformat(b.inicio)
            end=datetime.fromisoformat(b.fin)
        except ValueError:
            raise RuleError('Indica fechas y horas válidas.')
        now=datetime.now(timezone(timedelta(hours=-5))).replace(tzinfo=None)
        if end<=start or start<=now:
            raise RuleError('Indica un horario futuro con una hora de fin posterior.')
        slot_id=uid()
        with db.connect(write=True) as c:
            profile=professional_profile(c,u)
            lock=' FOR UPDATE' if db.driver=='mysql' else ''
            if lock:
                db.one(c,'SELECT id FROM profesionales WHERE id=? FOR UPDATE',(profile['id'],))
            if db.one(c,"SELECT id FROM disponibilidad WHERE profesional_id=? AND inicio<? AND fin>? AND estado<>'bloqueada'"+lock,
                      (profile['id'],b.fin,b.inicio)):
                raise RuleError('El horario se cruza con otro de tu agenda.',409)
            archived=db.one(c,"SELECT id FROM disponibilidad WHERE profesional_id=? AND inicio=? AND estado='bloqueada'"+lock,
                            (profile['id'],b.inicio))
            if archived:
                slot_id=archived['id']
                db.run(c,"UPDATE disponibilidad SET fin=?,estado='libre' WHERE id=?",(b.fin,slot_id))
            else:
                db.run(c,'INSERT INTO disponibilidad VALUES (?,?,?,?,?)',(slot_id,profile['id'],b.inicio,b.fin,'libre'))
        return {'id':slot_id,'inicio':b.inicio,'fin':b.fin,'estado':'libre'}
    @app.post('/api/profesionales/mi-agenda/{slot_id}/eliminar')
    def remove_availability(slot_id:str,u=Depends(current)):
        with db.connect(write=True) as c:
            profile=professional_profile(c,u)
            if db.run(c,"UPDATE disponibilidad SET estado='bloqueada' WHERE id=? AND profesional_id=? AND estado='libre'",
                      (slot_id,profile['id'])).rowcount!=1:
                raise RuleError('El horario no está disponible para eliminar.',409)
            db.run(c,"UPDATE propuestas SET estado='rechazada' WHERE disponibilidad_id=? AND estado='pendiente'",(slot_id,))
        return {'estado':'bloqueada'}
    @app.get('/api/disponibilidad')
    def availability(profesional_id:str,u=Depends(current)):
        with db.connect() as c:
            public_profile(c,profesional_id)
            return db.rows(c,"SELECT * FROM disponibilidad WHERE profesional_id=? AND estado='libre' AND inicio>? ORDER BY inicio",(profesional_id,datetime.now(timezone(timedelta(hours=-5))).strftime('%Y-%m-%dT%H:%M')))
    @app.post('/api/citas',status_code=201)
    def reserve(b:Booking,u=Depends(current)):
        student(u)
        context=(b.contexto or '').strip() if b.compartir_contexto else ''
        return book.execute(u['id'],b.slot_id,b.modalidad,b.condiciones,b.pago_demo,b.proposal_id,b.metodo_pago,context)
    @app.get('/api/citas')
    def appointments(u=Depends(current)):
        with db.connect() as c:
            rows=db.rows(c,'''
                SELECT t.*,h.inicio,p.nombre,p.usuario_id AS profesional_usuario,
                       pago.metodo AS metodo_pago,pago.estado AS pago_estado,contexto.contenido AS contexto_autorizado,
                       EXISTS(SELECT 1 FROM resenas r WHERE r.cita_id=t.id) AS valorada
                FROM citas t
                JOIN disponibilidad h ON h.id=t.disponibilidad_id
                JOIN profesionales p ON p.id=h.profesional_id
                LEFT JOIN pagos_cita pago ON pago.cita_id=t.id
                LEFT JOIN contexto_cita contexto ON contexto.cita_id=t.id
                WHERE t.usuario_id=? OR p.usuario_id=?
                ORDER BY h.inicio
            ''',(u['id'],u['id']))
        for row in rows:
            reviewed=bool(row.pop('valorada'))
            if row['pago_estado'] is None:
                row['pago_estado']='simulado' if row['pago_demo'] else ('no_aplica' if float(row['costo'])==0 else 'sin_registro')
            if u['rol']=='estudiante': row['valorada']=reviewed
        return rows
    @app.post('/api/citas/{cid}/pago/confirmar')
    def confirm_payment(cid:str,u=Depends(current)):
        if u['rol']!='profesional':
            raise RuleError('Solo el profesional asignado puede registrar el pago.',403)
        with db.connect(write=True) as c:
            payment=db.one(c,'''
                SELECT pago.estado FROM pagos_cita pago
                JOIN citas t ON t.id=pago.cita_id
                JOIN disponibilidad h ON h.id=t.disponibilidad_id
                JOIN profesionales p ON p.id=h.profesional_id
                WHERE pago.cita_id=? AND p.usuario_id=? AND pago.metodo='directo'
            ''',(cid,u['id']))
            if not payment:
                raise RuleError('Pago no encontrado.',404)
            db.run(c,"UPDATE pagos_cita SET estado='confirmado' WHERE cita_id=? AND estado='pendiente'",(cid,))
        return {'pago_estado':'confirmado'}
    @app.post('/api/citas/{cid}/realizar')
    def complete(cid:str,u=Depends(current)):
        if u['rol']!='profesional': raise RuleError('Solo el psicólogo asignado puede cerrar la cita.',403)
        with db.connect(write=True) as c:
            t=db.one(c,'SELECT t.id,p.usuario_id FROM citas t JOIN disponibilidad h ON h.id=t.disponibilidad_id JOIN profesionales p ON p.id=h.profesional_id WHERE t.id=?',(cid,))
            if not t or t['usuario_id']!=u['id']: raise RuleError('Cita no encontrada.',404)
            db.run(c,"UPDATE citas SET estado='realizada' WHERE id=?",(cid,))
        return {'estado':'realizada'}
    @app.post('/api/citas/{cid}/resena',status_code=201)
    def review(cid:str,b:Review,u=Depends(current)):
        student(u)
        with db.connect(write=True) as c:
            lock=' FOR UPDATE' if db.driver=='mysql' else ''
            t=db.one(c,'SELECT estado FROM citas WHERE id=? AND usuario_id=?'+lock,(cid,u['id']))
            if not t: raise RuleError('Cita no encontrada.',404)
            if t['estado']!='realizada': raise RuleError('La atención aún no se ha realizado.',409)
            if db.one(c,'SELECT id FROM resenas WHERE cita_id=?',(cid,)): raise RuleError('Ya existe una valoración.',409)
            db.run(c,'INSERT INTO resenas VALUES (?,?,?,?)',(uid(),cid,b.puntuacion,b.comentario.strip()))
        return {'estado':'registrada'}
    @app.post('/api/consultas/{pid}',status_code=201)
    def start_query(pid:str,b:ConsultationOptions|None=None,u=Depends(current)):
        student(u)
        with db.connect(write=True) as c:
            public_profile(c,pid)
            if db.driver=='mysql':
                db.one(c,'SELECT id FROM usuarios WHERE id=? FOR UPDATE',(u['id'],))
            q=db.one(c,'SELECT id FROM consultas WHERE usuario_id=? AND profesional_id=?',(u['id'],pid))
            if not q:
                q={'id':uid()}
                db.run(c,'INSERT INTO consultas VALUES (?,?,?)',(q['id'],u['id'],pid))
            context=(b.contexto or '').strip() if b and b.compartir_contexto else ''
            if context and not db.one(c,'SELECT id FROM mensajes_profesional WHERE consulta_id=? AND emisor_id=? AND contenido=?',
                                       (q['id'],u['id'],context)):
                db.run(c,'INSERT INTO mensajes_profesional VALUES (?,?,?,?,?)',
                       (uid(),q['id'],u['id'],context,datetime.now().isoformat(timespec='microseconds')))
            return q
    @app.get('/api/consultas')
    def queries(u=Depends(current)):
        with db.connect() as c: return db.rows(c,'SELECT q.*,p.nombre,s.alias FROM consultas q JOIN profesionales p ON p.id=q.profesional_id JOIN usuarios s ON s.id=q.usuario_id WHERE q.usuario_id=? OR p.usuario_id=?',(u['id'],u['id']))
    @app.get('/api/consultas/{cid}')
    def get_query(cid:str,u=Depends(current)):
        with db.connect() as c:
            q=consultation(c,cid,u); msgs=db.rows(c,'SELECT * FROM mensajes_profesional WHERE consulta_id=? ORDER BY fecha',(cid,)); props=db.rows(c,'SELECT t.*,h.inicio FROM propuestas t JOIN disponibilidad h ON h.id=t.disponibilidad_id WHERE t.consulta_id=?',(cid,)); return {'consulta':q,'mensajes':msgs,'propuestas':props}
    @app.post('/api/consultas/{cid}/borrador')
    def draft(cid:str,b:Draft,u=Depends(current)):
        student(u)
        if not b.autorizado: raise RuleError('Autoriza la preparación del borrador.',403)
        with db.connect() as c:
            query=consultation(c,cid,u)
            public_profile(c,query['profesional_id'])
        text=b.texto.strip()
        if not text: raise RuleError('Escribe una consulta para preparar el borrador.')
        return {'texto':consultation_draft(text)}
    @app.post('/api/consultas/{cid}/mensajes',status_code=201)
    def send(cid:str,b:Text,u=Depends(current)):
        if not b.text.strip(): raise RuleError('Mensaje vacío.')
        with db.connect(write=True) as c:
            query=consultation(c,cid,u)
            public_profile(c,query['profesional_id'])
            db.run(c,'INSERT INTO mensajes_profesional VALUES (?,?,?,?,?)',
                   (uid(),cid,u['id'],b.text,datetime.now().isoformat(timespec='microseconds')))
        return {'estado':'registrado'}
    @app.post('/api/consultas/{cid}/propuestas',status_code=201)
    def propose(cid:str,b:Proposal,u=Depends(current)):
        with db.connect(write=True) as c:
            q=consultation(c,cid,u)
            if q['profesional_usuario']!=u['id']: raise RuleError('Solo el profesional propone horarios.',403)
            public_profile(c,q['profesional_id'])
            lock=' FOR UPDATE' if db.driver=='mysql' else ''
            slot=db.one(c,"SELECT id FROM disponibilidad WHERE id=? AND profesional_id=? AND estado='libre' AND inicio>?"+lock,
                        (b.slot_id,q['profesional_id'],datetime.now(timezone(timedelta(hours=-5))).strftime('%Y-%m-%dT%H:%M')))
            if not slot: raise RuleError('Horario no disponible.',409)
            id=uid(); db.run(c,'INSERT INTO propuestas VALUES (?,?,?,?)',(id,cid,b.slot_id,'pendiente'))
        return {'id':id}
    @app.post('/api/propuestas/{pid}/rechazar')
    def reject(pid:str,u=Depends(current)):
        student(u)
        with db.connect(write=True) as c:
            t=db.one(c,'SELECT p.*,q.usuario_id FROM propuestas p JOIN consultas q ON q.id=p.consulta_id WHERE p.id=?',(pid,))
            if not t or t['usuario_id']!=u['id']: raise RuleError('Propuesta no encontrada.',404)
            if db.run(c,"UPDATE propuestas SET estado='rechazada' WHERE id=? AND estado='pendiente'",(pid,)).rowcount!=1: raise RuleError('Propuesta ya resuelta.',409)
        return {'estado':'rechazada'}
    return app
