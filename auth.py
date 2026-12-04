import secrets
import time
from flask import Blueprint, request, session, redirect, url_for, render_template, g, abort
from werkzeug.security import check_password_hash
from db import db

auth = Blueprint('auth', __name__)

@auth.before_app_request
def load_user():
    g.user = None
    token = session.get('token')
    if token:
        row = db().execute('SELECT u.*, s.ultimo_acesso FROM sessao s JOIN usuario u ON u.id=s.usuario_id WHERE s.token=? AND u.ativo=1', (token,)).fetchone()
        now = int(time.time())
        if row and now-row['ultimo_acesso'] < 1800:
            g.user = row
            db().execute('UPDATE sessao SET ultimo_acesso=? WHERE token=?', (now,token))
            db().commit()
        else:
            db().execute('DELETE FROM sessao WHERE token=?',(token,))
            db().commit()
            session.clear()
    if request.method == 'POST':
        expected = session.get('csrf','')
        if not expected or not secrets.compare_digest(expected, request.form.get('csrf','')):
            abort(400)

@auth.app_context_processor
def csrf_context():
    if 'csrf' not in session:
        session['csrf'] = secrets.token_urlsafe(32)
    return {'csrf':session['csrf']}

@auth.route('/login',methods=['GET','POST'])
def login():
    error = None
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()[:254]
        password = request.form.get('senha','')
        now = int(time.time())
        attempt = db().execute('SELECT * FROM tentativa WHERE email=?',(email,)).fetchone()
        user = db().execute('SELECT * FROM usuario WHERE email=? AND ativo=1',(email,)).fetchone()
        if attempt and attempt['bloqueado_ate'] > now:
            error = 'Acesso indisponível. Tente novamente mais tarde.'
        elif user and len(password)<=1024 and check_password_hash(user['senha_hash'],password):
            if session.get('token'):
                db().execute('DELETE FROM sessao WHERE token=?',(session['token'],))
            session.clear()
            token = secrets.token_urlsafe(32)
            db().execute('INSERT INTO sessao VALUES (?,?,?)',(token,user['id'],now))
            db().execute('DELETE FROM tentativa WHERE email=?',(email,))
            db().commit()
            session['token']=token
            return redirect(url_for('orders.index'))
        else:
            total = (attempt['total'] if attempt and not attempt['bloqueado_ate'] else 0)+1
            db().execute('INSERT OR REPLACE INTO tentativa VALUES (?,?,?)',(email,total,now+900 if total>=5 else 0))
            db().commit()
            error = 'Credenciais inválidas ou acesso indisponível.'
    return render_template('login.html',error=error)

@auth.post('/logout')
def logout():
    db().execute('DELETE FROM sessao WHERE token=?',(session.get('token'),))
    db().commit()
    session.clear()
    return redirect(url_for('auth.login'))

def require_user():
    if not g.user:
        abort(401)
