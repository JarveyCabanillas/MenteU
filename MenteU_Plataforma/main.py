from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
from app.infrastructure.db import Database
from app.adapters.entrada.api import create_app
from fastapi.staticfiles import StaticFiles
app=create_app(Database())
dist=Path(__file__).resolve().parent/'frontend-react'/'dist'
if dist.is_dir():
    app.mount('/',StaticFiles(directory=dist,html=True),name='frontend')
