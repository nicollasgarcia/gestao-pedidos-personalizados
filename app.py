import os
from pathlib import Path
import click
from flask import Flask
from werkzeug.security import generate_password_hash
from db import db, close_db, init_db
from auth import auth
from orders import orders

def create_app(config=None):
    app=Flask(__name__,instance_relative_config=True)
    app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY'), DATABASE=str(Path(app.instance_path)/'pedidos.sqlite3'), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SECURE=True, SESSION_COOKIE_SAMESITE='Lax', MAX_CONTENT_LENGTH=65536)
    if config: app.config.update(config)
    if not app.config['SECRET_KEY']: raise RuntimeError('Defina SECRET_KEY no ambiente.')
    Path(app.instance_path).mkdir(parents=True,exist_ok=True)
    app.teardown_appcontext(close_db)
    app.register_blueprint(auth)
    app.register_blueprint(orders)
    @app.after_request
    def headers(response):
        response.headers['Content-Security-Policy']="default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Cache-Control']='no-store'
        return response
    @app.cli.command('init-db')
    def init():
        init_db()
        click.echo('Banco inicializado.')
    @app.cli.command('create-user')
    @click.option('--nome',prompt=True)
    @click.option('--email',prompt=True)
    @click.option('--perfil',type=click.Choice(['operador','gestor']),default='operador')
    @click.password_option()
    def user(nome,email,perfil,password):
        if len(password)<12 or len(password)>1024: raise click.ClickException('Senha deve ter de 12 a 1024 caracteres.')
        db().execute('INSERT INTO usuario(nome,email,perfil,senha_hash) VALUES (?,?,?,?)',(nome,email.strip().lower(),perfil,generate_password_hash(password,method='scrypt:131072:8:1')))
        db().commit()
        click.echo('Usuário criado.')
    return app
