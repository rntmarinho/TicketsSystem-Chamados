#!/usr/bin/env python3
"""Publica TMS e Suprimentos juntos em uma instalação Docker Compose existente.

Executar na VPS: python3 scripts/atualizar_vps.py --url https://seu-site [--check]
Não troca branch, descarta arquivos, remove volumes ou reverte o banco.
"""
import argparse
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ERROR_LOG = None
CRITICAL_ENV = ('DB_NAME', 'DB_USER', 'DB_PASSWORD', 'JWT_SECRET_KEY', 'FERNET_KEY')


class DeploymentError(RuntimeError):
    pass


def run(args, **kwargs):
    """Saídas de configuração/inspect podem conter segredos: nunca são logadas."""
    result = subprocess.run(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kwargs)
    if result.returncode:
        if ERROR_LOG:
            with ERROR_LOG.open('ab') as log:
                log.write(result.stdout + b'\n' + result.stderr + b'\n')
        raise DeploymentError('Falhou: ' + ' '.join(args[:3]) + '. '
                              'Revisar o log privado da publicação; nenhum segredo foi impresso.')
    return result.stdout.decode('utf-8').strip()


def compose(*args, **kwargs):
    return run(['docker', 'compose', *args], **kwargs)


def preserve_configuration(current, planned):
    differences = [k for k in CRITICAL_ENV if current.get(k) and str(current[k]) != str(planned.get(k) or '')]
    if differences:
        raise DeploymentError('A configuração nova alteraria valores existentes: ' + ', '.join(differences) +
            '. Preservar os valores no .env/override de produção antes de executar. Valores não exibidos.')


def copy_missing(source, destination):
    """Resgata uploads antes de ativar novos mounts, sem sobrescrever conflitos."""
    if source.is_symlink() or destination.is_symlink():
        raise DeploymentError('Link simbólico em diretório de anexos; revisar manualmente.')
    destination.mkdir(parents=True, exist_ok=True)
    for item in source.iterdir():
        target = destination / item.name
        if item.is_symlink() or target.is_symlink():
            raise DeploymentError('Link simbólico em anexo; revisar manualmente.')
        if item.is_dir():
            copy_missing(item, target)
        elif target.exists():
            if not target.is_file() or not filecmp.cmp(item, target, shallow=False):
                raise DeploymentError('Há anexos diferentes com o mesmo caminho. Backup preservado; revisar antes de publicar.')
        else:
            shutil.copy2(item, target)


def validate_versions(backend, frontend, expected):
    if backend.get('status') != 'online' or backend.get('revision') != expected or frontend.get('revision') != expected:
        raise DeploymentError('Frontend ou backend não está executando o commit esperado.')
    if backend.get('modules') != {'chamados': 'ativo', 'projetos': 'ativo', 'administracao': 'ativo'}:
        raise DeploymentError('A resposta do backend não confirma os módulos atualizados.')


