import os, json, time, urllib.request, urllib.parse
from pathlib import Path
import pandas as pd
import numpy as np
import yfinance as yf

from revolut import availability, availability_catalog, cost_estimate, market_session, session_closes

ASSETS={'Μετοχές': 'AAPL MSFT NVDA AMZN GOOGL TSLA META AMD KO JPM AVGO ORCL CRM ADBE NFLX INTC QCOM TXN MU ARM ASML TSM IBM CSCO NOW PLTR UBER SHOP SPOT SNOW PANW CRWD NET DDOG MDB TEAM ZS FTNT WDAY SAP DELL HPQ HPE SMCI AMAT LRCX KLAC ADI MRVL NXPI ON MCHP WMT COST TGT HD LOW MCD SBUX NKE DIS CMCSA PEP PG CL KMB MDLZ GIS K DPZ YUM CMG EL UL JNJ PFE MRK ABBV LLY UNH CVS ABT TMO DHR BMY AMGN GILD VRTX REGN ISRG MDT SYK BSX BAC WFC C GS MS BLK SCHW V MA AXP PYPL COF USB PNC BRK-B XOM CVX COP SLB OXY EOG MPC VLO CAT DE GE HON RTX LMT NOC BA UPS FDX UNP CSX NSC GM F RIVN LCID SOFI HOOD RKLB ASTS IONQ RGTI HIMS DUOL ROKU SNAP PINS ETSY AFRM UPST CELH CAVA ELF', 'ETF': 'VWCE.DE SXR8.DE EUNL.DE VUSA.L VUAA.DE IUSQ.DE SPYI.DE IS3N.DE IWDA.L SWDA.L CSPX.L VWRL.L VWRL.AS VUSA.AS VUAA.L VHVE.L VFEA.L IEMA.L IUSN.DE ZPRV.DE ZPRX.DE IQQH.DE IQQQ.DE EXSA.DE EXS1.DE EUNK.DE MEUD.PA CNDX.L SXRV.DE IUIT.L IUIT.DE XDWT.DE XDWD.DE XMME.DE XESC.DE XG7S.DE EUNA.DE AGGH.L VAGF.DE IBGS.L IBTS.L IBCI.DE IUS3.DE IQQ0.DE IQQ6.DE IQQE.DE IQQP.DE ISPA.DE FUSD.L FUSI.DE', 'Crypto': 'BTC-EUR ETH-EUR SOL-EUR XRP-EUR ADA-EUR DOGE-EUR LINK-EUR AVAX-EUR BNB-EUR DOT-EUR LTC-EUR BCH-EUR XLM-EUR HBAR-EUR TRX-EUR TON-EUR SUI-EUR APT-EUR NEAR-EUR ATOM-EUR ALGO-EUR FIL-EUR ICP-EUR ETC-EUR UNI-EUR AAVE-EUR MKR-EUR LDO-EUR ARB-EUR OP-EUR POL-EUR INJ-EUR SEI-EUR TIA-EUR RUNE-EUR STX-EUR IMX-EUR GRT-EUR FET-EUR RENDER-EUR THETA-EUR VET-EUR EGLD-EUR FLOW-EUR XTZ-EUR EOS-EUR KAVA-EUR MINA-EUR ZEC-EUR DASH-EUR XMR-EUR KSM-EUR COMP-EUR SNX-EUR CRV-EUR SUSHI-EUR YFI-EUR 1INCH-EUR BAT-EUR ZRX-EUR ENJ-EUR CHZ-EUR MANA-EUR SAND-EUR AXS-EUR GALA-EUR APE-EUR PEPE-EUR SHIB-EUR BONK-EUR FLOKI-EUR WIF-EUR BOME-EUR JUP-EUR PYTH-EUR JTO-EUR ORDI-EUR SATS-EUR WLD-EUR STRK-EUR ZK-EUR ZRO-EUR ENA-EUR ONDO-EUR PENDLE-EUR ETHFI-EUR EIGEN-EUR WOO-EUR DYDX-EUR GMX-EUR CAKE-EUR RPL-EUR LPT-EUR AUDIO-EUR ANKR-EUR SKL-EUR COTI-EUR BAND-EUR API3-EUR UMA-EUR OCEAN-EUR NMR-EUR BAL-EUR LRC-EUR ENS-EUR MASK-EUR ACH-EUR AMP-EUR STORJ-EUR GLM-EUR SFP-EUR C98-EUR MAGIC-EUR RARE-EUR BLUR-EUR LOOKS-EUR ILV-EUR YGG-EUR RON-EUR PIXEL-EUR PORTAL-EUR BIGTIME-EUR PRIME-EUR BEAM-EUR SUPER-EUR ASTR-EUR ROSE-EUR CKB-EUR ONE-EUR ZIL-EUR IOTA-EUR QTUM-EUR NEO-EUR GAS-EUR ICX-EUR WAVES-EUR AR-EUR KDA-EUR RVN-EUR ERG-EUR HNT-EUR MOBILE-EUR AKT-EUR DYM-EUR SAGA-EUR ALT-EUR MANTA-EUR METIS-EUR CFX-EUR CORE-EUR AXL-EUR WAXP-EUR', 'Εμπορεύματα': 'IGLN.L SGLN.L 4GLD.DE SGLD.L PHAU.L PHAG.L SSLN.L CRUD.L NGAS.L AIGC.L'}

