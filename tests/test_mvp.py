import pytest
from app import create_app
from db import db, init_db
from rules import complete, releasable
from werkzeug.security import generate_password_hash

@pytest.fixture
def app(tmp_path):
    app=create_app({'TESTING':True,'SECRET_KEY':'test-only-not-a-deployment-secret','DATABASE':str(tmp_path/'test.sqlite3'),'SESSION_COOKIE_SECURE':False})
    with app.app_context():
        init_db()
        db().execute("INSERT INTO usuario(nome,email,senha_hash,perfil) VALUES (?,?,?,?)",('Operador Teste','teste@example.invalid',generate_password_hash('senha-ficticia-123'),'operador'))
        db().commit()
    return app

def post(client,path,**data):
    with client.session_transaction() as s:
        data['csrf']=s.get('csrf','')
    return client.post(path,data=data,follow_redirects=True)

def login(c):
    c.get('/login')
    return post(c,'/login',email='teste@example.invalid',senha='senha-ficticia-123')

@pytest.mark.parametrize('tipo,texto,arquivo,expected',[('nome','Lara','',True),('logo','','logo.png',True),('misto','Lara','',False),('frase','','',False)])
def test_complete(tipo,texto,arquivo,expected):
    assert complete({'tipo':tipo,'texto':texto,'arquivo':arquivo,'local':'Frente'})==expected

def test_release_requires_items():
    assert not releasable([])

def test_login_and_logout(app):
    c=app.test_client()
    assert c.get('/').status_code==401
    assert login(c).status_code==200
    assert post(c,'/logout').status_code==200
    assert c.get('/').status_code==401

def test_order_flow(app):
    c=app.test_client()
    login(c)
    data=dict(codigo='PED-001',marketplace='Demo',loja='Teste',sku='BOLSA-NOME',quantidade='2',prazo='2027-01-01T17:00')
    assert 'Pedido cadastrado' in post(c,'/pedidos',**data).text
    assert 'duplicado' in post(c,'/pedidos',**data).text
    assert 'Liberação bloqueada' in post(c,'/pedidos/1/liberar').text
    post(c,'/pedidos/1',tipo='nome',texto='Lara',local='Frente')
    assert 'Liberação autorizada' in post(c,'/pedidos/1/validar').text
    assert 'Pedido liberado' in post(c,'/pedidos/1/liberar').text
    with app.app_context():
        assert db().execute('SELECT status FROM pedido').fetchone()[0]=='liberado'

def test_csrf(app):
    c=app.test_client()
    login(c)
    assert c.post('/pedidos',data={}).status_code==400
