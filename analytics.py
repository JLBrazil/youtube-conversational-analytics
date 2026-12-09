import pandas as pd

def load(source):
    d = pd.read_csv(source)
    d = d.rename(columns={'Report date (Fecha)':'semana','Creator content type':'tipo','Views':'views'})
    d = d[['semana','tipo','views']].copy()
    d['orden'] = pd.to_numeric(d.semana.str.extract(r'Semana (\d+)')[0], errors='raise')
    d['views'] = pd.to_numeric(d.views, errors='raise')
    if d.isna().any().any() or (d.views < 0).any() or (d.views % 1 != 0).any() or d.duplicated(['semana','tipo']).any():
        raise ValueError('Datos inválidos o duplicados')
    return d

def calculate(d,p):
    if set(p) != {'group','tipo','order','limit','metric'} or p['group'] not in ['total','tipo','semana'] or p['tipo'] not in ['Todos', *d.tipo.unique()] or p['order'] not in ['asc','desc','cronologico'] or p['metric'] not in ['views','porcentaje'] or type(p['limit']) != int or not 1 <= p['limit'] <= 100:
        raise ValueError('Plan no permitido')
    if p['order']=='cronologico' and p['group']!='semana': raise ValueError('Orden cronológico requiere semana')
    f=d if p['tipo']=='Todos' else d[d.tipo==p['tipo']]
    g=p['group']
    if g=='total': r=pd.DataFrame({'total':['Total'],'views':[f.views.sum()]})
    else: r=f.groupby(g,as_index=False).views.sum()
    if p['metric']=='porcentaje':
        r['porcentaje']=r.views / f.views.sum()*100 if f.views.sum() else 0.0
    if p['order']=='cronologico':
        r=r.assign(_order=r.semana.str.extract(r'Semana (\d+)')[0].astype(int)).sort_values('_order').drop(columns='_order')
    else: r=r.sort_values(p['metric'],ascending=p['order']=='asc')
    return r.head(p['limit']).reset_index(drop=True)