H={'Βραχυπρόθεσμα':('1mo','1h',12,48,24),'Μεσοπρόθεσμα':('2y','1d',20,50,20),'Μακροπρόθεσμα':('5y','1wk',20,52,12)}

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

NAMES['IS3N.DE']='iShares Core MSCI Emerging Markets IMI Acc ETF (Revolut: IS3N)'

def timing(r,z):
    p=r['price']; a=r['atr']; ma=float(z['ΜΟ γρήγορος'].iloc[-1]); prior=z['Τιμή'].iloc[-21:-1]
    if len(prior)<20 or not np.isfinite(a) or a<=0: return 'Ανεπαρκή δεδομένα',None,None
    lo=float(prior.min()); hi=float(prior.max()); bottom=max(0,ma-0.5*a); top=ma+0.5*a
    if r['h']=='Μακροπρόθεσμα': return 'Θεμελιώδης έλεγχος / σταδιακή επένδυση προς εξέταση',None,None
    if not r['trend'] or r['risk']>8: return 'Αναμονή — ασθενής τάση ή υψηλή μεταβλητότητα',bottom,top
    if r['rsi']>=70 or p>ma+2*a: return 'Αναμονή — τιμή εκτεταμένη, παρακολούθησε επιστροφή στη ζώνη',bottom,top
    if p>hi and r['volume']>=1.5 and r['macd'] and r['score']>=75: return 'Επιβεβαιωμένη τεχνική διάσπαση στην τελευταία μπάρα — έλεγξε νέα τιμή',hi,hi+0.5*a
    if bottom<=p<=top and signal(r).startswith('🟢') and p>float(z['Τιμή'].iloc[-2]): return 'Ζώνη εισόδου προς εξέταση — έλεγξε νέα τιμή',bottom,top
    return 'Αναμονή — δεν έχει επιβεβαιωθεί είσοδος',bottom,top

def signal(r):
    if r['score']>=75 and r['trend'] and r['macd'] and 45<=r['rsi']<=70 and r['risk']<=5 and np.isfinite(r['volume']) and r['volume']>=0.8:
        return '🟢 Αξίζει εξέταση'
    if r['score']<45 or r['risk']>8 or r['rsi']>80:
        return '🔴 Αυξημένη προσοχή'
    return '🟡 Αναμονή'

def closed(d,i):
    if d.empty: return d
    now=pd.Timestamp.now(tz='UTC')
    idx=pd.to_datetime(d.index,utc=True)
    duration={'1h':pd.Timedelta(hours=1),'1d':pd.Timedelta(days=1),'1wk':pd.Timedelta(days=7)}[i]
    return d.loc[idx+duration<=now]

