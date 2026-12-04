import sqlite3
from flask import g, current_app

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'], timeout=5)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db

def close_db(error=None):
    conn = g.pop('db', None)
    if conn is not None:
        conn.close()

def init_db():
    db().executescript("""
    CREATE TABLE IF NOT EXISTS usuario (
        id INTEGER PRIMARY KEY, nome TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        senha_hash TEXT NOT NULL, perfil TEXT NOT NULL CHECK(perfil IN ('operador','gestor')),
        ativo INTEGER NOT NULL DEFAULT 1 CHECK(ativo IN (0,1))
    );
    CREATE TABLE IF NOT EXISTS pedido (
        id INTEGER PRIMARY KEY, codigo TEXT NOT NULL, marketplace TEXT NOT NULL,
        loja TEXT NOT NULL, sku TEXT NOT NULL, quantidade INTEGER NOT NULL CHECK(quantidade>0),
        prazo TEXT NOT NULL, criado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        status TEXT NOT NULL DEFAULT 'pendente' CHECK(status IN ('pendente','validado','liberado','cancelado')),
        usuario_id INTEGER NOT NULL REFERENCES usuario(id), UNIQUE(codigo, marketplace, loja)
    );
    CREATE TABLE IF NOT EXISTS personalizacao (
        id INTEGER PRIMARY KEY, pedido_id INTEGER NOT NULL REFERENCES pedido(id),
        tipo TEXT NOT NULL CHECK(tipo IN ('nome','frase','logo','misto')),
        texto TEXT NOT NULL DEFAULT '', arquivo TEXT NOT NULL DEFAULT '',
        local TEXT NOT NULL DEFAULT '', observacoes TEXT NOT NULL DEFAULT '',
        validado INTEGER NOT NULL DEFAULT 0 CHECK(validado IN (0,1)),
        validador_id INTEGER REFERENCES usuario(id), data_validacao TEXT
    );
    CREATE TABLE IF NOT EXISTS sessao (
        token TEXT PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuario(id),
        ultimo_acesso INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS tentativa (
        email TEXT PRIMARY KEY, total INTEGER NOT NULL, bloqueado_ate INTEGER NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_pedido_status_prazo ON pedido(status,prazo);
    CREATE INDEX IF NOT EXISTS idx_personalizacao_pedido ON personalizacao(pedido_id);
    """)
    db().commit()
