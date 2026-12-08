"""Verificação somente leitura do schema exigido por Chamados e Projetos."""
import json
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

REQUIRED_SCHEMA = {
    'projects': {'id', 'name'},
    'tasks': {'id', 'project_id'},
    'attachments': {'task_id', 'project_id', 'folder_id'},
}


def verificar():
    from sqlalchemy import inspect
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from alembic.script import ScriptDirectory
    from database.gestao_db import engine

    config = Config(str(BACKEND / 'alembic.ini'))
    config.set_main_option('script_location', str(BACKEND / 'alembic'))
    esperadas = set(ScriptDirectory.from_config(config).get_heads())
    with engine.connect() as conn:
        atuais = set(MigrationContext.configure(conn).get_current_heads())
        if atuais != esperadas:
            raise RuntimeError('Revisão do banco diferente da revisão exigida pelo código.')
        inspector = inspect(conn)
        for tabela, campos in REQUIRED_SCHEMA.items():
            if not inspector.has_table(tabela):
                raise RuntimeError(f'Tabela necessária ausente: {tabela}.')
            faltantes = campos - {c['name'] for c in inspector.get_columns(tabela)}
            if faltantes:
                raise RuntimeError(f'Colunas necessárias ausentes em {tabela}: {sorted(faltantes)}.')
    return {'revision': os.getenv('APP_REVISION', 'unknown'), 'schema': sorted(atuais),
            'modules': ['chamados', 'projetos', 'administracao']}


if __name__ == '__main__':
    print(json.dumps(verificar(), ensure_ascii=False))
