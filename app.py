import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
st.set_page_config(page_title='Investment Scanner V3',layout='centered')
st.title('Investment Scanner V3.0')
st.caption('Ανεξάρτητη έρευνα • όχι σύνδεση με Revolut • όχι σύσταση αγοράς')
ASSETS={'Μετοχές':'AAPL MSFT NVDA AMZN GOOGL TSLA META AMD KO JPM','ETF':'VWCE.DE SXR8.DE EUNL.DE VUSA.L','Crypto':'BTC-EUR ETH-EUR SOL-EUR XRP-EUR ADA-EUR DOGE-EUR LINK-EUR AVAX-EUR'}
H={'Βραχυπρόθεσμα':('1mo','1h',12,48,24),'Μεσοπρόθεσμα':('2y','1d',20,50,20),'Μακροπρόθεσμα':('5y','1wk',20,52,12)}
@st.cache_data(ttl=600,show_spinner=False)
def fetch(s,p,i):
    t=yf.Ticker(s); d=t.history(period=p,interval=i,auto_adjust=True); return d
@st.cache_data(ttl=3600,show_spinner=False)
def info(s):
    return yf.Ticker(s).info
@st.cache_data(ttl=900,show_spinner=False)
def news(s):
    return yf.Ticker(s).news

def indicators(d,f,l):
    c=d.Close; delta=c.diff(); g=delta.clip(lower=0).ewm(alpha=1/14,adjust=False,min_periods=14).mean(); loss=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False,min_periods=14).mean(); r=(100-100/(1+g/loss.replace(0,np.nan))).mask((loss==0)&(g>0),100).mask((loss==0)&(g==0),50)
    a=c.rolling(f).mean(); b=c.rolling(l).mean(); m=c.ewm(span=12,adjust=False).mean()-c.ewm(span=26,adjust=False).mean(); sig=m.ewm(span=9,adjust=False).mean(); atr=pd.concat([d.High-d.Low,(d.High-c.shift()).abs(),(d.Low-c.shift()).abs()],axis=1).max(axis=1).rolling(14).mean(); v=d.Volume/d.Volume.rolling(20).mean().replace(0,np.nan)
    score=(50+15*np.tanh((c/b-1)*12)+12*np.tanh((a/b-1)*20)+10*np.tanh((m-sig)/atr.replace(0,np.nan)*3)+8*(1-(r-55).abs()/45).clip(0,1)-8*(r>75)-8*(r<30)+5*np.tanh(v.fillna(1)-1)).clip(0,100)
    return pd.DataFrame({'Τιμή':c,'ΜΟ γρήγορος':a,'ΜΟ αργός':b,'RSI':r,'ATR':atr,'Όγκος':v,'Score':score,'MACD':m-sig}).dropna(subset=['Score','ATR','RSI'])

def currency(s,cat):
    if cat=='Crypto' or s.endswith('.DE'): return 'EUR'
    if s.endswith('.L'): return 'GBp/GBP (έλεγχος)'
    if cat=='Μετοχές' and '.' not in s: return 'USD'
    return 'νόμισμα πηγής'

NAMES=dict(zip('AAPL MSFT NVDA AMZN GOOGL TSLA META AMD KO JPM VWCE.DE SXR8.DE EUNL.DE VUSA.L BTC-EUR ETH-EUR SOL-EUR XRP-EUR ADA-EUR DOGE-EUR LINK-EUR AVAX-EUR'.split(), ['Apple','Microsoft','Nvidia','Amazon','Alphabet','Tesla','Meta','AMD','Coca-Cola','JPMorgan','Vanguard FTSE All-World','iShares Core S&P 500','iShares Core MSCI World','Vanguard S&P 500','Bitcoin','Ethereum','Solana','XRP','Cardano','Dogecoin','Chainlink','Avalanche']))
def signal(r):
    if r['score']>=75 and r['trend'] and r['macd'] and 45<=r['rsi']<=70 and r['risk']<=5 and np.isfinite(r['volume']) and r['volume']>=0.8:
        return '🟢 Αξίζει εξέταση'
    if r['score']<45 or r['risk']>8 or r['rsi']>80:
        return '🔴 Αυξημένη προσοχή'
    return '🟡 Αναμονή'

def closed(d,i):
    if d.empty: return d
    # Conservatively omit latest bar, even if already closed.
    return d.iloc[:-1]

