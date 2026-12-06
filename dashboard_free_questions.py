
import sqlite3
import os
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from create_database import initialize_database

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'sales.db'
CLOUD_MODE = os.getenv("CLOUD_MODE", "TRUE").lower() == "true"

# Automatically initialize the sample database
if not DB.is_file():
    initialize_database()
st.set_page_config(page_title='Enterprise AI Analytics | Management PoC',page_icon='📊',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>
.block-container {max-width:1250px;padding-top:1.25rem;padding-bottom:2rem}
[data-testid="stSidebar"] {background:#f3f6fa}
[data-testid="stMetric"] {border:1px solid #e0e7f0;border-radius:15px;padding:17px;background:#ffffff;box-shadow:0 2px 10px #13283a08}
[data-testid="stMetricLabel"] {color:#58687a}
.hero {padding:23px 26px;border-radius:18px;background:linear-gradient(110deg,#102a43,#1c4965);color:#fff;margin-bottom:20px}
.hero h1 {color:#fff;margin:0;font-size:2rem;line-height:1.25}
.hero p {color:#d8e8f4;margin:9px 0 0;font-size:0.98rem}
.hero .eyebrow {color:#93d9d0;font-size:0.73rem;font-weight:700;letter-spacing:.14em}
.pill {display:inline-block;padding:5px 10px;border-radius:99px;background:#e8f4ef;color:#146347;font-size:0.79rem;font-weight:600}
.rtl {direction:rtl;text-align:right;font-family:Tahoma,'Segoe UI',sans-serif}
.insight {padding:17px 20px;background:#f0f7f8;border-left:4px solid #208b88;border-radius:10px}
.smallprint {color:#63778b;font-size:.8rem}
</style>''',unsafe_allow_html=True)

TEXT={
'en':{'title':'Enterprise AI Analytics','subtitle':'Ask business questions. Explore trusted data. Get actionable insights.','eyebrow':'MANAGEMENT PROOF OF CONCEPT','mode':'Execution mode','lang':'Interface language','demo':'Safe Demo Mode','live':'Live AI Mode','sales':'Total sales (SAR)','transactions':'Transactions','regions':'Regions','products':'Products','ask':'Ask a business question','choose':'Select a presentation scenario','run':'Run question','aiask':'Ask the local AI','placeholder':'What are total sales by region?','results':'Query results','chart':'Visualization','insight':'Data-grounded insight','sql':'SQL transparency & governance','download':'Download CSV results','notice':'Sample data only · No production connection','waiting':'Choose a question and run it to see the results.','demo_note':'Approved, predefined query; no model-generated SQL.','live_note':'Ollama generates SQL; existing prototype validator and read-only executor check and run it.','empty':'No matching records.','rows':'Rows returned','safe':'Predefined query · read-only SQLite','livepath':'Ollama → prototype SQL validator → read-only SQLite','fail':'The request was rejected or failed','ready':'Ready for management demonstration','limitations':'Prototype only: sample data, no enterprise authentication, SQL Server integration or production-grade security review.','help':'For a reliable presentation, use Safe Demo Mode.','arabic':'Arabic','english':'English'},
'ar':{'title':'مساعد تحليلات الأعمال بالذكاء الاصطناعي','subtitle':'اسأل بلغتك، واستكشف البيانات، واحصل على رؤى قابلة للتنفيذ.','eyebrow':'نموذج إثبات مفهوم للإدارة','mode':'وضع التشغيل','lang':'لغة الواجهة','demo':'وضع العرض الآمن','live':'وضع الذكاء الاصطناعي المباشر','sales':'إجمالي المبيعات (ريال)','transactions':'العمليات','regions':'المناطق','products':'المنتجات','ask':'اسأل سؤالاً عن الأعمال','choose':'اختر سيناريو العرض','run':'تنفيذ السؤال','aiask':'اسأل النموذج المحلي','placeholder':'ما إجمالي المبيعات حسب المنطقة؟','results':'نتائج الاستعلام','chart':'التصور البياني','insight':'رؤية مستندة إلى البيانات','sql':'شفافية SQL والحوكمة','download':'تنزيل النتائج CSV','notice':'بيانات تجريبية فقط · لا يوجد اتصال بالإنتاج','waiting':'اختر سؤالاً ونفّذه لعرض النتائج.','demo_note':'استعلام محدد ومعتمد مسبقاً، وليس SQL منشأً بالنموذج.','live_note':'يولد Ollama الاستعلام، ثم يمر عبر مدقق النموذج الأولي ومنفذ القراءة فقط.','empty':'لا توجد نتائج مطابقة.','rows':'عدد الصفوف','safe':'استعلام محدد مسبقاً · SQLite للقراءة فقط','livepath':'Ollama ← مدقق SQL تجريبي ← SQLite للقراءة فقط','fail':'تم رفض الطلب أو فشل','ready':'جاهز للعرض أمام الإدارة','limitations':'نموذج أولي: بيانات تجريبية، دون مصادقة مؤسسية أو ربط SQL Server أو مراجعة أمنية للإنتاج.','help':'للعرض الموثوق أمام الإدارة، استخدم وضع العرض الآمن.','arabic':'العربية','english':'English'}}
DEMO={
'region':{'en':'Total sales by region','ar':'ما إجمالي المبيعات حسب المنطقة؟','sql':'SELECT region, SUM(amount) AS total_sales FROM sales GROUP BY region ORDER BY total_sales DESC, region ASC'},
'product':{'en':'Total sales by product','ar':'اعرض إجمالي المبيعات حسب المنتج','sql':'SELECT product, SUM(amount) AS total_sales FROM sales GROUP BY product ORDER BY total_sales DESC, product ASC'},
'month':{'en':'Monthly sales trend','ar':'اعرض المبيعات حسب الشهر','sql':"SELECT substr(sale_date,1,7) AS sales_month, SUM(amount) AS total_sales FROM sales GROUP BY substr(sale_date,1,7) ORDER BY sales_month"},
'count':{'en':'Number of sales transactions','ar':'كم عدد عمليات البيع؟','sql':'SELECT COUNT(*) AS transaction_count FROM sales'},
'total':{'en':'Overall sales amount','ar':'ما إجمالي المبيعات؟','sql':'SELECT SUM(amount) AS total_sales FROM sales'}}

def connection():
    if not DB.is_file():
        raise FileNotFoundError('sales.db is missing. Place this file next to sales.db or run create_database.py.')
    c=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
    c.execute('PRAGMA query_only=ON')
    return c

def fixed_query(sql):
    c=connection()
    try: return pd.read_sql_query(sql,c)
    finally: c.close()

def kpis():
    c=connection()
    try: return c.execute('SELECT COALESCE(SUM(amount),0), COUNT(*), COUNT(DISTINCT region), COUNT(DISTINCT product) FROM sales').fetchone()
    finally: c.close()

def live_query(question):
    from safe_sql_agent import generate_sql,validate_sql,execute_sql
    generated=generate_sql(question)
    approved=validate_sql(generated)
    cols,rows,truncated=execute_sql(approved)
    return generated,pd.DataFrame(rows,columns=cols),truncated

def explain(df,lang):
    if df.empty:return TEXT[lang]['empty']
    nums=list(df.select_dtypes(include='number').columns)
    cats=[c for c in df.columns if c not in nums]
    if nums and cats:
        data=df.dropna(subset=[nums[0]])
        if not data.empty:
            peak=data[nums[0]].max()
            names=', '.join(data.loc[data[nums[0]]==peak,cats[0]].astype(str))
            return (f'الأعلى في {nums[0]}: {names} بقيمة {peak:,.2f}.' if lang=='ar' else f'Highest {nums[0].replace("_"," ")}: {names} ({peak:,.2f}).')
    if len(df)==1 and nums:
        return f'{nums[0].replace("_"," ")}: {df.iloc[0][nums[0]]:,.2f}'
    return f'{len(df)} rows returned.' if lang=='en' else f'تم إرجاع {len(df)} صفوف.'

with st.sidebar:
    st.markdown('### ⚙️ PoC Control Center')
    language=st.radio('Language / اللغة',['English','العربية'],horizontal=True)
    lang='ar' if language=='العربية' else 'en'
    t=TEXT[lang]
    available_modes = ['demo'] if CLOUD_MODE else ['demo', 'live']

    mode = st.radio(
        t['mode'],
        available_modes,
        format_func=lambda x: t[x]
    )
    st.divider()
    st.success(t['ready'])
    st.caption(t['demo_note'] if mode=='demo' else t['live_note'])
    st.warning(t['notice'])
if CLOUD_MODE:
        st.caption('Cloud demonstration · Sample data only')
else:
        st.caption('Local demonstration · localhost:8501')

hero_cls='rtl' if lang=='ar' else ''
st.markdown(f'<div class="hero {hero_cls}"><div class="eyebrow">{t["eyebrow"]}</div><h1>{t["title"]}</h1><p>{t["subtitle"]}</p></div>',unsafe_allow_html=True)
try: total,transactions,regions,products=kpis()
except Exception as exc:
    st.error(f'Database unavailable: {exc}')
    st.stop()
cols=st.columns(4)
for col,label,value in zip(cols,[t['sales'],t['transactions'],t['regions'],t['products']],[f'{total:,.0f}',f'{transactions:,}',str(regions),str(products)]):
    col.metric(label,value)
st.write('')
st.subheader('💬 '+t['ask'])
if mode=='demo':
    st.caption(t['demo_note'])
    st.markdown('**' + ('Type your question or select an example' if lang=='en' else 'اكتب سؤالك أو اختر مثالاً') + '**')
    example = st.selectbox(
        t['choose'], ['custom'] + list(DEMO),
        format_func=lambda k: ('— ' + ('Type my own question' if lang=='en' else 'اكتب سؤالي بنفسي') + ' —')
        if k == 'custom' else DEMO[k][lang]
    )
    if example != 'custom' and st.session_state.get('last_demo_example') != (example, lang):
        st.session_state['demo_question_text'] = DEMO[example][lang]
    st.session_state['last_demo_example'] = (example, lang)
    with st.form('demo_question_form'):
        q = st.text_input(
            t['ask'],
            key='demo_question_text',
            placeholder=t['placeholder']
        )
        submitted = st.form_submit_button('▶ ' + t['run'], type='primary', use_container_width=True)
    if submitted:
        # Demo mode is an allowlist of approved business intents, not unrestricted text-to-SQL.
        # Only a recognized question can select a fixed SQL statement.
        import re
        def normalize_question(value):
            value = value.strip().lower()
            value = value.translate(str.maketrans('أإآٱىة', 'اااايه'))
            value = re.sub(r'[\u064b-\u065f\u0670]', '', value)
            value = re.sub(r'[^\w\u0600-\u06ff]+', ' ', value)
            return ' '.join(value.split())

        # Include exact translations and common phrasing variants for the sample dataset.
        aliases = {
            'region': [
                'What are total sales by region?', 'Show total sales by region',
                'Sales by region', 'Total sales per region',
                'ما إجمالي المبيعات حسب المنطقة؟', 'اجمالي المبيعات حسب المنطقة',
                'اعرض المبيعات حسب المنطقة', 'المبيعات حسب المناطق',
                'كم المبيعات لكل منطقة',
            ],
            'product': [
                'Show total sales by product', 'Sales by product',
                'Total sales per product', 'اعرض إجمالي المبيعات حسب المنتج',
                'المبيعات حسب المنتج', 'اجمالي المبيعات لكل منتج',
            ],
            'month': [
                'Monthly sales trend', 'Show monthly sales', 'Sales by month',
                'اعرض المبيعات حسب الشهر', 'المبيعات الشهرية',
                'اجمالي المبيعات حسب الشهر',
            ],
            'count': [
                'Number of sales transactions', 'How many sales transactions are in the database?',
                'Count sales transactions', 'كم عدد عمليات البيع؟',
                'عدد عمليات البيع', 'كم عملية بيع لدينا',
            ],
            'total': [
                'Overall sales amount', 'What is the total sales amount?',
                'What are total sales?', 'Total sales',
                'ما إجمالي المبيعات؟', 'اجمالي المبيعات',
                'كم اجمالي المبيعات',
            ],
        }
        lookup = {}
        for intent, phrases in aliases.items():
            for phrase in phrases + [DEMO[intent]['en'], DEMO[intent]['ar']]:
                lookup[normalize_question(phrase)] = intent
        intent = lookup.get(normalize_question(q))
        if not q.strip():
            st.warning(t['ask'])
        elif intent is None:
            st.session_state.pop('answer', None)
            st.warning(
                'This question is not in the approved demo scenarios. '
                'Try an example or switch to Live AI Mode.'
                if lang == 'en' else
                'هذا السؤال ليس ضمن سيناريوهات العرض المعتمدة. اختر مثالاً أو انتقل إلى وضع الذكاء الاصطناعي المباشر.'
            )
        else:
            try:
                d = DEMO[intent]
                df = fixed_query(d['sql'])
                st.session_state['answer'] = {
                    'mode': mode, 'sql': d['sql'], 'df': df,
                    'question': q, 'truncated': False, 'key': intent
                }
            except Exception as exc:
                st.session_state.pop('answer', None)
                st.error(f'{t["fail"]}: {exc}')
else:
    with st.form('question_form'):
        q=st.text_input(t['aiask'],placeholder=t['placeholder'])
        submitted=st.form_submit_button('✨ '+t['run'],type='primary',use_container_width=True)
    if submitted:
        if not q.strip():st.warning(t['ask'])
        else:
            with st.spinner('Ollama → SQL validation → SQLite...'):
                try:
                    sql,df,truncated=live_query(q.strip())
                    st.session_state['answer']={'mode':mode,'sql':sql,'df':df,'question':q.strip(),'truncated':truncated,'key':None}
                except Exception as exc:
                    st.session_state.pop('answer',None)
                    st.error(f'{t["fail"]}: {type(exc).__name__}: {exc}')
                    st.info(t['help'])
answer=st.session_state.get('answer')
if answer and answer['mode']==mode:
    df=answer['df']
    st.divider()
    st.markdown(f'<div class="smallprint {hero_cls}">{answer["question"]}</div>',unsafe_allow_html=True)
    if df.empty:st.info(t['empty'])
    else:
        numeric=list(df.select_dtypes(include='number').columns)
        categories=[c for c in df.columns if c not in numeric]
        if numeric and categories and len(df)>1:
            st.subheader('📊 '+t['chart'])
            x,y=categories[0],numeric[0]
            if 'month' in x.lower() or 'date' in x.lower():
                fig=px.line(df,x=x,y=y,markers=True,color_discrete_sequence=['#1a7e86'])
            else:
                fig=px.bar(df,x=x,y=y,text_auto=',.0f',color_discrete_sequence=['#1a7e86'])
            fig.update_layout(height=340,margin=dict(l=10,r=10,t=15,b=10),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(family='Segoe UI, Tahoma, sans-serif'),showlegend=False)
            fig.update_yaxes(gridcolor='#e5eaf1')
            st.plotly_chart(fig,use_container_width=True)
        st.subheader('📋 '+t['results'])
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.markdown(f'<div class="insight {hero_cls}"><b>💡 {t["insight"]}</b><p>{explain(df,lang)}</p></div>',unsafe_allow_html=True)
        st.caption(f'{t["rows"]}: {len(df)}')
        if answer['truncated']:st.warning('Result truncated to 100 rows / تم تحديد النتائج بـ 100 صف')
        st.download_button('⬇️ '+t['download'],df.to_csv(index=False).encode('utf-8-sig'),'ai_analytics_results.csv','text/csv')
    with st.expander('🔍 '+t['sql']):
        st.code(answer['sql'],language='sql')
        st.write(t['safe'] if mode=='demo' else t['livepath'])
        st.caption(t['limitations'])
else:st.info(t['waiting'])
st.divider()
st.caption('🛡️ '+t['limitations'])
