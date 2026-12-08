"""Gates de publicação: não perder configuração/anexos nem prosseguir após erro."""
import importlib.util
import io
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

SPEC = importlib.util.spec_from_file_location('atualizar_vps', Path(__file__).resolve().parents[2]/'scripts/atualizar_vps.py')
deploy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(deploy)


def test_configuracao_existente_nao_e_apagada_nem_exposta():
    with pytest.raises(deploy.DeploymentError) as exc:
        deploy.preserve_configuration({'JWT_SECRET_KEY':'segredo-de-teste'}, {})
    assert 'JWT_SECRET_KEY' in str(exc.value) and 'segredo-de-teste' not in str(exc.value)
    deploy.preserve_configuration({'FERNET_KEY':'igual'}, {'FERNET_KEY':'igual'})


def test_anexos_recuperados_sem_sobrescrever_conflitos(tmp_path):
    source=tmp_path/'backup';target=tmp_path/'persistente'
    source.mkdir();target.mkdir()
    (source/'documento.pdf').write_bytes(b'conteudo preservado')
    deploy.copy_missing(source,target)
    assert (target/'documento.pdf').read_bytes()==b'conteudo preservado'
    (target/'documento.pdf').write_bytes(b'outro conteudo')
    with pytest.raises(deploy.DeploymentError):deploy.copy_missing(source,target)
    assert (target/'documento.pdf').read_bytes()==b'outro conteudo'


def test_frontend_antigo_nao_passa_na_verificacao_de_versao():
    health={'status':'online','revision':'novo','modules':{'chamados':'ativo','projetos':'ativo','administracao':'ativo'}}
    with pytest.raises(deploy.DeploymentError):deploy.validate_versions(health,{'revision':'antigo'},'novo')
    deploy.validate_versions(health,{'revision':'novo'},'novo')


def test_migracao_falha_impede_inicializacao_do_backend(monkeypatch):
    from services import schema_migrations
    def falhar(*args):raise ValueError('schema incompatível')
    monkeypatch.setattr(schema_migrations.command,'upgrade',falhar)
    with pytest.raises(RuntimeError,match='Backend não iniciado') as exc:schema_migrations.upgrade_schema()
    assert isinstance(exc.value.__cause__,ValueError)


@pytest.mark.parametrize('falha_migracao',[False,True])
def test_publicacao_conjunta_preserva_backup_e_so_sobe_apos_schema(tmp_path,monkeypatch,falha_migracao):
    revision='a'*40;events=[]
    old_public=tmp_path/'original';(old_public/'gestao_anexos').mkdir(parents=True)
    (old_public/'gestao_anexos/comprovante.pdf').write_bytes(b'comprovante de teste')
    persistent=tmp_path/'persistente'
    config={'services':{'db':{'environment':{'POSTGRES_USER':'teste','POSTGRES_DB':'teste'}},
                        'backend':{'volumes':[{'type':'bind','target':'/app/public/gestao_anexos','source':str(persistent)}]}}}
    ids={'backend':'old-backend','frontend':'old-frontend','db':'same-db'}
    monkeypatch.setattr(deploy,'ROOT',tmp_path)
    monkeypatch.setattr(deploy.Path,'home',lambda:tmp_path/'home')
    monkeypatch.setattr(deploy,'preflight',lambda:(revision,config,ids))
    def compose(*args,**kw):
        events.append(args)
        if args[:1]==('run',):
            if 'alembic' in args:
                if falha_migracao:raise deploy.DeploymentError('migração interrompida')
                assert (persistent/'comprovante.pdf').read_bytes()==b'comprovante de teste'
                return ''
            return json.dumps({'revision':revision,'schema':['0030_frota_registros_senior']})
        if args[:1]==('ps',):return 'same-db'
        return ''
    def run(args,**kw):
        assert args[:2]==['docker','cp']
        shutil.copytree(old_public,Path(args[-1]));return ''
    def dump(*args,**kw):
        kw['stdout'].write(b'PGDMP-backup-teste');return SimpleNamespace(returncode=0)
    monkeypatch.setattr(deploy,'compose',compose)
    monkeypatch.setattr(deploy,'run',run)
    monkeypatch.setattr(deploy.subprocess,'run',dump)
    monkeypatch.setattr(deploy,'wait_for_versions',lambda rev:[{'revision':rev},{'revision':rev}])
    monkeypatch.setattr(deploy,'wait_for_public',lambda rev,url:[{'revision':rev},{'revision':rev}])
    if falha_migracao:
        with pytest.raises(deploy.DeploymentError):deploy.deploy(public_url='https://example.test')
        assert not any(e[0]=='up' for e in events)
    else:
        deploy.deploy(public_url='https://example.test')
        migrate=next(i for i,e in enumerate(events) if 'alembic' in e)
        start=next(i for i,e in enumerate(events) if e[0]=='up')
        assert migrate<start and events[start][-2:]==('backend','frontend')
    assert list((tmp_path/'home/tickets-backups').glob('*/banco.dump'))
    assert not any(e[0] in ('down','rm') for e in events)