cats=st.multiselect('Κατηγορία',list(ASSETS),default=list(ASSETS)); hs=st.multiselect('Ορίζοντας',list(H),default=list(H)); extra=st.text_input('Επιπλέον σύμβολα Yahoo (με κόμμα)'); capital=st.number_input('Κεφάλαιο δοκιμής (€)',min_value=1.,value=100.); cost=st.number_input('Συνολικό κόστος συναλλαγής (%)',min_value=0.,max_value=20.,value=2.)
if st.button('Σάρωση αγοράς',type='primary'):
    rows=[]; errors=[]; charts={}; universe=[(cat,s) for cat in cats for s in ASSETS[cat].split()]+[('Άλλο',s.strip().upper()) for s in extra.split(',') if s.strip()][:10]; progress=st.progress(0); total=max(1,len(universe)*len(hs)); n=0
    for cat,s in universe:
        for h in hs:
            try:
                p,i,f,l,k=H[h]; d=closed(fetch(s,p,i),i); z=indicators(d,f,l); x=z.iloc[-1]; price=float(x['Τιμή']); atr=float(x.ATR); risk=atr/price*100; key=s+' | '+h; charts[key]=z; rows.append(dict(symbol=s,cat=cat,h=h,price=price,score=float(x.Score),rsi=float(x.RSI),risk=risk,atr=atr,trend=price>x['ΜΟ αργός'],macd=x.MACD>0,volume=float(x['Όγκος']),date=str(z.index[-1]),currency=currency(s,cat),key=key))
            except Exception as e: errors.append(f'{s} / {h}: {e}')
            n+=1; progress.progress(n/total)
    progress.empty(); st.session_state.scan=(rows,charts,errors)
