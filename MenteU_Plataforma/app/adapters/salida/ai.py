import os, re, json, urllib.request
from app.domain.rules import RuleError
SYSTEM='Eres MenteU, prototipo universitario de orientación no clínica. Responde en español con empatía y brevedad. No diagnostiques ni prescribas, no suplantes profesionales ni prometas confidencialidad absoluta. No inventes citas ni contactos. Si hay peligro inmediato, anima a buscar apoyo humano y servicios de emergencia locales; no te presentes como servicio de crisis. No pidas datos identificables. Ofrece opciones voluntarias y no decisiones clínicas.'
class DemoAI:
    def reply(self,messages,summary=False):
        if summary: return 'Resumen de demostración: se ha compartido una preocupación. Puedes revisar opciones de orientación o terminar aquí. No es un diagnóstico.'
        return 'Respuesta simulada: gracias por compartirlo. Puede ser útil dedicar un momento a ordenar lo que te preocupa y buscar apoyo de una persona de confianza. ¿Qué te gustaría priorizar ahora?'
class LocalAI:
    responses = {
        'bienestar_universitario': (
            'Buscar orientación universitaria',
            'Podemos empezar por identificar qué tipo de apoyo buscas. ¿Qué te gustaría conversar con una persona de orientación?'),
        'estres_academico': (
            'Organizar las responsabilidades académicas',
            'Puede ayudar escoger una sola tarea y definir el primer paso. ¿Qué entrega o examen te gustaría organizar primero?'),
        'situaciones_personales': (
            'Explorar apoyo para una situación personal',
            'Tómate el tiempo que necesites. ¿Hay algo concreto que quieras conversar o alguna persona de confianza con quien prefieras hablar?'),
    }

    def __init__(self, classify):
        self.classify = classify

    def reply(self, messages, summary=False):
        user_messages = [message['text'] for message in messages if message['role'] == 'user']
        context = ' '.join(user_messages) if summary else user_messages[-1]
        topic, response = self.responses[self.classify(context)]
        if summary:
            return f'Tema orientativo: {topic}. Puedes revisar recursos o explorar opciones de atención.'
        return response

class GeminiAI:
    def reply(self,messages,summary=False):
        key=os.getenv('GEMINI_API_KEY',''); model=os.getenv('GEMINI_MODEL','').removeprefix('models/')
        if not key or not re.fullmatch(r'[A-Za-z0-9._-]+',model): raise RuleError('API Gemini sin configurar.',503)
        contents=[{'role':'user' if m['role']=='user' else 'model','parts':[{'text':m['text']}]} for m in messages]
        if summary: contents.append({'role':'user','parts':[{'text':'Resume de forma orientativa y no clínica la conversación. No inventes datos.'}]})
        data={'system_instruction':{'parts':[{'text':SYSTEM}]},'contents':contents,'generationConfig':{'maxOutputTokens':800}}
        try:
            req=urllib.request.Request('https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',data=json.dumps(data).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key},method='POST')
            with urllib.request.urlopen(req,timeout=25) as f: r=json.load(f)
            text=' '.join(p['text'] for p in r['candidates'][0]['content']['parts'] if 'text' in p and not p.get('thought'))
            if not text: raise ValueError()
            return text
        except Exception: raise RuleError('Servicio de IA no disponible. No se generó respuesta.',503)
