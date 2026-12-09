import streamlit as st
import plotly.express as px
from analytics import load, calculate

st.set_page_config(page_title='YouTube | Conversational Analytics',layout='wide')
st.title('YouTube | Analítica conversacional')
st.caption('UNIR MERITIA · Caso 2 · Datos exportados, no sincronizados con Looker Studio.')
upload=st.file_uploader('Sube tu CSV exportado de Views dynamics',type='csv')
if upload is None:
    st.info('Carga el CSV para empezar. No se incluyen datos de terceros en el repositorio.')
    st.stop()
import hashlib
fingerprint=hashlib.sha256(upload.getvalue()).hexdigest()
if st.session_state.get('fingerprint')!=fingerprint:
    st.session_state.update(fingerprint=fingerprint,history=[],previous=None)
try: d=load(upload)
except Exception:
    st.error('CSV incompatible. Usa la exportación sin formato del gráfico Views dynamics.'); st.stop()
st.metric('Visualizaciones en el archivo',f'{d.views.sum():,}'.replace(',','.'))
st.caption('Comprueba si la última semana está incompleta. Los porcentajes se calculan sobre el total filtrado.')
mode=st.radio('Modo',['Demostración sin API','Gemini API'],horizontal=True)
if st.button('Limpiar conversación'): st.session_state.update(history=[],previous=None)
examples={'Total de visualizaciones':('total','views','desc',100),'Visualizaciones por tipo':('tipo','views','desc',100),'Porcentaje por tipo':('tipo','porcentaje','desc',100),'Evolución semanal':('semana','views','cronologico',100)}
if mode=='Demostración sin API':
    st.caption('Consultas predefinidas, sin inteligencia artificial.')
    q=st.selectbox('Consulta',list(examples)); submit=st.button('Consultar')
    if submit:
        g,m,o,l=examples[q]; p={'group':g,'metric':m,'order':o,'limit':l,'tipo':'Todos'}
else:
    st.warning('No introduzcas claves ni información sensible dentro del informe incrustado. Abre la aplicación directamente para usar Gemini. Se envían la pregunta y el esquema a Google.')
    key=st.text_input('Tu propia clave API',type='password'); model=st.text_input('ID del modelo habilitado',value='gemini-4-hydrogen')
    q=st.chat_input('Pregunta a tus datos'); submit=bool(q and key and model)
    if q and not submit: st.warning('Introduce una clave y modelo.')
    if submit:
        etapa = 'Importación del SDK de Gemini'
        try:
            from ai_agent import plan
            etapa = 'Solicitud a Gemini y lectura del JSON'
            p=plan(key,model,q,st.session_state.previous,list(d.tipo.unique()))
        except Exception as e:
            st.error('No se completó la consulta: '+type(e).__name__)
            st.write('Etapa: '+etapa)
            actual=e
            vistos=set()
            for _ in range(5):
                if actual is None or id(actual) in vistos: break
                vistos.add(id(actual))
                codigo=getattr(actual,'code',None) or getattr(actual,'status_code',None)
                respuesta=getattr(actual,'response',None)
                if codigo is None and respuesta is not None:
                    codigo=getattr(respuesta,'status_code',None)
                if isinstance(codigo,int) and 100 <= codigo <= 599:
                    st.write(f'HTTP: {codigo}')
                st.write('Tipo de excepción: '+type(actual).__name__)
                mensaje=str(actual).lower()
                for patron,etiqueta in [
                    ('event loop','Problema de bucle de eventos'),
                    ('api key','Referencia a credencial API'),
                    ('quota','Referencia a cuota'),
                    ('timeout','Tiempo de espera agotado'),
                    ('unavailable','Servicio no disponible'),
                    ('closed','Recurso cerrado'),
                    ('json','Referencia al formato JSON'),
                    ('no module named','Dependencia ausente')]:
                    if patron in mensaje: st.write('Indicio: '+etiqueta)
                actual=actual.__cause__ or actual.__context__
            st.caption('Diagnóstico sin mensajes originales, claves ni trazas completas.')
            submit=False
if submit:
    try:
        if 'error' in p: st.warning('Consulta fuera del alcance de los datos disponibles.')
        else:
            r=calculate(d,p); st.session_state.history.append((q,p,r,mode)); st.session_state.previous=p
    except Exception: st.error('Plan inválido; no se ejecutó.')
for q,p,r,origin in st.session_state.history:
    with st.chat_message('user'): st.write(q)
    with st.chat_message('assistant'):
        st.caption(origin+' · cálculo local'); st.dataframe(r,hide_index=True)
        if p['group']!='total':
            fig=px.line(r,x=p['group'],y=p['metric'],markers=True) if p['order']=='cronologico' else px.bar(r,x=p['group'],y=p['metric']); st.plotly_chart(fig,use_container_width=True)
        with st.expander('Plan verificable'): st.json(p)
