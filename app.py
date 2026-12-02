import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from revolut import availability, availability_catalog, cost_estimate, market_session
from scanner_alerts import fetch as fetch_with_currency, indicators as scanner_indicators
from scanner_alerts import closed as scanner_closed, live_session_price, timing

st.set_page_config(page_title='Investment Scanner V9.2',layout='centered')
st.title('Investment Scanner V9.2')
st.caption('Ανεξάρτητη έρευνα • όχι σύνδεση με Revolut • όχι σύσταση αγοράς')
ASSETS={'Μετοχές': 'AAPL MSFT NVDA AMZN GOOGL TSLA META AMD KO JPM AVGO ORCL CRM ADBE NFLX INTC QCOM TXN MU ARM ASML TSM IBM CSCO NOW PLTR UBER SHOP SPOT SNOW PANW CRWD NET DDOG MDB TEAM ZS FTNT WDAY SAP DELL HPQ HPE SMCI AMAT LRCX KLAC ADI MRVL NXPI ON MCHP WMT COST TGT HD LOW MCD SBUX NKE DIS CMCSA PEP PG CL KMB MDLZ GIS K DPZ YUM CMG EL UL JNJ PFE MRK ABBV LLY UNH CVS ABT TMO DHR BMY AMGN GILD VRTX REGN ISRG MDT SYK BSX BAC WFC C GS MS BLK SCHW V MA AXP PYPL COF USB PNC BRK-B XOM CVX COP SLB OXY EOG MPC VLO CAT DE GE HON RTX LMT NOC BA UPS FDX UNP CSX NSC GM F RIVN LCID SOFI HOOD RKLB ASTS IONQ RGTI HIMS DUOL ROKU SNAP PINS ETSY AFRM UPST CELH CAVA ELF', 'ETF': 'VWCE.DE SXR8.DE EUNL.DE VUSA.L VUAA.DE IUSQ.DE SPYI.DE IS3N.DE EIMI.L IWDA.L SWDA.L CSPX.L VWRL.L VWRL.AS VUSA.AS VUAA.L VHVE.L VFEA.L IEMA.L IUSN.DE ZPRV.DE ZPRX.DE IQQH.DE IQQQ.DE EXSA.DE EXS1.DE EUNK.DE MEUD.PA CNDX.L SXRV.DE IUIT.L IUIT.DE XDWT.DE XDWD.DE XMME.DE XESC.DE XG7S.DE EUNA.DE AGGH.L VAGF.DE VAGE.L IBGS.L IBTS.L IBCI.DE IUS3.DE IQQ0.DE IQQ6.DE IQQE.DE IQQP.DE ISPA.DE FUSD.L FUSI.DE', 'Crypto': 'BTC-EUR ETH-EUR SOL-EUR XRP-EUR ADA-EUR DOGE-EUR LINK-EUR AVAX-EUR BNB-EUR DOT-EUR LTC-EUR BCH-EUR XLM-EUR HBAR-EUR TRX-EUR TON-EUR SUI-EUR APT-EUR NEAR-EUR ATOM-EUR ALGO-EUR FIL-EUR ICP-EUR ETC-EUR UNI-EUR AAVE-EUR MKR-EUR LDO-EUR ARB-EUR OP-EUR POL-EUR INJ-EUR SEI-EUR TIA-EUR RUNE-EUR STX-EUR IMX-EUR GRT-EUR FET-EUR RENDER-EUR THETA-EUR VET-EUR EGLD-EUR FLOW-EUR XTZ-EUR EOS-EUR KAVA-EUR MINA-EUR ZEC-EUR DASH-EUR XMR-EUR KSM-EUR COMP-EUR SNX-EUR CRV-EUR SUSHI-EUR YFI-EUR 1INCH-EUR BAT-EUR ZRX-EUR ENJ-EUR CHZ-EUR MANA-EUR SAND-EUR AXS-EUR GALA-EUR APE-EUR PEPE-EUR SHIB-EUR BONK-EUR FLOKI-EUR WIF-EUR BOME-EUR JUP-EUR PYTH-EUR JTO-EUR ORDI-EUR SATS-EUR WLD-EUR STRK-EUR ZK-EUR ZRO-EUR ENA-EUR ONDO-EUR PENDLE-EUR ETHFI-EUR EIGEN-EUR WOO-EUR DYDX-EUR GMX-EUR CAKE-EUR RPL-EUR LPT-EUR AUDIO-EUR ANKR-EUR SKL-EUR COTI-EUR BAND-EUR API3-EUR UMA-EUR OCEAN-EUR NMR-EUR BAL-EUR LRC-EUR ENS-EUR MASK-EUR ACH-EUR AMP-EUR STORJ-EUR GLM-EUR SFP-EUR C98-EUR MAGIC-EUR RARE-EUR BLUR-EUR LOOKS-EUR ILV-EUR YGG-EUR RON-EUR PIXEL-EUR PORTAL-EUR BIGTIME-EUR PRIME-EUR BEAM-EUR SUPER-EUR ASTR-EUR ROSE-EUR CKB-EUR ONE-EUR ZIL-EUR IOTA-EUR QTUM-EUR NEO-EUR GAS-EUR ICX-EUR WAVES-EUR AR-EUR KDA-EUR RVN-EUR ERG-EUR HNT-EUR MOBILE-EUR AKT-EUR DYM-EUR SAGA-EUR ALT-EUR MANTA-EUR METIS-EUR CFX-EUR CORE-EUR AXL-EUR WAXP-EUR', 'Εμπορεύματα': 'IGLN.L SGLN.L 4GLD.DE SGLD.L PHAU.L PHAG.L SSLN.L CRUD.L NGAS.L AIGC.L'}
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
limit=st.selectbox('Μέγεθος σάρωσης ανά κατηγορία',[15,30,60,200],index=0,format_func=lambda x: 'Όλοι οι τίτλοι (αργή σάρωση)' if x==200 else str(x))
page=st.number_input('Παρτίδα τίτλων (1 = πρώτη)',min_value=1,value=1)
st.caption('Διαθέσιμος κατάλογος: '+str(sum(len(v.split()) for v in ASSETS.values()))+' σύμβολα. Ενδεικτικός κατάλογος Yahoo, όχι επιβεβαιωμένος κατάλογος Revolut. Μεγάλες σαρώσεις μπορεί να περιοριστούν από την πηγή.')
if st.button('Σάρωση αγοράς',type='primary'):
    rows=[]; errors=[]; charts={}; universe=[(cat,s) for cat in cats for s in ASSETS[cat].split()[(page-1)*limit:page*limit]]+[('Άλλο',s.strip().upper()) for s in extra.split(',') if s.strip()][:10]; progress=st.progress(0); total=max(1,len(universe)*len(hs)); n=0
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
    st.write(f'Επιτυχείς αναλύσεις: {len(rows)} · Αποτυχίες: {len(errors)} · Θετικές στο φίλτρο: {len(positives)}')
    only=st.checkbox('Μόνο θετικές ενδείξεις',value=False)
    if only: filtered=positives
    catalog = availability_catalog()
    group=st.selectbox('Ομαδοποίηση αποτελεσμάτων',['Ανά κατηγορία και ορίζοντα','Συνολική κατάταξη'])
    top=st.slider('Μέγιστες κάρτες ανά ομάδα',1,10,3)
    ranked=sorted(filtered,key=lambda r:r['score'],reverse=True)
    if group=='Ανά κατηγορία και ορίζοντα':
        ranked=[r for c in list(ASSETS)+['Άλλο'] for h in H for r in [x for x in ranked if x['cat']==c and x['h']==h][:top]]
    else: ranked=ranked[:top]
    for r in ranked:
        with st.container(border=True):
            st.markdown(f"**{NAMES.get(r['symbol'],r['symbol'])} ({r['symbol']}) · {r['cat']}**"); st.subheader(signal(r)); st.caption('Έλεγχος: '+('θετική τάση' if r['trend'] else 'αρνητική τάση')+' · '+('θετικός MACD' if r['macd'] else 'αρνητικός MACD')+' · '+('RSI εντός ορίων' if 45<=r['rsi']<=70 else 'RSI εκτός ορίων')+' · '+('επαρκής σχετικός όγκος' if r['volume']>=0.8 else 'χαμηλός ή άγνωστος όγκος'));  st.caption(r['h']+' · '+r['date']); a,b=st.columns(2); a.metric('Score',f"{r['score']:.0f}/100"); b.metric('Τιμή',f"{r['price']:.5g} {r['currency']}"); st.progress(int(r['score'])); st.write(f"RSI {r['rsi']:.1f} · ATR/τιμή {r['risk']:.2f}% ανά μπάρα"); st.write(('Πάνω' if r['trend'] else 'Κάτω')+' από αργό ΜΟ · MACD '+('θετικός' if r['macd'] else 'αρνητικός')); st.caption('Σχετικός όγκος: '+(f"{r['volume']:.2f}×" if np.isfinite(r['volume']) else 'μη διαθέσιμος'))
            market, _, _ = market_session(r['cat'], r['symbol'], pd.Timestamp.now(tz='UTC'))
            st.caption(f"Αγορά: {market} · Revolut: {availability(r['symbol'], catalog)}")
            if r['h']=='Μακροπρόθεσμα': st.warning('Απαιτείται και θεμελιώδης έλεγχος πριν από μακροπρόθεσμη απόφαση.')
            with st.expander('Ενδεικτικά επίπεδα και κίνδυνος'):
                st.write(f"Τιμή αναφοράς {r['price']:.5g} · Stop {max(0,r['price']-2*r['atr']):.5g} · Στόχος {r['price']+3*r['atr']:.5g}"); st.caption('Υποθετικά επίπεδα 2/3 ATR, όχι προβλέψεις. Stop δεν εγγυάται εκτέλεση. Η μεταβλητότητα δεν συγκρίνεται άμεσα μεταξύ διαφορετικών χρονικών μπαρών.')
    if errors:
        with st.expander('Αποτυχίες λήψης / μη διαθέσιμα σύμβολα'):
            st.write(errors)
    if rows:
        st.download_button('Εξαγωγή CSV',pd.DataFrame(rows).to_csv(index=False).encode('utf-8-sig'),'scan.csv'); choice=st.selectbox('Αναλυτική επένδυση',list(charts)); r=next(x for x in rows if x['key']==choice); z=charts[choice]; st.line_chart(z[['Τιμή','ΜΟ γρήγορος','ΜΟ αργός']])
        st.subheader('Revolut Standard')
        st.write(availability(r['symbol'], catalog))
        order_amount = st.number_input('Αξία εντολής πριν από την προμήθεια (€)', min_value=1.0, value=100.0)
        st.write(cost_estimate(r['cat'], order_amount))
        if r['h'] != 'Μακροπρόθεσμα' and st.button('Επανέλεγχος σήματος με νέα δεδομένα'):
            now = pd.Timestamp.now(tz='UTC')
            market, opened, opening = market_session(r['cat'], r['symbol'], now)
            if not opened:
                st.info(f'{market} · αναμονή συνεδρίας.')
            else:
                period, interval, fast, slow, _ = H[r['h']]
                raw, unit, source = fetch_with_currency(r['symbol'], r['cat'], period, interval)
                fresh = scanner_indicators(scanner_closed(raw, interval), fast, slow) if raw is not None else pd.DataFrame()
                if len(fresh) < 21 or not np.isfinite(fresh.iloc[-1].ATR) or fresh.iloc[-1].ATR <= 0:
                    st.info('Αναμονή επαρκών δεδομένων.')
                else:
                    last = fresh.iloc[-1]
                    price = float(last['Τιμή'])
                    if opening is None:
                        current = price
                    elif interval == '1h':
                        current = live_session_price(raw, opening, now)
                    else:
                        hourly, hourly_unit, hourly_source = fetch_with_currency(r['symbol'], r['cat'], '1mo', '1h')
                        current = (live_session_price(hourly, opening, now)
                                   if hourly is not None and (hourly_unit, hourly_source) == (unit, source)
                                   else None)
                    age = now - pd.to_datetime(fresh.index[-1], utc=True)
                    age_limit = 3 if interval == '1h' else 36 if r['cat'] == 'Crypto' else 120
                    if current is None or not pd.Timedelta(0) <= age <= pd.Timedelta(hours=age_limit):
                        st.info('Αναμονή πρόσφατης κλεισμένης μπάρας.')
                    else:
                        atr = float(last.ATR)
                        latest = dict(h=r['h'], price=price, atr=atr, risk=atr/price*100,
                                      score=float(last.Score), rsi=float(last.RSI),
                                      trend=price > last['ΜΟ αργός'], macd=last.MACD > 0,
                                      volume=float(last['Όγκος']))
                        status, lo, hi = timing(latest, fresh)
                        valid = (signal(latest).startswith('🟢')
                                 and status.startswith(('Επιβεβαιωμένη', 'Ζώνη εισόδου'))
                                 and lo is not None and hi is not None
                                 and lo <= price <= hi and lo <= current <= hi)
                        st.write(f'{market} · Κλείσιμο {current:.6g} {unit}')
                        if valid:
                            st.success('Το τεχνικό σήμα πληροί τα τρέχοντα κριτήρια.')
                        else:
                            st.warning('Το τεχνικό σήμα δεν πληροί τα τρέχοντα κριτήρια.')
        st.subheader('Θεμελιώδη στοιχεία / ειδήσεις')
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
        threshold=st.slider('Ελάχιστο Score',50,95,70); k=H[r['h']][-1]; c=z['Τιμή']; trades=[]; j=0; p,i,f,l,_=H[r['h']]; raw=fetch(r['symbol'],p,i)
        while j+k+1<len(z):
            if z.Score.iloc[j]>=threshold:
                # Signal at close, entry next bar open, exit after fixed holding period.
                entry=float(raw.Open.reindex(z.index).iloc[j+1]); exit=float(c.iloc[j+k]);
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