def test_check_nao_constroi_nem_para_servicos(monkeypatch):
    monkeypatch.setattr(deploy,'preflight',lambda:('a'*40,{},{}))
    monkeypatch.setattr(deploy,'compose',lambda *args:pytest.fail('check não deve alterar serviços'))
    deploy.deploy(check_only=True)


def test_dominio_apontando_frontend_antigo_nao_conclui_publicacao(monkeypatch):
    revision='a'*40
    health={'status':'online','revision':revision,'modules':{'chamados':'ativo','projetos':'ativo','administracao':'ativo'}}
    def resposta(request,**kwargs):
        value=health if '/api/health' in request.full_url else {'revision':'antigo'}
        return io.BytesIO(json.dumps(value).encode())
    ticks=iter([0,1,61])
    monkeypatch.setattr(deploy.urllib.request,'urlopen',resposta)
    monkeypatch.setattr(deploy.time,'monotonic',lambda:next(ticks))
    monkeypatch.setattr(deploy.time,'sleep',lambda seconds:None)
    with pytest.raises(deploy.DeploymentError,match='domínio público'):
        deploy.wait_for_public(revision,'https://example.test')


def test_preflight_rejeita_build_de_outro_checkout(tmp_path,monkeypatch):
    revision='a'*40
    monkeypatch.setattr(deploy,'os',SimpleNamespace(name='posix'))
    monkeypatch.setattr(deploy,'ROOT',tmp_path)
    def run(args,**kwargs):
        if args[1]=='status':return ''
        if args[1]=='branch':return 'main'
        if args[1]=='remote':return 'git@github.com:rntmarinho/TicketsSystem.git'
        if args[1]=='rev-parse':return revision
        return ''
    config={'services':{'backend':{'build':{'context':str(tmp_path/'outra-copia')}},'frontend':{},'db':{}}}
    monkeypatch.setattr(deploy,'run',run)
    monkeypatch.setattr(deploy,'compose',lambda *args:json.dumps(config) if args[0]=='config' else '')
    with pytest.raises(deploy.DeploymentError,match='outra cópia'):deploy.preflight()


def test_preflight_rejeita_outro_repositorio_sem_atualizar_servicos(tmp_path,monkeypatch):
    monkeypatch.setattr(deploy,'os',SimpleNamespace(name='posix'))
    def run(args,**kwargs):
        if args[1]=='status':return ''
        if args[1]=='branch':return 'main'
        if args[1]=='remote':return 'git@github.com:outro/projeto.git'
        pytest.fail('Não deve consultar outro remoto nem serviços após identificar repositório incorreto')
    monkeypatch.setattr(deploy,'run',run)
    monkeypatch.setattr(deploy,'compose',lambda *args:pytest.fail('Docker não deve ser alterado'))
    with pytest.raises(deploy.DeploymentError,match='remoto não é'):deploy.preflight()