def preflight():
    if sys.version_info < (3, 9):
        raise DeploymentError('A rotina requer Python 3.9 ou mais recente na VPS.')
    if os.name == 'nt':
        raise DeploymentError('Executar na VPS Linux que hospeda o site, não no computador Windows.')
    if run(['git', 'status', '--porcelain', '--untracked-files=no']):
        raise DeploymentError('Há alterações locais versionadas. Preservar/revisar sem git reset --hard.')
    if run(['git', 'branch', '--show-current']) != 'main':
        raise DeploymentError('Atualizar o checkout para main antes de executar.')
    remote = run(['git', 'remote', 'get-url', 'origin'])
    if not re.search(r'[:/]rntmarinho/TicketsSystem(?:\.git)?$', remote, re.IGNORECASE):
        raise DeploymentError('O remoto não é rntmarinho/TicketsSystem. Revisar o checkout usado pela hospedagem.')
    run(['git', 'fetch', 'origin', 'main'])
    revision = run(['git', 'rev-parse', 'HEAD'])
    if revision != run(['git', 'rev-parse', 'FETCH_HEAD']) or not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise DeploymentError('Checkout diferente da main remota. Executar git pull --ff-only origin main.')
    compose('version')
    config = json.loads(compose('config', '--format', 'json'))
    services = config.get('services', {})
    if not {'backend', 'frontend', 'db'} <= services.keys():
        raise DeploymentError('Compose não corresponde à instalação TicketsSystem esperada.')
    for service in ('backend', 'frontend'):
        context = services[service].get('build', {}).get('context', '')
        if Path(context).resolve() != ROOT / service:
            raise DeploymentError('Contexto de build aponta para outra cópia do projeto: ' + service)
    ids = {service: compose('ps', '--all', '-q', service) for service in ('backend', 'frontend', 'db')}
    if any(not i or '\n' in i for i in ids.values()):
        raise DeploymentError('Esperada uma instalação existente com um container de cada serviço.')
    for service, identifier in ids.items():
        # Evita atualizar outro projeto/container a partir do diretório errado.
        name = run(['docker', 'inspect', '--format', '{{.Name}}', identifier]).lstrip('/')
        if name != services[service].get('container_name'):
            raise DeploymentError('Container diferente do Compose esperado: ' + service)
    current_env = json.loads(run(['docker', 'inspect', '--format', '{{json .Config.Env}}', ids['backend']]))
    preserve_configuration(dict(v.split('=', 1) for v in current_env if '=' in v),
                           services['backend'].get('environment', {}))
    db_env = services['db'].get('environment', {})
    if compose('exec', '-T', 'db', 'psql', '-U', db_env['POSTGRES_USER'], '-d', db_env['POSTGRES_DB'],
               '-Atqc', 'SELECT 1') != '1':
        raise DeploymentError('Banco não respondeu à pré-verificação.')
    mounts = services['backend'].get('volumes', [])
    needed = {'/app/public/anexos', '/app/public/gestao_anexos'}
    if not needed <= {v.get('target') for v in mounts if v.get('type') == 'bind'}:
        raise DeploymentError('Faltam mounts persistentes dos anexos de chamados/projetos.')
    return revision, config, ids


def wait_for_versions(expected):
    code = ('import json,urllib.request;'
            'a=json.load(urllib.request.urlopen("http://frontend/api/health",timeout=5));'
            'b=json.load(urllib.request.urlopen("http://frontend/version.json",timeout=5));'
            'print(json.dumps([a,b]))')
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            values = json.loads(compose('exec', '-T', 'backend', 'python', '-c', code))
            validate_versions(*values, expected)
            return values
        except (DeploymentError, json.JSONDecodeError):
            time.sleep(3)
    raise DeploymentError('Aplicação não confirmou a versão nova pelo proxy em 90s. Verificar logs; não repetir migrações às cegas.')


def wait_for_public(expected, url):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            values=[]
            for path in ('/api/health','/version.json'):
                request=urllib.request.Request(url.rstrip('/')+path+'?revision='+expected,
                                               headers={'Cache-Control':'no-cache'})
                with urllib.request.urlopen(request,timeout=5) as response:
                    values.append(json.load(response))
            validate_versions(*values,expected)
            return values
        except (DeploymentError, OSError, ValueError):
            time.sleep(3)
    raise DeploymentError('O domínio público ainda não confirmou frontend e backend novos. Revisar proxy/DNS/cache ou outra instalação na VPS.')


