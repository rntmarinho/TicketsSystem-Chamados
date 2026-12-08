"""Impede servir uma aplicação nova sobre um schema que não foi atualizado."""
from pathlib import Path
from alembic import command
from alembic.config import Config


def upgrade_schema():
    backend = Path(__file__).resolve().parents[1]
    config = Config(str(backend / 'alembic.ini'))
    config.set_main_option('script_location', str(backend / 'alembic'))
    try:
        command.upgrade(config, 'head')
    except Exception as exc:
        raise RuntimeError('Migração do banco falhou. Backend não iniciado; revisar os logs antes de publicar.') from exc
    print('Migrações aplicadas até a revisão atual.')