if 'scan' in st.session_state:
    rows,charts,errors=st.session_state.scan
    st.caption('Τιμές πιθανώς καθυστερημένες. Η τελευταία μπάρα μπορεί να μην έχει κλείσει. Score = τεχνική ένδειξη, όχι πιθανότητα κέρδους.')
    catfilter=st.selectbox('Εμφάνιση κατηγορίας',['Όλες']+list(ASSETS)+['Άλλο']); hf=st.selectbox('Εμφάνιση ορίζοντα',['Όλοι']+list(H)); maxprice=st.number_input('Μέγιστη τιμή crypto σε EUR (0 = χωρίς όριο)',min_value=0.,value=0.); filtered=[r for r in rows if (catfilter=='Όλες' or r['cat']==catfilter) and (hf=='Όλοι' or r['h']==hf) and (not maxprice or r['cat']!='Crypto' or r['price']<=maxprice)]
    st.subheader('Επενδύσεις προς εξέταση')
    st.caption('Κανόνας έρευνας: Score ≥75, θετική τάση και MACD, RSI 45–70, ATR ≤5% ανά μπάρα και σχετικός όγκος ≥0,8. Τα όρια είναι δοκιμαστικά, όχι επικυρωμένα. Η τελευταία μπάρα παραλείπεται συντηρητικά.')
    positives=[r for r in filtered if signal(r).startswith('🟢')]
    if not positives: st.info('Δεν βρέθηκε θετική ένδειξη με τα επιλεγμένα φίλτρα. Δεν χρειάζεται να κάνεις συναλλαγή.')
    only=st.checkbox('Μόνο θετικές ενδείξεις',value=True)
    if only: filtered=positives
    st.caption('Η διαθεσιμότητα στη Revolut δεν έχει επιβεβαιωθεί. Η βαθμολογία δεν είναι πιθανότητα κέρδους.')
    for r in sorted(filtered,key=lambda r:r['score'],reverse=True)[:10]:
        with st.container(border=True):
            st.markdown(f"**{NAMES.get(r['symbol'],r['symbol'])} ({r['symbol']}) · {r['cat']}**"); st.subheader(signal(r)); st.caption(r['h']+' · '+r['date']); a,b=st.columns(2); a.metric('Score',f"{r['score']:.0f}/100"); b.metric('Τιμή',f"{r['price']:.5g} {r['currency']}"); st.progress(int(r['score'])); st.write(f"RSI {r['rsi']:.1f} · ATR/τιμή {r['risk']:.2f}% ανά μπάρα"); st.write(('Πάνω' if r['trend'] else 'Κάτω')+' από αργό ΜΟ · MACD '+('θετικός' if r['macd'] else 'αρνητικός')); st.caption('Σχετικός όγκος: '+(f"{r['volume']:.2f}×" if np.isfinite(r['volume']) else 'μη διαθέσιμος'))
            if r['h']=='Μακροπρόθεσμα': st.warning('Απαιτείται και θεμελιώδης έλεγχος πριν από μακροπρόθεσμη απόφαση.')
            with st.expander('Ενδεικτικά επίπεδα και κίνδυνος'):
                st.write(f"Τιμή αναφοράς {r['price']:.5g} · Stop {max(0,r['price']-2*r['atr']):.5g} · Στόχος {r['price']+3*r['atr']:.5g}"); st.caption('Υποθετικά επίπεδα 2/3 ATR, όχι προβλέψεις. Stop δεν εγγυάται εκτέλεση. Η μεταβλητότητα δεν συγκρίνεται άμεσα μεταξύ διαφορετικών χρονικών μπαρών.')
    if rows:
        st.download_button('Εξαγωγή CSV',pd.DataFrame(rows).to_csv(index=False).encode('utf-8-sig'),'scan.csv'); choice=st.selectbox('Αναλυτική επένδυση',list(charts)); r=next(x for x in rows if x['key']==choice); z=charts[choice]; st.line_chart(z[['Τιμή','ΜΟ γρήγορος','ΜΟ αργός']]); st.subheader('Θεμελιώδη στοιχεία / ειδήσεις')
        if st.button('Φόρτωση στοιχείων και ειδήσεων'):
            try:
                d=info(r['symbol']); st.write({k:d.get(k) for k in ['marketCap','currency','trailingPE','forwardPE','priceToBook','expenseRatio'] if d.get(k) is not None}); st.caption('Χαμηλή τιμή ή P/E δεν σημαίνει υποτίμηση. Τα στοιχεία μπορεί να λείπουν.')
            except Exception as e: st.warning(str(e))
            try:
                for item in news(r['symbol'])[:6]:
                    q=item.get('content',item); st.write(q.get('title','Χωρίς τίτλο')); u=(q.get('canonicalUrl') or {}).get('url') or q.get('link'); st.caption(str(q.get('pubDate',''))); 
                    if u: st.markdown(f'[Πηγή]({u})')
            except Exception as e: st.warning(str(e))
        st.subheader('Ιστορική δοκιμή')
        threshold=st.slider('Ελάχιστο Score',50,95,70); k=H[r['h']][-1]; c=z['Τιμή']; trades=[]; j=0
        while j+k+1<len(z):
            if z.Score.iloc[j]>=threshold:
                # Signal at close, entry next bar open, exit after fixed holding period.
                p,i,f,l,_=H[r['h']]; raw=fetch(r['symbol'],p,i); entry=float(raw.Open.reindex(z.index).iloc[j+1]); exit=float(c.iloc[j+k]);
                if entry>0 and np.isfinite(entry): trades.append(exit/entry-1-cost/100)
                j+=k+1
            else: j+=1
        if trades:
            st.write(f'Συναλλαγές: {len(trades)} · Θετικές: {np.mean(np.array(trades)>0):.0%} · Μέση καθαρή απόδοση: {np.mean(trades):.2%}'); st.line_chart(pd.Series(np.cumprod(1+np.array(trades))*capital,name='Υποθετικό κεφάλαιο'))
        else: st.info('Δεν υπάρχουν αρκετά ιστορικά σήματα.')
        st.caption('Μη επικαλυπτόμενες συναλλαγές, είσοδος επόμενης μπάρας, σταθερή διάρκεια, ενδεικτικά κόστη. Όχι ανεξάρτητη επικύρωση ή πρόβλεψη.')
        st.subheader('Εικονικό χαρτοφυλάκιο')
        if 'positions' not in st.session_state: st.session_state.positions=[]
        pos=st.session_state.positions; remaining=capital-sum(t['amount'] for t in pos); st.write(f'Διαθέσιμο εικονικό κεφάλαιο: {remaining:.2f} €'); amount=st.number_input('Ποσό εικονικής αγοράς (€)',min_value=1.,value=10.)
        if st.button('Καταγραφή εικονικής αγοράς',disabled=amount>remaining): pos.append(dict(symbol=r['symbol'],key=choice,amount=amount,entry=r['price'],date=r['date'])); st.rerun()
        for t in pos:
            current=next((x['price'] for x in rows if x['key']==t['key']),None); pnl=t['amount']*(current/t['entry']-1-cost/100) if current is not None else None; st.write(f"{t['symbol']} · {t['amount']:.2f} € · "+(f'Υποθετικό P/L {pnl:.2f} €' if pnl is not None else 'Χωρίς νέα τιμή'))
        if pos: st.download_button('Αποθήκευση εικονικών αγορών CSV',pd.DataFrame(pos).to_csv(index=False),'paper.csv')
        if st.button('Μηδενισμός εικονικού χαρτοφυλακίου'): st.session_state.positions=[]; st.rerun()
        st.caption('Μόνο στην τρέχουσα συνεδρία, χωρίς μόνιμη αποθήκευση ή πραγματικές εντολές. Η απόδοση σε ευρώ είναι προσεγγιστική χωρίς μεταβολές FX.')
    if errors:
        with st.expander('Σφάλματα δεδομένων'): st.write(errors)
st.caption('Επιβεβαίωσε διαθεσιμότητα τίτλων, νόμισμα, τιμή και χρεώσεις στη Revolut. Δεν υπάρχει επίσημη διασύνδεση.')
