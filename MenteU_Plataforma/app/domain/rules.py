from datetime import datetime,timezone,timedelta
class RuleError(Exception):
    def __init__(self, message, status=400):
        self.message, self.status = message, status

def check_booking(slot, modalidad, accepted):
    if not accepted: raise RuleError('Acepta las condiciones antes de reservar.')
    if not slot or slot['estado'] != 'libre': raise RuleError('Horario no disponible.',409)
    if slot['inicio'] <= datetime.now(timezone(timedelta(hours=-5))).strftime('%Y-%m-%dT%H:%M'): raise RuleError('El horario ya pasó.',409)
    if modalidad not in ('virtual','presencial') or slot['modalidad'] not in (modalidad,'mixta'):
        raise RuleError('Modalidad no disponible.')