def deploy(check_only=False, public_url=None):
    global ERROR_LOG
    if public_url:
        parsed=urllib.parse.urlsplit(public_url)
        if parsed.scheme!='https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise DeploymentError('Informar a URL HTTPS pública, sem credenciais ou parâmetros.')
    elif not check_only:
        raise DeploymentError('Informar --url para conferir a versão pelo domínio público.')
    revision, config, ids = preflight()
    print('Pré-verificação concluída. Commit:', revision, flush=True)
    if check_only:
        print('Nenhum build, parada, migração ou alteração de dados foi executado.')
        return
    backup = Path.home() / 'tickets-backups' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + revision[:12])
    backup.mkdir(parents=True, mode=0o700, exist_ok=False)
    backup.chmod(0o700)
    ERROR_LOG = backup / 'erros.log'
    (backup / 'versao.json').write_text(json.dumps({'revision': revision, 'containers': ids}), encoding='utf-8')
    # Builds usam o mesmo SHA nas duas imagens, sem depender do cache anterior.
    print('Logs/backup privados:', backup, flush=True)
    print('Construindo frontend e backend...', flush=True)
    compose('build', '--no-cache', '--build-arg', 'APP_REVISION=' + revision, 'backend', 'frontend')
    print('Interrompendo escritas e preservando banco e anexos em:', backup, flush=True)
    compose('stop', 'frontend', 'backend')
    try:
        database = config['services']['db']['environment']
        dump_command = ['docker', 'compose', 'exec', '-T', 'db', 'pg_dump', '-U', database['POSTGRES_USER'],
                        '-d', database['POSTGRES_DB'], '-Fc']
        with (backup / 'banco.dump').open('xb') as output:
            result = subprocess.run(dump_command, cwd=ROOT, stdout=output, stderr=subprocess.PIPE)
        if result.returncode or not (backup / 'banco.dump').stat().st_size:
            (backup / 'backup-erros.log').write_bytes(result.stderr)
            raise DeploymentError('Backup do banco falhou. Containers novos não serão iniciados.')
        with (backup / 'banco.dump').open('rb') as input_file:
            compose('exec', '-T', 'db', 'pg_restore', '--list', stdin=input_file)
        run(['docker', 'cp', ids['backend'] + ':/app/public', str(backup / 'public')])
        # Salva o .env na pasta privada, fora do Git. Overrides permanecem intactos.
        if (ROOT / '.env').is_file():
            shutil.copyfile(ROOT / '.env', backup / 'config.env')
        for volume in config['services']['backend'].get('volumes', []):
            target = volume.get('target', '')
            if volume.get('type') == 'bind' and target.startswith('/app/public/'):
                relative = Path(target.removeprefix('/app/public/'))
                if '..' in relative.parts:
                    raise DeploymentError('Caminho de anexo inválido no Compose.')
                source = backup / 'public' / relative
                if source.exists():
                    copy_missing(source, Path(volume['source']))
        print('Backup legível. Aplicando migrações e validando schema...', flush=True)
        compose('run', '--rm', '--no-deps', 'backend', 'python', '-m', 'alembic', 'upgrade', 'head')
        schema = json.loads(compose('run', '--rm', '--no-deps', 'backend', 'python', 'scripts/verificar_publicacao.py'))
        if schema.get('revision') != revision:
            raise DeploymentError('A imagem de migração não corresponde ao commit esperado.')
        compose('up', '-d', '--no-deps', '--force-recreate', 'backend', 'frontend')
        values = wait_for_versions(revision)
        public_values = wait_for_public(revision, public_url)
        if compose('ps', '-q', 'db') != ids['db']:
            raise DeploymentError('O container do banco mudou durante a publicação. Revisar instalação.')
        (backup / 'resultado.json').write_text(json.dumps({'schema': schema, 'health': values, 'public': public_values}), encoding='utf-8')
    except Exception:
        print('Publicação interrompida. Preservar backup e logs. Não houve rollback automático do banco.', file=sys.stderr)
        print('Backup:', backup, file=sys.stderr)
        raise
    print('TMS e Suprimentos publicados no mesmo commit:', revision)
    print('Backup:', backup)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='apenas pré-verificação, sem publicar')
    parser.add_argument('--url', required=True, help='URL HTTPS pública do sistema, para validar a publicação real')
    options = parser.parse_args()
    os.umask(0o077)
    try:
        deploy(options.check, options.url)
    except (DeploymentError, OSError, ValueError) as exc:
        print('ERRO:', exc, file=sys.stderr)
        sys.exit(1)