def send(message):
    token=os.environ['TELEGRAM_BOT_TOKEN']; chat=os.environ['TELEGRAM_CHAT_ID']
    try:
        req=urllib.request.Request('https://api.telegram.org/bot'+token+'/sendMessage',data=urllib.parse.urlencode({'chat_id':chat,'text':message}).encode())
        with urllib.request.urlopen(req,timeout=20) as response:
            if not json.load(response).get('ok'): raise RuntimeError()
    except Exception:
        raise RuntimeError('Telegram delivery failed; check secrets') from None

def fetch(s, cat, period, interval):
    symbols = [s] + ([s.replace('-EUR','-USD')] if cat=='Crypto' and s.endswith('-EUR') else [])
    for symbol in symbols:
        try:
            t=yf.Ticker(symbol)
            d=t.history(period=period,interval=interval,auto_adjust=True,timeout=10)
            if not d.empty and len(d)>=55:
                unit=t.history_metadata.get('currency')
                if unit: return d,unit,symbol
        except Exception:
            pass
    return None,None,None


def fx_rates():
    rates={'EUR':1.0}
    for unit in ('USD','GBP','CHF','CAD','JPY','HKD'):
        try:
            d=yf.Ticker(unit+'EUR=X').history(period='5d',interval='1d',timeout=8)
            v=float(d.Close.dropna().iloc[-1])
            if np.isfinite(v) and v>0: rates[unit]=v
        except Exception: pass
    if 'GBP' in rates: rates['GBp']=rates['GBP']/100; rates['GBX']=rates['GBP']/100
    return rates


def audit(state, kind, key, **data):
    state.setdefault('_audit_v91', []).append(dict(kind=kind,key=key,at=str(pd.Timestamp.now(tz='UTC')),**data))

def weekly_report(state, book, local):
    start=local.normalize()-pd.Timedelta(days=local.weekday())
    end=start-pd.Timedelta(days=7)
    events=[e for e in state.get('_audit_v91',[]) if end<=pd.Timestamp(e['at'])<start]
    counts={k:sum(e['kind']==k for e in events) for k in ('signal','reserved','entry','cancel','exit','error')}
    exits=[e for e in events if e['kind']=='exit']
    wins=sum(e['pnl']>0 for e in exits)
    pnl=sum(e['pnl'] for e in exits)
    return (f'📊 V9.1 — Εβδομαδιαία αναφορά {end.date()} έως {(start-pd.Timedelta(days=1)).date()}'
            f'\nΣήματα: {counts["signal"]} · Δεσμεύσεις: {counts["reserved"]}'
            f'\nΕίσοδοι: {counts["entry"]} · Ακυρώσεις: {counts["cancel"]}'
            f'\nΚλεισμένες: {len(exits)} · Κερδοφόρες: {wins}'
            f'\nΚαθαρό πραγματοποιημένο: {pnl:+.2f} €'
            f'\nΑποτυχίες αναλύσεων: {counts["error"]}'
            '\nΕικονικά αποτελέσματα, καταγραφή από την εγκατάσταση V9.1. Κόστη προσομοίωσης, όχι πραγματικές χρεώσεις.')

