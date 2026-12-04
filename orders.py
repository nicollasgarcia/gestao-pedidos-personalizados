from flask import Blueprint, request, g, redirect, url_for, render_template, abort, flash
from datetime import datetime
import sqlite3
from db import db
from auth import require_user
from rules import complete, releasable, urgent

orders = Blueprint('orders', __name__)

def order_or_404(id):
    row = db().execute('SELECT * FROM pedido WHERE id=?',(id,)).fetchone()
    if not row: abort(404)
    return row

def items(id):
    return db().execute('SELECT * FROM personalizacao WHERE pedido_id=?',(id,)).fetchall()

@orders.before_request
def protect():
    require_user()

@orders.get('/')
def index():
    status=request.args.get('status','')
    q=request.args.get('q','')[:150]
    deadline=request.args.get('prazo','')
    page=request.args.get('page',1,type=int)
    page=max(1,min(page,100000))
    sql="SELECT * FROM pedido WHERE codigo LIKE ?"
    args=['%'+q+'%']
    if status in ('pendente','validado','liberado','cancelado'):
        sql+=' AND status=?'; args.append(status)
    if deadline:
        try: datetime.fromisoformat(deadline)
        except ValueError: abort(400)
        sql+=' AND prazo<=?'; args.append(deadline+'T23:59')
    rows=db().execute(sql+' ORDER BY prazo LIMIT 51 OFFSET ?',(*args,(page-1)*50)).fetchall()
    return render_template('index.html',rows=rows[:50],more=len(rows)>50,page=page,urgent=urgent)

@orders.post('/pedidos')
def create():
    fields=[request.form.get(k,'').strip() for k in ('codigo','marketplace','loja','sku','quantidade','prazo')]
    try:
        if not all(fields) or any(len(v)>150 for v in fields): raise ValueError()
        qty=int(fields[4])
        if not 0<qty<=100000: raise ValueError()
        datetime.strptime(fields[5],'%Y-%m-%dT%H:%M')
        db().execute('INSERT INTO pedido(codigo,marketplace,loja,sku,quantidade,prazo,usuario_id) VALUES (?,?,?,?,?,?,?)',(*fields,g.user['id']))
        db().commit()
        flash('Pedido cadastrado.')
    except (ValueError,sqlite3.IntegrityError):
        db().rollback(); flash('Dados inválidos ou pedido duplicado.')
    return redirect(url_for('orders.index'))

@orders.route('/pedidos/<int:id>',methods=['GET','POST'])
def edit(id):
    order=order_or_404(id)
    if request.method=='POST':
        if order['status'] in ('liberado','cancelado'): abort(409)
        values=[request.form.get(k,'').strip() for k in ('tipo','texto','arquivo','local','observacoes')]
        if values[0] not in ('nome','frase','logo','misto') or any(len(v)>500 for v in values): abort(400)
        item_id=request.form.get('item_id',type=int)
        if item_id:
            cursor=db().execute('UPDATE personalizacao SET tipo=?,texto=?,arquivo=?,local=?,observacoes=?,validado=0,validador_id=NULL,data_validacao=NULL WHERE id=? AND pedido_id=?',(*values,item_id,id))
            if not cursor.rowcount: abort(404)
        else:
            db().execute('INSERT INTO personalizacao(tipo,texto,arquivo,local,observacoes,pedido_id) VALUES (?,?,?,?,?,?)',(*values,id))
        db().execute("UPDATE pedido SET status='pendente' WHERE id=?",(id,))
        db().commit(); flash('Informações salvas. Confira antes de validar.')
        return redirect(url_for('orders.edit',id=id))
    return render_template('edit.html',order=order,items=items(id))

@orders.post('/pedidos/<int:id>/validar')
def validate(id):
    order=order_or_404(id)
    if order['status'] in ('liberado','cancelado'): abort(409)
    records=items(id)
    if not records or not all(complete(p) for p in records):
        flash('Preencha os campos obrigatórios de todas as personalizações.')
        return redirect(url_for('orders.edit',id=id))
    db().execute('UPDATE personalizacao SET validado=1,validador_id=?,data_validacao=CURRENT_TIMESTAMP WHERE pedido_id=?',(g.user['id'],id))
    db().execute("UPDATE pedido SET status='validado' WHERE id=?",(id,))
    db().commit()
    return redirect(url_for('orders.result',id=id))

@orders.get('/pedidos/<int:id>/resultado')
def result(id):
    order=order_or_404(id)
    records=items(id)
    return render_template('result.html',order=order,items=records,allowed=order['status']=='validado' and releasable(records))

@orders.post('/pedidos/<int:id>/liberar')
def release(id):
    db().execute('BEGIN IMMEDIATE')
    order=order_or_404(id)
    if order['status']!='validado' or not releasable(items(id)):
        db().rollback(); flash('Liberação bloqueada: confira as personalizações.')
    else:
        db().execute("UPDATE pedido SET status='liberado' WHERE id=?",(id,))
        db().commit(); flash('Pedido liberado para produção.')
    return redirect(url_for('orders.result',id=id))
