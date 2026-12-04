from datetime import datetime
from zoneinfo import ZoneInfo

def complete(p):
    return bool(p['local'].strip() and (
        (p['tipo'] in ('nome','frase') and p['texto'].strip()) or
        (p['tipo']=='logo' and p['arquivo'].strip()) or
        (p['tipo']=='misto' and p['texto'].strip() and p['arquivo'].strip())
    ))

def releasable(items):
    return bool(items) and all(complete(p) and p['validado'] for p in items)

def urgent(prazo):
    return (datetime.fromisoformat(prazo) - datetime.now(ZoneInfo('America/Sao_Paulo')).replace(tzinfo=None)).total_seconds() <= 86400