def paper_update(state, rates):
    book=state.setdefault('_portfolio_v8', {'cash':1000.0,'positions':{},'closed':[]})
    for key,pos in list(book['positions'].items()):
        try:
            t=yf.Ticker(pos['source'])
            raw=t.history(period='1mo',interval='1h',auto_adjust=False,timeout=10)
            if t.history_metadata.get('currency')!=pos['unit'] or pos['unit'] not in rates: continue
            d=closed(raw,'1h')
            for stamp,row in d.iterrows():
                stamp=pd.to_datetime(stamp,utc=True)
                if stamp < pd.Timestamp(pos['after']) or stamp <= pd.Timestamp(pos['last']): continue
                op,high,low,close=map(float,[row.Open,row.High,row.Low,row.Close])
                if not all(np.isfinite(v) and v>0 for v in (op,high,low,close)): continue
                rate=rates[pos['unit']]
                if pos['status']=='pending':
                    if op < pos['lo'] or op > pos['hi'] or op <= pos['stop'] or op >= pos['target']:
                        audit(state,'cancel',key,reason='Άνοιγμα εκτός ζώνης ή ορίων stop/στόχου',price=op,bar=str(stamp))
                        book['cash']+=pos['budget']; del book['positions'][key]; break
                    pos.update(status='open',entry=op,qty=pos['budget']/1.005/(op*rate),entry_bar=str(stamp))
                    audit(state,'entry',key,price=op,bar=str(stamp))
                pos['last']=str(stamp)
                pos['value']=pos['qty']*close*rate*.995
                reason=None
                if op<=pos['stop']: reason,exit_price='Stop',op
                elif op>=pos['target']: reason,exit_price='Στόχος',op
                elif low<=pos['stop']: reason,exit_price='Stop',pos['stop']
                elif high>=pos['target']: reason,exit_price='Στόχος',pos['target']
                if reason:
                    proceeds=pos['qty']*exit_price*rate*.995
                    book['cash']+=proceeds
                    book['closed'].append(dict(key=key,pnl=proceeds-pos['budget'],reason=reason,bar=str(stamp)))
                    audit(state,'exit',key,pnl=proceeds-pos['budget'],reason=reason,bar=str(stamp))
                    del book['positions'][key]; break
        except Exception as e: print('Paper update:',key,type(e).__name__)
    return book

def paper_summary(book):
    closed_trades=book['closed']; wins=sum(x['pnl']>0 for x in closed_trades)
    equity=book['cash']+sum(p.get('value',p['budget']) for p in book['positions'].values())
    return (f'\n\n📈 Εικονικό χαρτοφυλάκιο V9.1\nΜετρητά: {book["cash"]:.2f} €\nΕνδεικτική αξία: {equity:.2f} €\nΑνοικτές: {sum(p["status"]=="open" for p in book["positions"].values())}\nΣε αναμονή: {sum(p["status"]=="pending" for p in book["positions"].values())}\nΚλεισμένες: {len(closed_trades)}\nΚαθαρό πραγματοποιημένο αποτέλεσμα: {sum(x["pnl"] for x in closed_trades):+.2f} €\nΕπιτυχία: '+(f'{wins/len(closed_trades):.1%}' if closed_trades else '—'))

def market_status(cat, source):
    return market_session(cat, source, pd.Timestamp.now(tz='UTC'))[:2]


def revolut_details(symbol, price, atr):
    # The paper portfolio retains its existing simulated fee model.
    qty = 100 / 1.005 / price
    target = qty * (price + 3 * atr) * .995 - 100
    stop = qty * max(0, price - 2 * atr) * .995 - 100
    return (f'\nΠροσομοίωση (0,5% ανά πλευρά) · Στόχος καθαρά: {target:+.2f} €'
            f' · Stop: {stop:+.2f} €')


def live_session_price(raw, opening, now):
    closes = session_closes(raw, opening, now)
    if closes.empty or now - pd.to_datetime(closes.index[-1], utc=True) > pd.Timedelta(hours=2):
        return None
    price = float(closes.iloc[-1])
    return price if np.isfinite(price) and price > 0 else None


