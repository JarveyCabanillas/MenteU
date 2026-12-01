import os
from uuid import uuid4
from app.domain.rules import check_booking,RuleError
from app.infrastructure.security import DISABLED_PASSWORD
class SqlBooking:
    def __init__(self,db): self.db=db
    def reserve(self,user_id,slot_id,modality,accepted,payment,proposal_id=None,payment_method=None,context=''):
        d=self.db
        with d.connect(write=True) as c:
            slot=d.one(c,'''
                SELECT h.*,o.costo,o.modalidad FROM disponibilidad h
                JOIN profesionales p ON p.id=h.profesional_id
                JOIN opciones_atencion o ON o.id=p.opcion_id
                JOIN usuarios u ON u.id=p.usuario_id
                LEFT JOIN verificacion_profesional v ON v.profesional_id=p.id
                WHERE h.id=? AND u.password_hash<>? AND (v.estado='aprobado' OR v.estado IS NULL)
            ''',(slot_id,DISABLED_PASSWORD))
            check_booking(slot,modality,accepted)
            cost=float(slot['costo'])
            payment_status='no_aplica'
            if cost>0:
                if payment_method=='directo' and not payment:
                    payment_status='pendiente'
                elif payment_method is None and payment and os.getenv('PAYMENT_TEST_MODE')=='1':
                    payment_status='simulado'
                else:
                    raise RuleError('Selecciona un método de pago.')
            if proposal_id:
                p=d.one(c,'SELECT t.*,q.usuario_id FROM propuestas t JOIN consultas q ON q.id=t.consulta_id WHERE t.id=?',(proposal_id,))
                if not p or p['usuario_id']!=user_id or p['disponibilidad_id']!=slot_id or p['estado']!='pendiente': raise RuleError('Propuesta no disponible.',409)
                if d.run(c,"UPDATE propuestas SET estado='aceptada' WHERE id=? AND estado='pendiente'",(proposal_id,)).rowcount!=1: raise RuleError('Propuesta ya resuelta.',409)
            if d.run(c,"UPDATE disponibilidad SET estado='reservada' WHERE id=? AND estado='libre'",(slot_id,)).rowcount!=1: raise RuleError('Horario ya reservado.',409)
            cid=str(uuid4())
            d.run(c,'INSERT INTO citas VALUES (?,?,?,?,?,?,?)',(cid,user_id,slot_id,modality,cost,'confirmada',int(payment_status=='simulado')))
            if payment_status=='pendiente':
                d.run(c,'INSERT INTO pagos_cita (cita_id,metodo,estado) VALUES (?,?,?)',(cid,'directo','pendiente'))
            if context:
                d.run(c,'INSERT INTO contexto_cita (cita_id,contenido) VALUES (?,?)',(cid,context))
            return {'id':cid,'estado':'confirmada','inicio':slot['inicio'],'modalidad':modality,'costo':cost,'pago_estado':payment_status,'metodo_pago':'directo' if payment_status=='pendiente' else None}
