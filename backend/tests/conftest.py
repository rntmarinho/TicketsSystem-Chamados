"""Configuração comum dos testes: coloca backend/ no sys.path e define
variáveis de banco fictícias (nenhum teste restante usa banco)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
for key, value in {'DB_HOST': '127.0.0.1', 'DB_PORT': '9', 'DB_NAME': 'test',
                   'DB_USER': 'test', 'DB_PASSWORD': 'test'}.items():
    os.environ.setdefault(key, value)