def main():
    path=Path('alert_state.json')
    state=json.loads(path.read_text()) if path.exists() else {}
    universe=[(cat,s) for cat,ss in ASSETS.items() for s in ss.split()]
    batch=int(state.get('_next_batch',0))%4
    stats=dict(analyses=0,failed=0,stale=0,rejected=0,watch=0,sent=0,fallback=0)
    catalog = availability_catalog()
    rates=fx_rates()
    book=paper_update(state,rates)
    path.write_text(json.dumps(state,ensure_ascii=False))
    tracked=state.get('_tracked',{})
    waiting=state.setdefault('_market_wait_v9',{})
    waiting={k:v for k,v in waiting.items() if time.time()-v['seen']<7*86400}
    state['_market_wait_v9']=waiting
    names=state.get('_names',{})
    def label(s,source):
        if s not in names:
            try:
                info=yf.Ticker(source).get_info()
                names[s]=info.get('longName') or info.get('shortName') or NAMES.get(s,s)
            except Exception: return NAMES.get(s,s)
        return names[s]
    def details(price,lo,hi,unit,source):
        out=f'\nΠηγή: {source}'
        if unit in rates:
            rate=rates[unit]; out+=f'\nΕνδεικτικά σε EUR: {price*rate:.6g}'
            if lo is not None and hi is not None: out+=f' · Ζώνη {lo*rate:.6g}–{hi*rate:.6g}'
        if lo is not None and hi is not None:
            distance=(lo/price-1)*100 if price<lo else (hi/price-1)*100 if price>hi else 0
            out+=f'\nΜεταβολή μέχρι τη ζώνη: {distance:+.2f}%'
        return out
    candidates=[]
    watchlist=[]
    now=pd.Timestamp.now(tz='UTC')
    base=[(cat,s,h) for cat,s in universe[batch::4] for h in H]
    active=sorted(((k,v) for k,v in tracked.items() if time.time()-v.get('seen',0)<86400),key=lambda kv:kv[1].get('checked',0))[:12]
    extra=[(v['cat'],k.split('|')[0],k.split('|')[1]) for k,v in active]
    for cat,s,h in dict.fromkeys([(v['cat'],k.split('|')[0],k.split('|')[1]) for k,v in sorted(waiting.items(), key=lambda item: item[1].get('checked', 0))[:12]]+extra+base):
            period,i,f,l,_=H[h]
            key = s + '|' + h
            pending = waiting.get(key)
            if pending is not None:
                pending['checked'] = time.time()
            try:
                raw,unit,source=fetch(s,cat,period,i)
                if raw is None: raise ValueError('missing prices')
                z=indicators(closed(raw,i),f,l)
                if len(z)<21: raise ValueError('insufficient history')
                x=z.iloc[-1]; price=float(x['Τιμή']); atr=float(x.ATR)
                if not np.isfinite(price) or price<=0 or not np.isfinite(atr) or atr<=0: raise ValueError('invalid prices')
                stamp=pd.to_datetime(z.index[-1],utc=True)
                age=(now-stamp).total_seconds()/3600
                stats['analyses']+=1; stats['fallback']+=int(source!=s)
                # Daily and weekly bars use conservative calendar-age bounds, not live quotes.
                limit={'1h':3,'1d':36 if cat=='Crypto' else 120,'1wk':240}[i]
                if age < 0: stats['stale'] += 1; continue
                r=dict(h=h,price=price,atr=atr,risk=atr/price*100,score=float(x.Score),rsi=float(x.RSI),trend=price>x['ΜΟ αργός'],macd=x.MACD>0,volume=float(x['Όγκος']))
                status,lo,hi=timing(r,z)
                eligible = (signal(r).startswith('🟢')
                            and status.startswith(('Επιβεβαιωμένη', 'Ζώνη εισόδου'))
                            and lo is not None and hi is not None and lo <= price <= hi)
                if pending is None and age > limit:
                    stats['stale'] += 1
                    continue
                previous_watch=key in tracked
                if previous_watch: tracked[key]['checked']=time.time()
                for record in state.get('_paper',[]):
                    if record['key']==key and record['source']==source and record['unit']==unit and str(stamp)>record['bar']:
                        record['latest_return_pct']=round((price/record['price']-1)*100,3)
                        record['latest_bar']=str(stamp)
                if h!='Μακροπρόθεσμα' and signal(r).startswith('🟢') and lo is not None and hi is not None:
                    tracked[key]={'cat':cat,'seen':time.time(),'checked':time.time()}
                elif previous_watch: tracked.pop(key,None)
                if h=='Μακροπρόθεσμα':
                    if signal(r).startswith('🟢'):
                        stats['watch']+=1
                        watchlist.append((r['score'],cat,f"🔵 {label(s,source)} ({source}) · {h}\nΚλείσιμο: {price:.6g} {unit} · Score {r['score']:.0f}\nΜπάρα UTC: {stamp}\nΘετική τεχνική εικόνα — απαιτείται θεμελιώδης έλεγχος."+details(price,None,None,unit,source)))
                    continue
                market, opened, opening = market_session(cat, source, now)
                broker = f'Revolut: {availability(s, catalog)}\n{cost_estimate(cat, 100)}'
                reopened = pending is not None
                if reopened and not opened:
                    continue
                if not eligible and not reopened:
                    stats['rejected']+=1
                    if signal(r).startswith('🟢') and lo is not None and hi is not None:
                        reason=status if not status.startswith('Επιβεβαιωμένη') else 'Διάσπαση εκτός ενδεικτικής ζώνης — αναμονή'
                        watchlist.append((r['score'],cat,f"🟡 {label(s,source)} ({source}) · {h}\nΚλείσιμο: {price:.6g} {unit} · Score {r['score']:.0f}\nΖώνη αναφοράς: {lo:.6g}–{hi:.6g} {unit}\nΜπάρα UTC: {stamp}\n{reason}"+details(price,lo,hi,unit,source)))
                    continue
                if not opened:
                    if opening is not None and state.get(key, {}).get('bar') != str(stamp):
                        send(f'🟡 V9.2 — {s}: {market}\nΣήμα σε αναμονή πρώτης κλεισμένης ωριαίας μπάρας.\n{broker}')
                        waiting[key] = dict(cat=cat, seen=time.time(), source=source,
                                            unit=unit, lo=lo, hi=hi)
                        path.write_text(json.dumps(state, ensure_ascii=False))
                    continue
                live_price = price
                if cat != 'Crypto':
                    recent, recent_unit, recent_source = (raw, unit, source) if i == '1h' else fetch(s,cat,'1mo','1h')
                    if recent is None or recent_unit != unit or recent_source != source:
                        continue
                    live_price = live_session_price(recent, opening, now)
                    if live_price is None:
                        continue
                if reopened:
                    original_matches = (
                        pending.get('source') == source and pending.get('unit') == unit
                        and pending['lo'] <= live_price <= pending['hi']
                    ) if 'source' in pending else True
                    valid = eligible and age <= limit and lo <= live_price <= hi and original_matches
                    if not valid:
                        send(f'🔴 V9.2 — {s}: σήμα μη έγκυρο μετά το άνοιγμα.\n{market}'
                             f'\nΩριαίο κλείσιμο: {live_price:.6g} {unit}'
                             f'\nΚριτήρια ή ζώνη εισόδου εκτός ορίων.\n{broker}')
                        waiting.pop(key)
                        path.write_text(json.dumps(state, ensure_ascii=False))
                        continue
                elif not lo <= live_price <= hi:
                    continue
                if not reopened and (state.get(key,{}).get('bar') == str(stamp)
                                     or time.time()-state.get(key,{}).get('sent',0) < 86400):
                    continue
                message=f'🟢 V9.2 — Τεχνικό σήμα για εικονική δοκιμή\n{label(s,source)} ({source}) · {cat}\n{h} · Yahoo Finance {source}\nΚλείσιμο: {price:.6g} {unit}\nΖώνη: {lo:.6g}–{hi:.6g} {unit}\nScore: {r["score"]:.0f}/100\nStop αναφοράς: {max(0,price-2*atr):.6g} · Στόχος: {price+3*atr:.6g} {unit}\nΜπάρα UTC: {stamp}\nΈλεγξε νέα τιμή και διαθεσιμότητα στη Revolut. Δεν είναι εντολή αγοράς.'
                message+=details(price,lo,hi,unit,source)+f'\nΑγορά: {market}\n{broker}'+revolut_details(s,price,atr)
                if reopened: message=f'Έγκυρο μετά το άνοιγμα · ωριαίο κλείσιμο {live_price:.6g} {unit}\n'+message
                if previous_watch: message='🟡 → 🟢 Επανέλεγχος λίστας παρακολούθησης\n'+message
                candidates.append((r['score'],key,str(stamp),message,dict(key=key,source=source,unit=unit,price=price,bar=str(stamp),lo=lo,hi=hi,stop=max(0,price-2*atr),target=price+3*atr)))
            except Exception as e:
                stats['failed']+=1; audit(state,'error',s+'|'+h,reason=type(e).__name__); print(f'Skipped {s} {h}: {type(e).__name__}')
    for _,key,bar,message,record in sorted(
        candidates, key=lambda x: (x[1] in waiting, x[0]), reverse=True
    )[:5]:
        if record['unit'] in rates and book['cash']>=100 and len(book['positions'])<10 and not any(k.split('|')[0]==key.split('|')[0] for k in book['positions']):
            book['cash']-=100
            book['positions'][key]=dict(record,status='pending',budget=100.0,after=str(pd.Timestamp.now(tz='UTC')),last='1970-01-01T00:00:00+00:00')
            message+='\n🧪 Δέσμευση 100 € για εικονική είσοδο στην επόμενη διαθέσιμη ωριαία μπάρα, μόνο εντός ζώνης.'
            audit(state,'reserved',key,budget=100)
        send(message); audit(state,'signal',key); stats['sent']+=1; state[key]={'bar':bar,'sent':time.time()}
        tracked.pop(key,None)
        waiting.pop(key,None)
        state['_paper']=(state.get('_paper',[])+[record])[-500:]
        state['_history']=(state.get('_history',[])+[dict(key=key,bar=bar,message=message)])[-500:]
        path.write_text(json.dumps(state,ensure_ascii=False))
    state['_tracked']={k:v for k,v in tracked.items() if time.time()-v.get('seen',0)<86400}
    state['_names']=names
    state['_next_batch']=(batch+1)%4
    local=pd.Timestamp.now(tz='Europe/Athens'); day=str(local.date())
    summary='📊 Investment Scanner V9.2 — Σύνοψη τελευταίας σάρωσης\n'+f'Ομάδα: {batch+1}/4\n'+'\n'.join(f'{label}: {stats[k]}' for k,label in [('analyses','Αναλύσεις'),('failed','Αποτυχίες'),('stale','Παλαιά δεδομένα'),('rejected','Απορρίψεις'),('watch','Μακροπρόθεσμα προς έρευνα'),('fallback','Εναλλακτικό USD'),('sent','Σήματα')])
    summary+=f'\nΛίστα παρακολούθησης: {len(state["_tracked"])}\nΚαταγεγραμμένα σήματα: {len(state.get("_paper",[]))}'
    summary+=paper_summary(book)
    print(summary)
    week=str(local.normalize()-pd.Timedelta(days=local.weekday()))
    if local.hour>=8 and state.get('_weekly_v91')!=week:
        if state.get('_weekly_v91'):
            send(weekly_report(state,book,local))
        state['_weekly_v91']=week
    state['_audit_v91']=[e for e in state.get('_audit_v91',[]) if pd.Timestamp(e['at'])>=pd.Timestamp.now(tz='UTC')-pd.Timedelta(days=90)]
    if os.getenv('SCAN_TEST')=='true' or (local.hour>=8 and state.get('_morning')!=day):
        send(summary)
        for category in ASSETS:
            entries=sorted((x for x in watchlist if x[1]==category),reverse=True)[:3]
            if entries:
                send('📋 V9.1 — '+category+' · ομάδα '+str(batch+1)+'/4\n\n'+'\n\n'.join(x[2] for x in entries)+'\n\nΤιμές κλεισίματος Yahoo Finance, όχι ζωντανές τιμές Revolut. Δεν αποτελεί εντολή αγοράς.')
        if os.getenv('SCAN_TEST')!='true': state['_morning']=day
    path.write_text(json.dumps(state,ensure_ascii=False))
    if not stats['analyses']: raise RuntimeError('No market data available')

if __name__=='__main__': main()
