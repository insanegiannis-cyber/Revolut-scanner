import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
st.set_page_config(page_title='Revolut Investment Scanner',layout='wide')
st.title('Revolut Investment Scanner')
st.caption('Ανεξάρτητο εργαλείο έρευνας • όχι σύνδεση με Revolut • όχι επενδυτική σύσταση')
assets={'Μετοχές':['AAPL','MSFT','NVDA','AMZN','GOOGL','TSLA'],'ETF':['VWCE.DE','SXR8.DE','EUNL.DE'],'Crypto':['BTC-EUR','ETH-EUR','SOL-EUR','XRP-EUR','ADA-EUR']}
settings={'Βραχυπρόθεσμα':('5d','15m',12,48),'Μεσοπρόθεσμα':('1y','1d',20,50),'Μακροπρόθεσμα':('5y','1wk',20,52)}
@st.cache_data(ttl=300,show_spinner=False)
def fetch(symbol,period,interval):
    return yf.Ticker(symbol).history(period=period,interval=interval,auto_adjust=True)
def analyze(df,fast,slow):
    c=df.Close.dropna(); delta=c.diff(); gain=delta.clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean(); loss=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False,min_periods=14).mean(); rsi=100-100/(1+gain/loss.replace(0,np.nan)); rsi=rsi.mask((loss==0)&(gain>0),100).mask((loss==0)&(gain==0),50)
    a=c.rolling(fast).mean(); b=c.rolling(slow).mean(); macd=c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean(); sig=macd.ewm(span=9,adjust=False).mean()
    if len(c)<slow or pd.isna(rsi.iloc[-1]): raise ValueError('Ανεπαρκή δεδομένα')
    score=25*sum([bool(c.iloc[-1]>b.iloc[-1]),bool(a.iloc[-1]>b.iloc[-1]),bool(macd.iloc[-1]>sig.iloc[-1]),bool(45<=rsi.iloc[-1]<=70)])
    return score,float(rsi.iloc[-1]),c,a,b
cats=st.sidebar.multiselect('Κατηγορίες',list(assets),default=list(assets)); horizons=st.sidebar.multiselect('Ορίζοντες',list(settings),default=list(settings)); extra=st.sidebar.text_input('Επιπλέον σύμβολα Yahoo Finance (με κόμμα)'); capital=st.sidebar.number_input('Εικονικό κεφάλαιο (€)',min_value=1.,value=100.); fee=st.sidebar.number_input('Συνολικό κόστος αγοράς και πώλησης (€)',min_value=0.,value=2.); st.sidebar.caption('Επιβεβαίωσε διαθεσιμότητα, νόμισμα και χρεώσεις στη Revolut.')
if st.button('Σάρωση αγοράς',type='primary'):
    rows=[]; errors=[]; charts={}
    for cat,symbol in [(cat,s) for cat in cats for s in assets[cat]]+ [('Προσαρμοσμένο',s.strip().upper()) for s in extra.split(',') if s.strip()]:
        for h in horizons:
            try:
                p,i,f,l=settings[h]; df=fetch(symbol,p,i)
                if df.empty: raise ValueError('Δεν επιστράφηκαν τιμές')
                score,rsi,c,a,b=analyze(df,f,l); key=f'{symbol} | {h}'; charts[key]=pd.DataFrame({'Τιμή':c,'Γρήγορος ΜΟ':a,'Αργός ΜΟ':b}); rows.append({'Σύμβολο':symbol,'Κατηγορία':cat,'Ορίζοντας':h,'Τιμή (νόμισμα αγοράς)':round(float(c.iloc[-1]),4),'RSI':round(rsi,1),'Score / 100':score,'Τελευταία μπάρα':str(c.index[-1])})
            except Exception as e: errors.append(f'{symbol} / {h}: {e}')
    st.session_state['scan']=(rows,errors,charts)
if 'scan' in st.session_state:
    rows,errors,charts=st.session_state['scan']
    if rows:
        table=pd.DataFrame(rows).sort_values('Score / 100',ascending=False); st.dataframe(table,hide_index=True,use_container_width=True); st.download_button('Εξαγωγή CSV',table.to_csv(index=False).encode('utf-8-sig'),'scan.csv'); choice=st.selectbox('Γράφημα',list(charts)); st.line_chart(charts[choice])
    if errors:
        with st.expander('Μη διαθέσιμα δεδομένα / σφάλματα'): st.write(errors)
    st.caption('Score: τέσσερις ισοβαρείς τεχνικές συνθήκες, όχι πιθανότητα κέρδους. Οι τιμές μπορεί να καθυστερούν. Η μακροπρόθεσμη αξιολόγηση εδώ είναι μόνο τεχνική, όχι θεμελιώδης.')
st.subheader('Προσομοίωση συναλλαγής')
change=st.number_input('Υποθετική μεταβολή τιμής (%)',min_value=-100.,value=5.); result=capital*change/100-fee; st.metric('Υποθετικό καθαρό αποτέλεσμα (€)',f'{result:.2f}'); st.caption('Απλοποιημένο σενάριο χωρίς φόρους, spread ή μετατροπή νομίσματος, εκτός αν τα συμπεριλάβεις στο κόστος.')
