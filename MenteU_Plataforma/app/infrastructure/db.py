import os, sqlite3
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
class Database:
    def __init__(self,driver=None,path=None):
        self.driver=driver or os.getenv('DB_DRIVER','sqlite')
        self.path=path or os.getenv('DB_PATH',str(ROOT/'menteu-demo.sqlite3'))
    @contextmanager
    def connect(self,write=False):
        if self.driver=='mysql':
            import pymysql
            c=pymysql.connect(host=os.getenv('DB_HOST','127.0.0.1'),port=int(os.getenv('DB_PORT','3306')),user=os.getenv('DB_USER','menteu_app'),password=os.getenv('DB_PASSWORD',''),database=os.getenv('DB_NAME','bd_menteu'),charset='utf8mb4',cursorclass=pymysql.cursors.DictCursor,autocommit=False,connect_timeout=5)
        else:
            c=sqlite3.connect(self.path,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON')
        try:
            if write and self.driver=='sqlite': c.execute('BEGIN IMMEDIATE')
            yield c
            c.commit()
        except Exception:
            c.rollback(); raise
        finally: c.close()
    def run(self,c,sql,args=()):
        cur=c.cursor(); cur.execute(sql.replace('?','%s') if self.driver=='mysql' else sql,args); return cur
    def rows(self,c,sql,args=()): return [dict(r) for r in self.run(c,sql,args).fetchall()]
    def one(self,c,sql,args=()):
        r=self.run(c,sql,args).fetchone(); return dict(r) if r is not None else None
    def initialize(self):
        if self.driver=='sqlite':
            with self.connect() as c: c.executescript((ROOT/'database/menteu_sqlite.sql').read_text())
