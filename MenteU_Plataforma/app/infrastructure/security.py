import base64, hashlib, hmac, secrets, time, json
from app.domain.rules import RuleError

DISABLED_PASSWORD = '!disabled'

def hash_password(password):
    salt=secrets.token_hex(16)
    return salt+':'+hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def verify_password(password,encoded):
    try:
        salt,value=encoded.split(':'); got=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex(); return hmac.compare_digest(value,got)
    except (ValueError,TypeError): return False
class Tokens:
    def __init__(self,secret): self.secret=secret.encode()
    def issue(self,uid):
        raw=base64.urlsafe_b64encode(json.dumps({'sub':uid,'exp':int(time.time())+3600}).encode()).decode()
        return raw+'.'+hmac.new(self.secret,raw.encode(),hashlib.sha256).hexdigest()
    def read(self,token):
        try:
            raw,sig=token.split('.'); expected=hmac.new(self.secret,raw.encode(),hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig,expected): raise ValueError()
            p=json.loads(base64.urlsafe_b64decode(raw)); assert p['exp']>time.time(); return p['sub']
        except Exception: raise RuleError('Sesión inválida o vencida.',401)
