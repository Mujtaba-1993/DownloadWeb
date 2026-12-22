"""Bounce radar: scan S&P 500 for prices near repeatedly-held levels and render the HTML page.
Usage: python3 radar.py OUT.html"""
import json,sys,os,urllib.request,urllib.parse,concurrent.futures as cf,datetime as d
H=os.path.dirname(os.path.abspath(__file__))
TOL,REV,BRK,NEAR=0.03,0.15,0.10,0.05
def lastclose(r):
    # After the bell Yahoo leaves the newest daily close empty for a while; take the regular-session price from the header instead of dropping the day.
    q=r['indicators']['quote'][0];m=r.get('meta') or {};T=r.get('timestamp') or []
    if T and q['close'][-1] is None and q['low'][-1] and q['high'][-1] and m.get('regularMarketPrice') and m.get('regularMarketTime',0)>=T[-1]: q['close'][-1]=m['regularMarketPrice']
    return r
def get(s):
    for _ in range(3):
        try:
            u=f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=0&period2=4000000000&interval=1d"
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40))['chart']['result'][0]
            q=lastclose(r)['indicators']['quote'][0];W={};Dd=[]
            for a,o,l,h,c,v in zip(r['timestamp'],q['open'],q['low'],q['high'],q['close'],q['volume']):
                if not(l and h and c): continue
                Dd.append((a,o or c,h,l,c,v or 0))
                k=wk(a)
                if k in W: x=W[k];W[k]=[x[0],min(x[1],l),max(x[2],h),c,x[4]+(v or 0)]
                else: W[k]=[a,l,h,c,v or 0]
            ct=contrarian(s,Dd)  # computed here so the daily rows can be dropped
            if FCOLLECT is not None: fake_hist(list(W.values()))
            I=get4h(s)
            return list(W.values()),ct,(I[0] if I and MK['h4'] else None),[(ny_date(x[0]).isoformat(),x[2],x[3],x[4],x[1]) for x in Dd[-150:]],patterns(s,Dd)+(I[1] if I else []),gaps(s,Dd),dips(s,Dd),schools(s,Dd),pullbacks(s,Dd),tlines(s,Dd),ptraps(s,Dd),mujtaba(s,Dd),launch(s,Dd),failb(s,Dd)
        except Exception: pass
def get4h(s):
    # One hourly download (about 250 days). Returns (4-hour bars for the weekly-level false breakouts, intraday pattern signals).
    # 4-hour bars = the two halves of the session; only closed bars are used.
    import time
    for _ in range(3):
        try:
            now=int(time.time());u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1={now-250*86400}&period2={now}&interval=1h"
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40))['chart']['result'][0]
            q=r['indicators']['quote'][0];off=r['meta']['gmtoffset'];split=MK['split'];W={};H1=[]
            for a,o,h,l,c,v in zip(r['timestamp'],q['open'],q['high'],q['low'],q['close'],q['volume']):
                if not(o and l and h and c): continue
                H1.append((a,o,h,l,c,v or 0));loc=a+off;k=(loc//86400,0 if (loc%86400)<split else 1)
                if k in W: x=W[k];W[k]=[x[0],x[1],max(x[2],h),min(x[3],l),c,x[5]+(v or 0)]
                else: W[k]=[a,o,h,l,c,v or 0]
            if not H1: return None
            ks=sorted(W);H4=[tuple(W[k]) for k in ks];cur=H1[-1][4];nl=now+off;dl={}
            for a,o,h,l,c,v in H1[-150:]:   # per-session high / low / last, for the live price refresh
                k=d.datetime.fromtimestamp(a+off,d.timezone.utc).date().isoformat();x=dl.get(k);dl[k]=[max(x[0],h),min(x[1],l),c] if x else [h,l,c]
            end=ks[-1][0]*86400+(split if ks[-1][1]==0 else MK['close'][0]*3600+MK['close'][1]*60)
            if nl<end: H4=H4[:-1]
            if H1[-1][0]+3600>now: H1=H1[:-1]
            pts=patterns(s,H4,'h4')+patterns(s,H1,'h1')
            if pts:   # daily candles for the chart of an intraday signal, built from the hourly download
                Dy={}
                for a,o,h,l,c,v in H1:
                    k=(a+off)//86400
                    if k in Dy: x=Dy[k];Dy[k]=[x[0],max(x[1],h),min(x[2],l),c]
                    else: Dy[k]=[o,h,l,c]
                ch=[[round(v,2) for v in Dy[k]] for k in sorted(Dy)][-90:]
                for p in pts: p['chart']=ch
            for p in pts: p['cur']=round(cur,2);p['chg']=round((cur/p['close']-1)*100,1)
            pts=[p for p in pts if p['stop']<cur<p['tgt']]
            return ([[x[0],x[3],x[2],x[4]] for x in H4],cur,off),pts,dl
        except Exception: pass
def fakeouts4h(s,lv,X,W):
    # Same shape on 4-hour bars: 8 closes above a strong weekly level, a 1.5-5% pierce within 3 bars, then a 4h close
    # back above it. Signals from the last 10 closed bars; dropped once target 1 (+3%) is reached or a 4h close is below the wick.
    # Backtest (S&P 500, 2 years of hourly data, 223 signals): +3% reached before stop-out in ~60%, +5% in 50%, +8% in 42%.
    if not X or not X[0] or len(X[0])<25: return []
    B,cur,off=X;out=[];seen=set()
    for k in range(10):
        i=len(B)-1-k;b=B[i];c=b[3];w=B[i-2:i+1];lo=min(x[1] for x in w);after=B[i+1:]
        for L in lv:
            p=L['p']
            if not L['a'] or L['h']<3 or round(p,2) in seen: continue
            if not(p<=c<=p*1.03 and p*0.95<=lo<=p*0.985 and (B[i-1][3]<p or b[1]<=p*0.985)): continue
            if min(x[3] for x in B[i-10:i-2])<=p: continue
            seen.add(round(p,2));ps=pos52(W[-53:],c)
            if not(MID[0]<=ps<=MID[1]): continue
            if any(x[3]<lo for x in after) or cur<lo or max([x[2] for x in after]+[cur,b[2]])>=c*1.03: continue  # the signal candle's own high counts too
            t=d.datetime.fromtimestamp(b[0]+off,d.timezone.utc)
            out.append(dict(s=s,side='دعم',level=round(p,2),holds=L['h'],close=round(c,2),ext=round(lo,2),pen=round((1-lo/p)*100,1),wk=t.strftime('%Y-%m-%d ')+('صباحاً' if t.hour<13 else 'مساءً'),age=k,hit=0,pos=round(ps*100),cur=round(cur,2),chg=round((cur/c-1)*100,1),T=[round(c*1.03,2),round(c*1.05,2),round(c*1.08,2)],kind='4 ساعات'))
    return out
# --- Markets. Everything below runs once per market; MK is the market being processed.
# wd: days to shift so the trading week groups correctly (Saudi week is Sunday-Thursday).
MARKETS={'us':dict(id='us',tickers='tickers.txt',index='SPY',wd=0,tz='America/New_York',off=-5,close=(16,15),split=13*3600+1800,h4=True,minok=450),
         'sa':dict(id='sa',tickers='tickers_sa.txt',index=['1120.SR','1010.SR','2010.SR','7010.SR','1150.SR','1211.SR','2280.SR','1050.SR','1060.SR','4030.SR','2020.SR','1140.SR'],wd=1,tz='Asia/Riyadh',off=3,close=(15,30),split=12*3600+1800,h4=False,minok=200,with_crowd=True)}
MK=MARKETS['us']
def _tz():
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(MK['tz'])
    except Exception: return d.timezone(d.timedelta(hours=MK['off']))
# --- Chart-pattern false breakdowns. A pattern is two trendlines through the last 3 confirmed pivot highs and lows.
# Signal: a daily close below the lower line, then within 5 sessions a close back inside. Only the two shapes whose
# "return inside" trade was profitable in both halves of history and in both markets are reported:
# falling wedge and falling channel. Target = the pattern's upper line, stop = a close below the breakdown low.
# --- Gap down in an already beaten-down stock (more than 30% below its 52-week high, opens 2%+ lower).
# GAP_STATS: what followed such gaps since 2015, by gap size: dd50/dd75/dd90 = typical / deep / extreme further fall
# within 20 sessions from the next open, dlow = session of the low, r20 = median 20-session return, fill = gap closed.
GAP_STATS={"us": {"2-4%": {"trig": 34, "r20": 5.0, "r20m": 6.2, "pos": 66, "dd50": -7.7, "dd75": -13.6, "dd90": -20.8, "fill": 66, "up": 7.1, "trade": 3.2, "n": 2443}, "4-7%": {"trig": 43, "r20": 6.6, "r20m": 7.7, "pos": 69, "dd50": -8.2, "dd75": -14.6, "dd90": -22.2, "fill": 66, "up": 9.1, "trade": 5.0, "n": 890}, "7%+": {"trig": 65, "r20": 11.5, "r20m": 14.2, "pos": 75, "dd50": -9.1, "dd75": -15.5, "dd90": -24.0, "fill": 58, "up": 17.8, "trade": 11.9, "n": 695}}, "sa": {"2-4%": {"trig": 37, "r20": 1.2, "r20m": 1.8, "pos": 55, "dd50": -5.9, "dd75": -11.1, "dd90": -17.4, "fill": 59, "up": 6.2, "trade": 1.6, "n": 1049}, "4-7%": {"trig": 48, "r20": 1.6, "r20m": 3.2, "pos": 56, "dd50": -5.5, "dd75": -10.4, "dd90": -15.8, "fill": 60, "up": 7.3, "trade": 2.8, "n": 544}, "7%+": {"trig": 60, "r20": 4.5, "r20m": 5.5, "pos": 64, "dd50": -5.7, "dd75": -9.9, "dd90": -15.5, "fill": 51, "up": 12.4, "trade": 4.7, "n": 518}}}
GAP_CMP={"us": {"now": {"trig": 78, "r20": 5.6, "r20m": 6.6, "pos": 64, "dd50": -8.1, "dd75": -15.2, "dd90": -24.4, "fill": 80, "up": 4.7, "trade": 2.5, "n": 7970}, "conf": {"trig": 39, "r20": 6.2, "r20m": 7.9, "pos": 68, "dd50": -8.0, "dd75": -14.2, "dd90": -21.7, "fill": 64, "up": 8.8, "trade": 5.1, "n": 4028}}, "sa": {"now": {"trig": 78, "r20": 2.2, "r20m": 3.8, "pos": 58, "dd50": -6.1, "dd75": -11.5, "dd90": -19.6, "fill": 74, "up": 4.0, "trade": 1.7, "n": 3783}, "conf": {"trig": 44, "r20": 2.0, "r20m": 3.0, "pos": 57, "dd50": -5.7, "dd75": -10.6, "dd90": -16.8, "fill": 57, "up": 7.3, "trade": 2.6, "n": 2111}}}
def gaps(s,Dd):
    # Shown only once ALL conditions are complete: the stock is more than 30% below its 52-week high, gapped down 2%+,
    # at least 3 sessions have passed, the gap is still open, and a session has closed higher than the one before it
    # (the first such close is the confirmation). Entry = the open after the confirmation; target = the gap closing.
    # This rule was the best of six tested: average trade +5.1% (US) against +2.5% for buying right after the gap.
    now=ny_now()
    if Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[:-1]
    n=len(Dd)
    if n<300: return []
    c=[x[4] for x in Dd];cur=c[-1]
    for i in range(n-4,n-14,-1):   # gap day: 3 to 12 sessions ago
        pc=c[i-1];g=Dd[i][1]/pc-1
        if g>-0.02 or pc>=0.7*max(c[i-253:i-1]): continue
        k=next((k for k in range(i+3,min(i+11,n)) if c[k]>c[k-1]),None)   # confirmation session
        if k is None or n-1-k>2: return []                                # not confirmed yet, or confirmed too long ago
        if max(x[2] for x in Dd[i:])>=pc: return []                       # gap already closed: target reached
        b='2-4%' if g>-0.04 else '4-7%' if g>-0.07 else '7%+';st=GAP_STATS[MK['id']].get(b)
        if not st: return []
        ref=Dd[k+1][1] if k+1<n else c[k]
        if ref>=pc or cur>=pc: return []
        return [dict(s=s,date=ny_date(Dd[i][0]).isoformat(),conf=ny_date(Dd[k][0]).isoformat(),gap=round(g*100,1),b=b,pc=round(pc,2),ref=round(ref,2),cur=round(cur,2),chg=round((cur/ref-1)*100,1),age=n-1-k,
            low=round(min(x[3] for x in Dd[i:]),2),typ=round(ref*(1+st['dd50']/100),2),deep=round(ref*(1+st['dd75']/100),2),ext=round(ref*(1+st['dd90']/100),2),up=round((pc/cur-1)*100,1))]
    return []
# --- The single best "trader strategy" (study of 13 popular strategies over all history of both markets, Nov 2026).
# Trend-following entries (breakouts, moving-average and MACD crosses) won only 32-46% of trades and did not beat
# simply holding the stocks; light dip-buying (RSI, Bollinger) was no better than holding. The one rule that beat
# holding in both halves of history and in both markets: buy a DEEP fast fall.
# Rule: the close is 25%+ below the highest high of the previous 20 sessions (first such close, no signal in the
# 20 sessions before, no split/data glitch inside the window). Buy the next open, sell at +10%, no stop (every stop
# tested made it worse), sell at the close of session 60 if the target was not reached.
# DIP_STATS: net of 0.2% cost. days = median sessions to the target, al = average losing trade, worst = worst 5% of
# trades, dd50/75/90 = typical / deep / extreme fall after entry, ex = average gain over holding the whole market
# for the same days, up/dn = signal above / below the 200-day average, stop15 = the same rule with a 15% stop.
DIP=dict(depth=0.25,win=20,tgt=0.10,maxd=60,fresh=10)
DIP_STATS={"us": {"n": 5235, "win": 83, "avg": 4.1, "pf": 2.04, "days": 8, "al": -23.0, "worst": -30.9, "ex": 0.7, "dd50": -8.5, "dd75": -21.0, "dd90": -39.1, "since": 2000, "up": {"n": 602, "win": 86, "avg": 4.7, "pf": 2.28}, "dn": {"n": 4633, "win": 83, "avg": 4.0, "pf": 2.01}, "per": [["2000–2007", {"n": 1738, "win": 83, "avg": 3.3, "pf": 1.71}], ["2008–2013", {"n": 1655, "win": 81, "avg": 3.4, "pf": 1.75}], ["2014–2019", {"n": 361, "win": 85, "avg": 5.5, "pf": 3.06}], ["2020–2026", {"n": 1481, "win": 84, "avg": 5.4, "pf": 3.04}]], "stop15": {"win": 65, "avg": 0.8}}, "sa": {"n": 1044, "win": 81, "avg": 4.7, "pf": 2.51, "days": 9, "al": -16.6, "worst": -21.9, "ex": 2.1, "dd50": -8.5, "dd75": -16.4, "dd90": -27.0, "since": 2011, "up": {"n": 167, "win": 81, "avg": 3.9, "pf": 2.01}, "dn": {"n": 877, "win": 81, "avg": 4.8, "pf": 2.63}, "per": [["2011–2013", {"n": 96, "win": 80, "avg": 4.7, "pf": 2.64}], ["2014–2019", {"n": 535, "win": 83, "avg": 5.0, "pf": 2.65}], ["2020–2026", {"n": 413, "win": 80, "avg": 4.2, "pf": 2.31}]], "stop15": {"win": 70, "avg": 2.0}}}
# The comparison behind the choice: [strategy, side (w = with the crowd/trend, c = against it), trades, win %,
# average trade %, average sessions held, profit factor, average gain over holding the market for the same days].
DIP_CMP={"us":[["hi52","w",10290,38,1.2,38,1.36,-0.5],["trend","w",9711,36,0.8,28,1.22,-0.4],["turtle20","w",47707,42,0.9,28,1.28,-0.7],["turtle55","w",23791,42,1.6,51,1.42,-0.9],["golden","w",8431,46,10.5,197,2.6,-2.0],["ma2050","w",31945,43,2.4,54,1.61,-0.7],["macd","w",27073,40,0.5,15,1.23,-0.4],["bbup","w",47096,39,0.3,17,1.12,-0.5],["ma50pb","w",31155,46,0.7,23,1.23,-0.5],["rsi2","c",79104,64,0.2,5,1.23,-0.2],["rsi30","c",17740,69,1.6,18,1.55,0.0],["bbdn","c",25934,70,0.8,12,1.43,-0.1],["deep","c",5235,83,4.1,22,2.04,0.7]],
 "sa":[["hi52","w",2026,37,2.9,35,1.7,1.2],["trend","w",2512,34,1.5,20,1.38,0.4],["turtle20","w",8602,37,1.7,28,1.47,0.0],["turtle55","w",3961,39,3.0,50,1.66,0.5],["golden","w",1887,32,4.4,145,1.49,3.0],["ma2050","w",7104,35,1.8,45,1.41,0.5],["macd","w",4342,34,0.4,15,1.13,0.0],["bbup","w",7532,37,1.4,17,1.49,0.2],["ma50pb","w",4310,40,0.5,20,1.14,0.5],["rsi2","c",14050,58,-0.1,5,0.92,0.1],["rsi30","c",6409,57,-0.4,20,0.89,0.3],["bbdn","c",3925,60,-0.2,13,0.94,0.4],["deep","c",1044,81,4.7,24,2.51,2.1]]}
def dips(s,Dd):
    # Live signals of the rule above from the last DIP['fresh'] closed sessions whose +10% target has not been touched.
    now=ny_now()
    if Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[:-1]
    n=len(Dd)
    if n<300: return []
    c=[x[4] for x in Dd];h=[x[2] for x in Dd];W=DIP['win'];th=DIP['depth'];lim=0.115 if MK['id']=='sa' else 0.6;st=DIP_STATS[MK['id']]
    dep=lambda i:1-c[i]/max(h[i-W:i])
    last=-999;sig=None
    for i in range(n-130,n):
        if dep(i)<th or dep(i-1)>=th: continue
        if any(abs(c[j]/c[j-1]-1)>lim for j in range(i-W,i+1)): continue   # split or data glitch, not a real fall
        if i-last<W: continue
        last=i;sig=i
    if sig is None or n-1-sig>DIP['fresh']: return []
    i=sig;ref=Dd[i+1][1] if i+1<n else c[i]
    if abs(ref/c[i]-1)>lim: return []
    tgt=ref*(1+DIP['tgt']);cur=c[-1]
    if i+1<n and max(h[i+1:])>=tgt: return []   # target already reached
    return [dict(s=s,date=ny_date(Dd[i][0]).isoformat(),hi=round(max(h[i-W:i]),2),depth=round(dep(i)*100,1),sig=round(c[i],2),ref=round(ref,2),cur=round(cur,2),chg=round((cur/ref-1)*100,1),
        tgt=round(tgt,2),up=round((tgt/cur-1)*100,1),age=n-1-i,left=DIP['maxd']-(n-1-i),up200=c[i]>sum(c[i-199:i+1])/200,
        typ=round(ref*(1+st['dd50']/100),2),deep=round(ref*(1+st['dd75']/100),2),ext=round(ref*(1+st['dd90']/100),2))]
# --- "All schools" confluence (study, Nov 2026). Twelve bullish conditions, one per trading school, were scored on
# every stock-day of both markets: trend (Dow / moving averages), Fibonacci retracement, classic support, RSI, MACD,
# Japanese candles, volume (Wyckoff), Bollinger bands, market regime, relative strength, liquidity sweep (smart
# money / ICT) and Ichimoku. Findings: (1) simply counting how many schools agree predicts nothing: the 20-session
# return is the same for 3 schools as for 10, because trend schools and reversal schools contradict each other;
# (2) the one coherent combination that held up in both halves of US history is the pullback every school would
# sign: a strong stock in a rising market (trend + market + relative strength) that pulls back (RSI at or below 40
# and turning up, a 38-79% Fibonacci retracement, a touch of the lower Bollinger band) and sweeps the 10-session low
# before closing back above it. Buy the next open, sell at +8%, no stop (stops made it worse), out at session 40.
# (3) On the Saudi market the same combination LOSES, so nothing is suggested there.
# The live market filters use the market index (weekly) where the study used an equal-weight index of the stocks.
SCH=dict(tgt=0.08,maxd=40,fresh=10,need=('trend','market','relstr','rsi','sweep','fib','boll'))
SCH_NAMES=['trend','fib','support','rsi','macd','candle','volume','boll','market','relstr','sweep','ichimoku']
SCH_STATS={"us": {"on": True, "n": 2372, "win": 69, "avg": 2.1, "pf": 1.79, "days": 18, "al": -8.7, "worst": -15.2, "ex": 0.4, "dd50": -5.1, "dd75": -10.2, "dd90": -17.8, "since": 2000, "per": [["2000–2007", {"n": 635, "win": 67, "avg": 1.6, "pf": 1.5}], ["2008–2013", {"n": 473, "win": 73, "avg": 3.0, "pf": 2.38}], ["2014–2019", {"n": 573, "win": 68, "avg": 2.0, "pf": 1.83}], ["2020–2026", {"n": 691, "win": 70, "avg": 2.1, "pf": 1.74}]], "sc": [["7", {"n": 60, "win": 67, "avg": 0.8, "pf": 1.19}], ["8", {"n": 543, "win": 71, "avg": 2.6, "pf": 2.03}], ["9", {"n": 825, "win": 69, "avg": 2.0, "pf": 1.76}], ["10", {"n": 944, "win": 69, "avg": 2.0, "pf": 1.73}]], "stop8": {"win": 59, "avg": 1.0},
  "count": [[3, 1.1, 56], [4, 1.0, 56], [5, 1.0, 56], [6, 1.0, 56], [7, 1.0, 56], [8, 1.3, 57], [9, 1.4, 58], [10, 1.0, 56]], "base": [1.2, 57]},
 "sa": {"on": False, "n": 260, "win": 57, "avg": -0.6, "pf": 0.87, "days": 16, "al": -10.9, "worst": -20.1, "ex": 0.6, "dd50": -8.1, "dd75": -14.4, "dd90": -22.2, "since": 2011, "per": [["2014–2019", {"n": 97, "win": 62, "avg": 0.1, "pf": 1.03}], ["2020–2026", {"n": 143, "win": 52, "avg": -1.6, "pf": 0.7}]], "sc": [["8", {"n": 88, "win": 59, "avg": 0.2, "pf": 1.06}], ["9", {"n": 84, "win": 58, "avg": -0.4, "pf": 0.92}], ["10", {"n": 77, "win": 53, "avg": -1.6, "pf": 0.71}]], "stop8": {"win": 44, "avg": -1.2},
  "count": [[3, 0.2, 47], [4, 0.5, 48], [5, 0.5, 48], [6, 0.6, 48], [7, 0.5, 48], [8, 0.3, 46], [9, -0.7, 43], [10, -1.8, 42]], "base": [0.3, 47]}}
SPYR={}   # market index: 26-week return per trading week (filled by spy_map)
def schools(s,Dd):
    # Live signals of the confluence above: all SCH['need'] schools true on one of the last SCH['fresh'] closed
    # sessions (first such session in 10), target not touched yet. Each signal lists every school that agreed.
    st=SCH_STATS[MK['id']]
    if not st['on']: return []
    now=ny_now()
    if Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[:-1]
    if len(Dd)<420: return []
    D=Dd[-420:];n=len(D);t=[x[0] for x in D];o=[x[1] for x in D];h=[x[2] for x in D];l=[x[3] for x in D];c=[x[4] for x in D];v=[x[5] for x in D]
    lim=0.115 if MK['id']=='sa' else 0.6
    ag=al=0.0;r=[50.0]*n
    for i in range(1,n):
        ch=c[i]-c[i-1];g=max(ch,0);ls=max(-ch,0)
        if i<=14: ag+=g/14;al+=ls/14
        else: ag=(ag*13+g)/14;al=(al*13+ls)/14
        r[i]=100-100/(1+ag/al) if al>0 else 100.0
    e12=e26=c[0];sg=0.0;hs=[0.0]*n
    for i in range(1,n):
        e12+=2/13*(c[i]-e12);e26+=2/27*(c[i]-e26);m=e12-e26;sg+=2/10*(m-sg);hs[i]=m-sg
    K=5;piv=[(j,l[j]) for j in range(K,n-K) if l[j]==min(l[j-K:j+K+1])]+[(j,h[j]) for j in range(K,n-K) if h[j]==max(h[j-K:j+K+1])]
    sma=lambda i,k:sum(c[i-k+1:i+1])/k
    def bl(i):
        w=c[i-19:i+1];m=sum(w)/20;return m-2*(sum((x-m)**2 for x in w)/20)**.5
    def at(i):
        if any(abs(c[j]/c[j-1]-1)>lim for j in range(i-20,i+1)): return None
        f={};k=wk(t[i]);ma200=sma(i,200)
        f['rsi']=min(r[i],r[i-1],r[i-2])<=40 and r[i]>r[i-1]
        l10=min(l[i-10:i]);f['sweep']=l[i]<l10<c[i]
        if not(f['rsi'] and f['sweep']): return f   # cheap exit: both are required
        f['trend']=c[i]>ma200 and sma(i,50)>ma200
        w=h[i-59:i+1];hi=max(w);am=i-59+w.index(hi);lo=min(l[max(0,am-59):am+1])
        f['fib']=hi/lo-1>=0.15 and am<i-2 and 0.382<=(hi-c[i])/(hi-lo)<=0.786
        f['support']=any(j+10<=i<j+250 and abs(l[i]/p-1)<=0.02 and c[i]>p for j,p in piv)
        f['macd']=(hs[i]>hs[i-1] and hs[i-1]<=hs[i-2] and hs[i]<0) or (hs[i]>0 and hs[i-1]<=0)
        body=abs(c[i]-o[i]);rg=max(h[i]-l[i],1e-9);lw=min(o[i],c[i])-l[i]
        f['candle']=(lw>=2*body and (c[i]-l[i])/rg>=0.66) or (c[i]>o[i] and c[i-1]<o[i-1] and c[i]>=o[i-1] and o[i]<=c[i-1]) or c[i]>h[i-1]
        f['volume']=v[i]>=1.2*sum(v[i-49:i+1])/50 and c[i]>o[i]
        f['boll']=min(l[j]-bl(j) for j in (i-2,i-1,i))<=0 and c[i]>bl(i)
        f['market']=SPY.get(k,-1)>0
        f['relstr']=c[i]/c[i-126]-1>SPYR.get(k,9)
        mid=lambda a,b,q:(max(h[a-q+1:a+1])+min(l[a-q+1:a+1]))/2 if b else 0
        ten=mid(i,1,9);kij=mid(i,1,26);j=i-26
        f['ichimoku']=c[i]>max((mid(j,1,9)+mid(j,1,26))/2,mid(j,1,52)) and ten>=kij
        return f
    last=-99;sig=None
    for i in range(n-45,n):
        f=at(i)
        if not f or not all(f.get(x) for x in SCH['need']) or i-last<10: continue
        last=i;sig=(i,f)
    if not sig or n-1-sig[0]>SCH['fresh']: return []
    i,f=sig;ref=o[i+1] if i+1<n else c[i]
    if abs(ref/c[i]-1)>lim: return []
    tgt=ref*(1+SCH['tgt']);cur=c[-1]
    if i+1<n and max(h[i+1:])>=tgt: return []
    ok=[x for x in SCH_NAMES if f.get(x)]
    return [dict(s=s,date=ny_date(t[i]).isoformat(),sig=round(c[i],2),ref=round(ref,2),cur=round(cur,2),chg=round((cur/ref-1)*100,1),tgt=round(tgt,2),up=round((tgt/cur-1)*100,1),
        age=n-1-i,left=SCH['maxd']-(n-1-i),ok=ok,cnt=len(ok),rsi=round(r[i]),low=round(l[i],2),
        typ=round(ref*(1+st['dd50']/100),2),deep=round(ref*(1+st['dd75']/100),2),ext=round(ref*(1+st['dd90']/100),2))]
PAT_STATS={"us": {"d": {"falling_wedge": {"n": 573, "far": 81, "stopd": 19, "rew": 3.9, "risk": 5.3, "exp": 1.93}, "down_channel": {"n": 1065, "far": 54, "stopd": 41, "rew": 11.2, "risk": 6.0, "exp": 3.0}}, "h4": {"falling_wedge": {"n": 68, "far": 71, "stopd": 29, "rew": 2.9, "risk": 2.9, "exp": 1.39}, "down_channel": {"n": 133, "far": 47, "stopd": 50, "rew": 7.9, "risk": 3.3, "exp": 1.92}}, "h1": {"falling_wedge": {"n": 198, "far": 79, "stopd": 21, "rew": 1.6, "risk": 1.9, "exp": 0.79}, "down_channel": {"n": 446, "far": 56, "stopd": 43, "rew": 4.0, "risk": 1.8, "exp": 1.22}}}, "sa": {"d": {"falling_wedge": {"n": 142, "far": 73, "stopd": 27, "rew": 3.7, "risk": 4.8, "exp": 1.31}, "down_channel": {"n": 304, "far": 52, "stopd": 44, "rew": 10.4, "risk": 6.2, "exp": 3.03}}, "h4": {"falling_wedge": {"n": 65, "far": 60, "stopd": 40, "rew": 2.9, "risk": 3.1, "exp": 0.49}, "down_channel": {"n": 119, "far": 57, "stopd": 42, "rew": 5.9, "risk": 3.5, "exp": 2.05}}, "h1": {"falling_wedge": {"n": 138, "far": 72, "stopd": 28, "rew": 1.2, "risk": 2.2, "exp": 0.23}, "down_channel": {"n": 268, "far": 46, "stopd": 50, "rew": 4.3, "risk": 2.2, "exp": 1.13}}}}
PAT_ALL={"us": {"d": {"n": 16713, "far": 39, "stopd": 43, "exp": 0.16}, "h4": {"n": 1764, "far": 37, "stopd": 50, "exp": 0.04}, "h1": {"n": 5713, "far": 41, "stopd": 45, "exp": -0.03}}, "sa": {"d": {"n": 2104, "far": 41, "stopd": 46, "exp": 0.11}, "h4": {"n": 761, "far": 38, "stopd": 53, "exp": 0.04}, "h1": {"n": 1995, "far": 40, "stopd": 47, "exp": -0.05}}}
# per timeframe: line-fit tolerance, breakout margin, minimum slope to call a line falling, minimum width,
# and how many closed bars back a "returned inside" signal still counts as fresh
PCFG={'d':dict(tol=0.025,brk=0.01,F=0.03,wmin=0.02,fresh=6),'h4':dict(tol=0.02,brk=0.005,F=0.03,wmin=0.02,fresh=4),'h1':dict(tol=0.015,brk=0.004,F=0.02,wmin=0.012,fresh=7)}
# --- Pullback from the peak (study, Nov 2026). Question tested: does each stock repeat a "signature" fall (a fixed or
# near-fixed % drop) before it reverses? Answer: no. Out of sample, 25% of falls end within 15% of the stock's own
# median fall, against 24% for a memoryless random process; the stock's own median predicts the next fall no better
# than one number for all stocks; and at a given absolute depth it makes no difference whether that depth equals
# the stock's usual fall. What does matter is absolute depth together with trend: on US history a first close 12%
# or more below the swing high (8% zigzag) while the close is still above its 200-day average beat the equal-weight
# market by about 1% over 20 sessions in every period since 1980. Rule kept: buy the next open, +8% target, -8%
# stop, out at session 40. Hourly and 4-hour versions (2 years of data) showed no edge of their own after costs:
# small intraday falls of 3-8% lose, and only falls of 12%+ (the daily rule again) are positive. On the Saudi
# market the rule loses with a stop, so nothing is suggested there. Shown in its own tab, not in the trade blotter.
PB=dict(th=0.08,dep=0.12,cap=0.22,tgt=0.08,stop=0.08,maxd=40,fresh=5)
PB_STATS={'us':dict(on=True,n=17249,win=58,avg=1.17,pf=1.35,ex=0.33,ex20=0.95,t=5.1,dd50=-8.4,dd75=-16.2,since=1980,per=[['1980–1999',dict(n=5162,win=58,avg=1.12,pf=1.33,ex=0.94)],['2000–2007',dict(n=3841,win=57,avg=0.96,pf=1.28,ex=0.85)],['2008–2013',dict(n=2394,win=60,avg=1.45,pf=1.45,ex=0.83)],['2014–2019',dict(n=1459,win=61,avg=1.54,pf=1.51,ex=0.48)],['2020–2026',dict(n=4052,win=58,avg=1.16,pf=1.34,ex=1.28)]],sig=[25.4,23.6]),
          'sa':dict(on=False,n=3323,win=50,avg=-0.23,pf=0.95,ex=0.52,t=1.6,dd50=-9.6,dd75=-17.2,since=2008,per=[['2008–2013',dict(n=683,win=47,avg=-0.80,pf=0.83,ex=-0.60)],['2014–2019',dict(n=891,win=52,avg=-0.02,pf=1.00,ex=0.74)],['2020–2026',dict(n=1744,win=50,avg=-0.11,pf=0.97,ex=0.85)]],sig=[23.2,22.5])}
# Per timeframe, stocks above the daily 200-day average: [fall from peak, cases, win % (equal target and stop), excess
# over the market after costs %, t-stat, first half, second half]. Daily horizon 20 sessions; 4h 20 bars; 1h 35 bars.
PB_TF={'us':{'d':[['4–8%',48790,55,-0.08,-0.8,None,None],['8–12%',47042,56,0.46,3.2,None,None],['12–16%',18435,58,0.88,5.9,None,None],['16–22%',6678,59,1.86,5.9,None,None]],
             'h4':[['5–8%',8266,51,0.17,1.1,0.68,-0.22],['8–12%',3963,53,0.21,0.7,1.1,-0.34],['12–16%',1033,53,1.1,0.8,1.58,0.81],['16%+',402,55,0.76,0.9,1.36,0.51]],
             'h1':[['3–5%',27529,50,-0.14,-0.7,-0.09,-0.2],['5–8%',14378,52,0.08,0.7,0.0,0.16],['8–12%',4734,52,0.18,1.0,-0.06,0.41],['12%+',1101,53,0.75,2.0,0.57,0.93]]},
       'sa':{'d':[['4–8%',5759,51,0.35,0.0,None,None],['8–12%',6691,50,0.11,0.6,None,None],['12–16%',3211,51,0.35,1.3,None,None],['16–22%',1565,51,2.04,1.1,None,None]],
             'h4':[['5–8%',1955,46,1.8,0.9,4.41,0.25],['8–12%',921,44,0.65,0.9,0.12,0.93],['12–16%',200,40,-0.87,-0.3,0.41,-1.34],['16%+',70,57,-0.17,0.6,None,-0.63]],
             'h1':[['3–5%',5806,43,-0.58,-1.1,-0.77,-0.39],['5–8%',3246,44,1.09,1.3,2.42,-0.18],['8–12%',943,42,-0.35,-0.3,-0.86,0.1],['12%+',148,47,4.21,0.5,11.14,-2.18]]}}
def pullbacks(s,Dd):
    # Live signals of the rule above from the last PB['fresh'] closed sessions whose target and stop are both untouched.
    if not PB_STATS[MK['id']]['on']: return []
    now=ny_now()
    if Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[:-1]
    Dd=Dd[-700:];n=len(Dd)
    if n<300: return []
    o=[x[1] for x in Dd];h=[x[2] for x in Dd];l=[x[3] for x in Dd];c=[x[4] for x in Dd];th=PB['th']
    ma=lambda i:sum(c[i-199:i+1])/200
    trend=1;H=h[0];Hi=0;L=l[0];fired=False;sig=None
    for i in range(1,n):
        if abs(c[i]/c[i-1]-1)>0.5: trend=1;H=h[i];Hi=i;fired=False;continue   # split or data glitch
        if trend==1:
            if h[i]>=H: H=h[i];Hi=i;fired=False
            elif l[i]<=H*(1-th): trend=-1;L=l[i]
        else:
            if l[i]<=L: L=l[i]
            elif h[i]>=L*(1+th): trend=1;H=h[i];Hi=i;fired=False;continue
        if fired or i<260: continue
        dep=1-c[i]/H
        if dep<PB['dep']: continue
        fired=True
        if dep<PB['cap'] and c[i]>ma(i): sig=(i,H,Hi,dep)
    if sig is None or n-1-sig[0]>PB['fresh']: return []
    i,H,Hi,dep=sig;ref=o[i+1] if i+1<n else c[i];tgt=ref*(1+PB['tgt']);stop=ref*(1-PB['stop']);cur=c[-1]
    if i+1<n and (max(h[i+1:])>=tgt or min(l[i+1:])<=stop): return []
    a0=n-120
    return [dict(s=s,date=ny_date(Dd[i][0]).isoformat(),hi=round(H,2),hidate=ny_date(Dd[Hi][0]).isoformat(),depth=round(dep*100,1),sig=round(c[i],2),ref=round(ref,2),cur=round(cur,2),chg=round((cur/ref-1)*100,1),
        tgt=round(tgt,2),stop=round(stop,2),age=n-1-i,left=PB['maxd']-(n-1-i),ma=round(ma(n-1),2),vl=PB['fresh']-(n-1-i),vu='s',
        chart=[[round(o[j],2),round(h[j],2),round(l[j],2),round(c[j],2)] for j in range(a0,n)],mal=[round(ma(j),2) for j in range(a0,n)],pk=[max(Hi-a0,0),round(H,2)],sg=i-a0)]
# --- Trend trap: an ascending trendline is broken (a close below it) and within 5 sessions the price closes back
# above it. Studied on every US stock since 1980 (see TL_STATS). Daily only: the 1-hour version loses money.
TL=dict(K=5,tol=0.012,brk=0.004,R=5,minspan=30,maxspan=260,stale=90,fresh=3,rr=2.0,maxd=40,buf=0.002,clear=0.01)   # clear: the reclaiming candle must close at least this far above the line
# Stats below use point-in-time index membership (who was in the S&P 500 on the signal day, from github.com/fja05680/sp500).
# 67% of member-years have prices; companies that were delisted are still missing, so the true numbers are a little lower.
TL_STATS=dict(pit=True,n=8761,nall=35634,back=45,back25=65,win=43,avg=0.66,pf=1.20,days=14,old=dict(win=44,avg=0.94,pf=1.28),gone=dict(n=1331,win=40,avg=0.22,pf=1.06),weak=dict(n=14279,win=40,avg=0.32,pf=1.16),since=1980,ex=dict(sig=0.28,brk=0.65,touch=0.48),
    recent=dict(n=3596,win=44,avg=0.89,pf=1.28,ex=0.25,since=2017),
    per=[['1996–2007',2693,42,0.56,0.41],['2008–2016',2472,44,0.45,0.18],['2017–2026',3596,44,0.89,0.25]],
    tf=[['يومي',35634,45,42,0.63,1.25,'منذ 1980'],['4 ساعات',3474,39,40,0.26,1.12,'سنتان'],['ساعة',10137,35,38,-0.10,0.92,'سنتان']],
    rob=[1.18,1.27],model=dict(all=1.24,top=1.33,wtop=47))
def tlines(s,Dd):
    now=ny_now()
    if Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[:-1]
    Dd=Dd[-520:];n=len(Dd)
    if n<300: return []
    o=[x[1] for x in Dd];h=[x[2] for x in Dd];l=[x[3] for x in Dd];c=[x[4] for x in Dd];K=TL['K'];tol=TL['tol'];PL=[];line=None;st=None;sig=None
    def best(i):
        bst=None
        for bi in range(len(PL)-1,max(len(PL)-4,0),-1):
            xb,pb=PL[bi]
            for ai in range(bi-1,max(bi-11,-1),-1):
                xa,pa=PL[ai]
                if i-xa>TL['maxspan']: break
                if i-xa<TL['minspan'] or xb-xa<K*2 or pb<=pa: continue
                m=(pb-pa)/(xb-xa);b=pa-m*xa
                if not c[i]>b+m*i or any(l[x]<(b+m*x)*(1-tol) for x in range(xa,i+1)): continue
                T=[(x,p) for x,p in PL[ai:] if abs(p-(b+m*x))<=tol*(b+m*x)];key=(len(T),i-xa)
                if bst is None or key>bst[0]: bst=(key,dict(m=m,b=b,xa=xa,T=T,last=T[-1][0],born=i))
        return bst and bst[1]
    for i in range(2*K,n):
        j=i-K
        if l[j]==min(l[j-K:j+K+1]):
            PL.append((j,l[j]))
            if st is None:
                nl=best(i)
                if nl: line=nl
        if line is None: continue
        y=line['b']+line['m']*i
        if st is None:
            if i-line['last']>TL['stale'] or y<=0: line=None
            elif c[i]<y*(1-TL['brk']) and i>line['born']: st=(i,l[i])
        else:
            i0,ext=st;ext=min(ext,l[i]);st=(i0,ext)
            if c[i]>y: sig=(i,i0,ext,line);line=None;st=None
            elif i-i0>=TL['R']: line=None;st=None
    if sig is None or n-1-sig[0]>TL['fresh']: return []
    i,i0,ext,L=sig;clr=c[i]/(L['b']+L['m']*i)-1
    if clr<TL['clear']: return []
    ref=o[i+1] if i+1<n else c[i];risk=1-ext/ref+TL['buf']
    if not 0.003<risk<=0.15: return []
    stop=ref*(1-risk);tgt=ref*(1+TL['rr']*risk);cur=c[-1]
    if i+1<n and (max(h[i+1:])>=tgt or min(l[i+1:])<=stop): return []
    ln=lambda x:L['b']+L['m']*x;a0=max(0,L['xa']-8,n-170);r=lambda v:round(v,2);xs=max(L['xa'],a0)
    return [dict(s=s,date=ny_date(Dd[i][0]).isoformat(),bdate=ny_date(Dd[i0][0]).isoformat(),ref=r(ref),cur=r(cur),chg=round((cur/ref-1)*100,1),stop=r(stop),tgt=r(tgt),rew=round(TL['rr']*risk*100,1),risk=round(risk*100,1),
        touches=len(L['T']),clr=round(clr*100,1),span=i-L['xa'],below=i-i0,depth=round((1-ext/ln(i0))*100,1),age=n-1-i,left=TL['maxd']-(n-1-i),vl=TL['fresh']-(n-1-i),vu='s',
        geo=dict(bars=[[r(o[k]),r(h[k]),r(l[k]),r(c[k])] for k in range(a0,n)],line=[[xs-a0,r(ln(xs))],[n-1-a0,r(ln(n-1))]],T=[[x-a0,r(p)] for x,p in L['T'] if x>=a0],brk=[i0-a0,r(ext)],ret=i-a0))]
# --- Mujtaba's theory (the owner's own pattern): a falling line drawn on the small bounces of the last 220 sessions;
# every daily close above it, after the price sat below it, is a buy point. Studied on about 4,800 US stocks and FX
# pairs (lines drawn from the past only, 42,814 breaks). What separates the breaks that worked: the break is calm
# (no huge candle, gap, volume or run-up) and the S&P 500 is below its 200-day average. See MJ_STATS.
MJ=dict(W=220,K=2,tol=0.25,touch=6,sep=40,fresh=2,near=8.0,strong=2)
MJ_STATS=dict(n=42814,win=51.7,avg=0.51,calm=dict(n=29555,win=53.4,avg=0.85),wild=dict(n=13259,win=48.0,avg=-0.25),A=dict(n=9274,win=56.6,avg=2.12),B=dict(n=20202,win=51.9,avg=0.27),
    third=dict(n=11591,win=52.0),none=dict(n=9391,win=52.0),strongmove=37,random=51)
def _mjline(o,h,l,c,e):
    """falling line on the small bounces of the W bars before bar e (bar e itself is not used)"""
    W=MJ['W'];a=e-W
    if a<1: return None
    hw=h[a:e];lw=l[a:e];cw=c[a:e]
    if sum(cw[:60])<=sum(cw[-60:]) or max(abs(cw[k]/cw[k-1]-1) for k in range(1,W))>0.25: return None
    rng=sorted(hw[k]-lw[k] for k in range(W))[W//2]
    if rng<=0: return None
    K=MJ['K'];P=[]
    for j in range(K,W-K-1):
        if hw[j]==max(hw[j-K:j+K+1]): P.append((j,hw[j]))
        if lw[j]==min(lw[j-K:j+K+1]): P.append((j,lw[j]))
    if len(P)<12: return None
    tol=MJ['tol']*rng;C=[]
    for ai in range(len(P)):
        xa,pa=P[ai]
        for bi in range(ai+1,len(P)):
            xb,pb=P[bi]
            if xb-xa<MJ['sep'] or pb>=pa: continue
            m=(pb-pa)/(xb-xa);b=pa-m*xa;nt=sum(1 for x,p in P if abs(p-(b+m*x))<=tol)
            if nt>=MJ['touch']: C.append((nt,m,b))
    C.sort(key=lambda x:-x[0]);best=None
    for nt,m,b in C[:8]:
        ln=lambda x,m=m,b=b:b+m*x
        if ln(W+1)<=0 or any(cw[W-k]>=ln(W-k) for k in (1,2,3)): continue
        Bk=[];u=1   # earlier breaks above this line: (bar, rise, strong move then back under the line)
        while u<W:
            if cw[u]>ln(u) and cw[u-1]<=ln(u-1):
                v=u+1
                while v<W and cw[v]>=ln(v): v+=1
                top=max(hw[u:v]);Bk.append((u,top/cw[u]-1,(top-cw[u])/rng>=3 and v<W and v-u>=3));u=v
            else: u+=1
        key=(sum(1 for x in Bk if x[2]),nt)
        if best is None or key>best[0]: best=(key,dict(m=m,b=b,a=a,rng=rng,Bk=Bk,T=[(x,p) for x,p in P if abs(p-(b+m*x))<=tol]))
    return best and best[1]
def mujtaba(s,Dd,fx=False,tf='d'):
    # fx: a currency pair (bars start at their timestamp; the bar still forming is dropped). tf: 'd', 'h4' or 'h1'.
    if fx:
        import time
        if Dd and time.time()-Dd[-1][0]<{'h1':3600,'h4':14400,'d':86400}[tf]: Dd=Dd[:-1]
    else:
        now=ny_now()
        if Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[:-1]
    W=MJ['W'];Dd=Dd[-(W+30):];n=len(Dd)
    if n<W+10 or (not fx and Dd[-1][4]<5): return []
    o=[x[1] for x in Dd];h=[x[2] for x in Dd];l=[x[3] for x in Dd];c=[x[4] for x in Dd];v=[x[5] for x in Dd];r=(lambda x:float(f'{x:.5g}')) if fx else (lambda x:round(x,2));r1=lambda x:round(x,1)
    when=lambda ts:d.datetime.fromtimestamp(ts,d.timezone(d.timedelta(hours=3))).strftime('%Y-%m-%d %H:%M') if fx else ny_date(ts).isoformat()
    def pack(L,state,e=None):
        a=L['a'];rng=L['rng'];ln=lambda x:L['b']+L['m']*(x-a);a0=max(a,n-170);T=sorted({x for x,p in L['T']})
        strong=[x for x in L['Bk'] if x[2]]
        d=dict(s=s,tf=tf,state=state,cur=r(c[-1]),line=r(ln(n-1)),next=r(ln(n)),dist=r1((c[-1]/ln(n-1)-1)*100),touches=len(T),strong=len(strong),weak=len(L['Bk'])-len(strong),moves=[round(x[1]*100) for x in strong],
            geo=dict(bars=[[r(o[k]),r(h[k]),r(l[k]),r(c[k])] for k in range(a0,n)],line=[[0,r(ln(a0))],[n-1-a0+5,r(ln(n+4))]],T=[[x+a-a0,r(p)] for x,p in L['T'] if x+a>=a0],B=[[x[0]+a-a0,round(x[1]*100),1 if x[2] else 0] for x in L['Bk'] if x[0]+a>=a0],e=None if e is None else e-a0))
        return d
    for e in range(n-1,n-2-MJ['fresh'],-1):     # a break in the last sessions
        if not c[e]>c[e-1]: continue
        L=_mjline(o,h,l,c,e)
        if not L: continue
        a=L['a'];rng=L['rng'];ln=lambda x:L['b']+L['m']*(x-a)
        if not(c[e]>ln(e) and c[-1]>ln(n-1)): continue
        av=sum(v[e-20:e])/20;F=dict(ex=(c[e]-ln(e))/rng,cr=(h[e]-l[e])/rng,gap=(o[e]-c[e-1])/rng,vr=v[e]/av if av else 1,up5=(c[e]-c[e-5])/rng,tight=(max(h[e-10:e])-min(l[e-10:e]))/rng,depth=max((ln(k)-c[k])/rng for k in range(e-20,e)))
        fails=[t_ for ok,t_ in ((F['ex']<1.5,'الإغلاق بعيد جداً فوق الخط'),(F['cr']<2.5,'شمعة الكسر كبيرة جداً'),(F['gap']<1,'فجوة افتتاح كبيرة'),(F['vr']<2.5,'حجم التداول انفجاري'),(F['up5']<4,'صعود حاد في 5 أيام قبل الكسر'),(F['tight']<7,'المنطقة قبل الكسر واسعة'),(F['depth']>=1,'السعر لم ينزل تحت الخط كفاية'),(F['depth']<6,'السعر كان بعيداً جداً تحت الخط')) if not ok]
        ref=o[e+1] if e+1<n else c[e];R=rng/c[e];tgt=ref*(1+2*R);stop=ref*(1-2*R)
        if e+1<n and (max(h[e+1:])>=tgt or min(l[e+1:])<=stop): continue
        x=pack(L,'buy',e);x.update(date=when(Dd[e][0]),age=n-1-e,ref=r(ref),tgt=r(tgt),stop=r(stop),move=round(200*R,2),calm=not fails,fails=fails,f={k:r1(q) for k,q in F.items()})
        return [x]
    L=_mjline(o,h,l,c,n)                         # still under the line: wait for the break
    if not L: return []
    x=pack(L,'wait')
    if x['strong']<MJ['strong'] or x['dist']<-MJ['near'] or x['dist']>=0: return []
    return [x]
# --- Mujtaba's theory on currencies: the same line and break rules on 28 pairs, on the day, 4-hour and 1-hour charts.
# Studied 2026-11-21 (hourly data covers about two years): no timeframe beats a coin flip by a reliable margin, see MJ_FX.
FX_PAIRS='EURUSD GBPUSD USDJPY USDCHF AUDUSD NZDUSD USDCAD EURGBP EURJPY EURCHF EURAUD EURNZD EURCAD GBPJPY GBPCHF GBPAUD GBPNZD GBPCAD AUDJPY AUDCHF AUDNZD AUDCAD NZDJPY NZDCHF NZDCAD CADJPY CADCHF CHFJPY'.split()
MJ_FX=dict(d=dict(n=909,win=50.6,calm=dict(n=502,win=52.0),wild=dict(n=407,win=48.9),since=1999),h4=dict(n=398,win=50.8,calm=dict(n=287,win=50.9),wild=dict(n=111,win=50.5),since=2025),h1=dict(n=1637,win=48.7,calm=dict(n=1210,win=48.3),wild=dict(n=427,win=50.1),since=2024))
MJ_TF=dict(h4=dict(n=1578,win=50.5,calm=dict(n=961,win=49.5)),h1=dict(n=8116,win=48.7,calm=dict(n=3796,win=48.9)))   # S&P 500 stocks on the intraday charts, 2025-2026
def _fxbars(p,iv,days):
    import time
    for _ in range(3):
        try:
            now=int(time.time());u=f"https://query1.finance.yahoo.com/v8/finance/chart/{p}=X?period1={now-days*86400}&period2={now}&interval={iv}"
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40))['chart']['result'][0];q=r['indicators']['quote'][0]
            return [(a,o,h,l,c,0) for a,o,h,l,c in zip(r['timestamp'],q['open'],q['high'],q['low'],q['close']) if o and h and l and c and h>l]
        except Exception: pass
    return None
def forex():
    def one(p):
        nm=p[:3]+'/'+p[3:];out=[];D1=_fxbars(p,'1d',500);H1=_fxbars(p,'1h',75)
        if D1: out+=mujtaba(nm,D1,True,'d')
        if H1:
            out+=mujtaba(nm,H1,True,'h1');W={}
            for a,o,h,l,c,v in H1:
                k=a//14400
                if k in W: x=W[k];W[k]=(x[0],x[1],max(x[2],h),min(x[3],l),c,0)
                else: W[k]=(k*14400,o,h,l,c,0)
            out+=mujtaba(nm,[W[k] for k in sorted(W)],True,'h4')
        if H1:   # Yahoo's daily currency close can differ from the last traded price: show the latest hourly close
            px=H1[-1][4]
            for x in out:
                if x['tf']=='d': x['cur']=float(f'{px:.5g}');x['dist']=round((px/x['line']-1)*100,1)
            out=[x for x in out if not(x['state']=='wait' and x['dist']>=0)]
        return out,bool(D1 and H1)
    with cf.ThreadPoolExecutor(8) as ex: res=list(ex.map(one,FX_PAIRS))
    L=[x for r in res for x in r[0]];L.sort(key=lambda x:(x['state']!='buy',not x.get('calm',True),-x['dist']))
    return dict(list=L,stats=MJ_FX,ok=sum(1 for r in res if r[1]),n=len(FX_PAIRS),at=d.datetime.now(d.timezone(d.timedelta(hours=3))).strftime('%Y-%m-%d %H:%M'))
# --- Launch line (the owner's idea, 2026-11-21): circle the bottoms a big rise started from (8 daily ranges or more), draw
# the line through them and extend it; when the price comes back to the line, buy. Studied on liquid US stocks over 12
# years (line drawn from the past only): 11,651 returns to the line, 51.0% worked, a coin flip. Shown as unproven.
LP=dict(big=8.0,look=750,tol=0.5,life=250,near=6.0,fresh=2)
LP_STATS=dict(n=11651,win=51.0,p2=dict(n=8696,win=51.4),p3=dict(n=2486,win=49.5),p4=dict(n=469,win=51.6),up=dict(n=7206,win=52.7),dn=dict(n=4445,win=48.2),again=32)
def launch(s,Dd):
    now=ny_now()
    if Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[:-1]
    Dd=Dd[-1300:];n=len(Dd)
    if n<600 or Dd[-1][4]<5: return []
    o=[x[1] for x in Dd];h=[x[2] for x in Dd];l=[x[3] for x in Dd];c=[x[4] for x in Dd];r=lambda x:round(x,2)
    dr=[(h[k]-l[k])/c[k] for k in range(n)];R=[0.0]*n;med=0.0
    for i in range(250,n):
        if i==250 or i%20==0: med=sorted(dr[i-250:i+1])[125]
        R[i]=med
    lows=[];d=0;hi=h[250];hx=250;lo=l[250];lx=250;line=None;armed=False;touch=None
    for i in range(251,n):
        if R[i]<0.006: continue
        thr=LP['big']*R[i];rng=R[i]*c[i];new=False
        if d>=0 and h[i]>hi: hi=h[i];hx=i
        if d<=0 and l[i]<lo: lo=l[i];lx=i
        if d>=0 and l[i]<=hi*(1-thr) and hx<i: d=-1;lo=l[i];lx=i
        elif d<=0 and h[i]>=lo*(1+thr) and lx<i: lows.append((lx,lo));d=1;hi=h[i];hx=i;new=True
        if new and len(lows)>=2:
            k=lows[-1];best=None;cand=[q for q in lows[:-1] if 20<=k[0]-q[0]<=LP['look']][-8:]
            for j in cand:
                m=(k[1]-j[1])/(k[0]-j[0]);b=k[1]-m*k[0]
                if any(c[x]<b+m*x-rng for x in range(j[0],i+1)): continue       # the line sits under the price between its points
                on=[q for q in cand+[k] if abs(q[1]-(b+m*q[0]))<=LP['tol']*rng];key=(len(on),j[0])
                if best is None or key>best[0]: best=(key,m,b,on)
            line=None if best is None else dict(m=best[1],b=best[2],pts=best[3],born=i);armed=False;touch=None
        if line is None: continue
        y=line['b']+line['m']*i
        if i-line['born']>LP['life'] or y<=0 or c[i]<y-1.5*rng: line=None;continue
        if not armed:
            if c[i]>y+2*rng and i>line['born']: armed=True
            continue
        if l[i]<=y+0.3*rng: touch=(i,line);line=None
    L=None;e=None
    if touch and n-1-touch[0]<=LP['fresh']: e,L=touch;state='buy'
    elif line is not None and armed: L=line;state='wait'
    if L is None: return []
    ln=lambda x:L['b']+L['m']*x;dist=(c[-1]/ln(n-1)-1)*100
    if state=='wait' and not 0<dist<=LP['near']: return []
    a0=max(0,L['pts'][0][0]-20);st=max(1,-(-(n-a0)//260));G=[];g=lambda x:(x-a0)//st
    for k in range(a0,n,st): G.append([r(o[k]),r(max(h[k:k+st])),r(min(l[k:k+st])),r(c[min(n-1,k+st-1)])])
    x=dict(s=s,state=state,cur=r(c[-1]),line=r(ln(n-1)),next=r(ln(n)),dist=round(dist,1),npts=len(L['pts']),slope=round(L['m']*250/c[-1]*100),
        geo=dict(bars=G,line=[[0,r(ln(a0))],[len(G)+4,r(ln(a0+(len(G)+4)*st))]],T=[[g(p[0]),r(p[1])] for p in L['pts']],B=[],e=None if e is None else g(e),big=1,step=st))
    if state=='buy':
        ref=o[e+1] if e+1<n else c[e];Rr=R[e];tgt=ref*(1+2*Rr);stop=ref*(1-2*Rr)
        if e+1<n and (max(h[e+1:])>=tgt or min(l[e+1:])<=stop): return []
        x.update(date=ny_date(Dd[e][0]).isoformat(),ref=r(ref),tgt=r(tgt),stop=r(stop),move=round(200*Rr,1))
    return [x]
# --- Pattern trap: a narrowing pattern (falling wedge or a triangle) closes below its lower line and within 5 sessions
# closes back inside. On US stocks since 1980 the next break was upward 63% of the time (see PT_STATS). The other
# shapes (channels, rectangles, rising wedge, broadening) do not show this and are not listed.
PT=dict(K=5,tol=0.025,brk=0.01,F=0.03,R=5,fresh=3,rr=2.0,maxd=40,buf=0.002)
PT_TYPES=('falling_wedge','sym_triangle','desc_triangle','asc_triangle')
PT_STATS=dict(pit=True,n=1533,opp=61,win=43,avg=0.82,pf=1.31,since=1996,back=35,exall=0.24,exrecent=-0.13,old=dict(win=45,avg=1.08,pf=1.41),
    typ=[['falling_wedge',499,74,47,1.67,1.59],['sym_triangle',382,66,43,0.71,1.23],['desc_triangle',757,64,45,1.00,1.39],['asc_triangle',874,56,47,1.26,1.53]],
    other=[['قناة هابطة',525,54],['مستطيل',1080,40],['وتد صاعد',1292,37],['قناة صاعدة',1624,20],['نمط متّسع',3876,13]],
    per=[['1996–2007',463,60,42,0.80,0.51],['2008–2016',430,63,45,0.65,0.51],['2017–2026',640,60,42,0.96,-0.13]])
def ptraps(s,Dd):
    now=ny_now()
    if Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[-461:-1]
    else: Dd=Dd[-460:]
    n=len(Dd)
    if n<300: return []
    K=PT['K'];F=PT['F'];o=[x[1] for x in Dd];h=[x[2] for x in Dd];l=[x[3] for x in Dd];c=[x[4] for x in Dd];PH=[];PL=[];pat=None;st=None;sig=None
    def fit(P):
        k=len(P);mx=sum(p[0] for p in P)/k;my=sum(p[1] for p in P)/k;sxx=sum((p[0]-mx)**2 for p in P)
        m=sum((p[0]-mx)*(p[1]-my) for p in P)/sxx;b=my-m*mx
        return m,b,max(abs(p[1]-(m*p[0]+b))/p[1] for p in P)
    def typ(cu,cl,w0,w1):
        fu=abs(cu)<F;fl=abs(cl)<F
        if fu and fl: return 'rect'
        if cu<=-F and cl>=F: return 'sym_triangle'
        if fu and cl>=F: return 'asc_triangle'
        if cu<=-F and fl: return 'desc_triangle'
        if cu<=-F and cl<=-F and w1<0.7*w0: return 'falling_wedge'
        return 'other'
    for i in range(K*2,n):
        j=i-K;newp=False
        if h[j]==max(h[j-K:j+K+1]): PH.append((j,h[j]));newp=True
        if l[j]==min(l[j-K:j+K+1]): PL.append((j,l[j]));newp=True
        if st is None and newp and len(PH)>=3 and len(PL)>=3:
            A=PH[-3:];B=PL[-3:];x0=min(A[0][0],B[0][0]);pat=None
            if 25<=i-x0<=150:
                mu,bu,du=fit(A);ml,bl,dl=fit(B)
                if du<=PT['tol'] and dl<=PT['tol']:
                    u0,u1,l0,l1=mu*x0+bu,mu*i+bu,ml*x0+bl,ml*i+bl
                    if min(u0,u1,l0,l1)>0 and u1>l1 and u0>l0:
                        mid=(u0+l0)/2;w0=(u0-l0)/mid;w1=(u1-l1)/mid
                        if w1>=0.02 and w0<=0.6 and l1<c[i]<u1: pat=dict(typ=typ((u1-u0)/mid,(l1-l0)/mid,w0,w1),mu=mu,bu=bu,ml=ml,bl=bl,born=i,x0=x0,A=A,B=B)
        if pat is None: continue
        u=pat['bu']+pat['mu']*i;lo=pat['bl']+pat['ml']*i
        if st is None:
            if i-pat['born']>40 or u<=lo: pat=None
            elif i>pat['born'] and c[i]<lo*(1-PT['brk']): st=(-1,i,l[i])
            elif i>pat['born'] and c[i]>u*(1+PT['brk']): st=(1,i,h[i])
        else:
            sd,i0,ext=st;ext=min(ext,l[i]) if sd<0 else max(ext,h[i]);st=(sd,i0,ext)
            if (sd<0 and c[i]>lo) or (sd>0 and c[i]<u):
                if sd<0 and pat['typ'] in PT_TYPES: sig=(i,i0,ext,pat)
                pat=None;st=None
            elif i-i0>=PT['R']: pat=None;st=None
    if sig is None or n-1-sig[0]>PT['fresh']: return []
    i,i0,ext,P=sig;ref=o[i+1] if i+1<n else c[i];risk=1-ext/ref+PT['buf']
    if not 0.003<risk<=0.2: return []
    stop=ref*(1-risk);tgt=ref*(1+PT['rr']*risk);cur=c[-1]
    if i+1<n and (max(h[i+1:])>=tgt or min(l[i+1:])<=stop): return []
    U=lambda x:P['bu']+P['mu']*x;Lo=lambda x:P['bl']+P['ml']*x;a0=max(0,P['x0']-6,n-170);r=lambda v:round(v,2);xs=max(P['x0'],a0)
    return [dict(s=s,typ=P['typ'],date=ny_date(Dd[i][0]).isoformat(),bdate=ny_date(Dd[i0][0]).isoformat(),ref=r(ref),cur=r(cur),chg=round((cur/ref-1)*100,1),stop=r(stop),tgt=r(tgt),rew=round(PT['rr']*risk*100,1),risk=round(risk*100,1),
        span=i-P['x0'],below=i-i0,depth=round((1-ext/Lo(i0))*100,1),upper=r(U(n-1)),age=n-1-i,left=PT['maxd']-(n-1-i),vl=PT['fresh']-(n-1-i),vu='s',
        geo=dict(bars=[[r(o[k]),r(h[k]),r(l[k]),r(c[k])] for k in range(a0,n)],up=[[xs-a0,r(U(xs))],[n-1-a0,r(U(n-1))]],lo=[[xs-a0,r(Lo(xs))],[n-1-a0,r(Lo(n-1))]],
            ph=[[x-a0,r(p)] for x,p in P['A'] if x>=a0],pl=[[x-a0,r(p)] for x,p in P['B'] if x>=a0],brk=[i0-a0,r(ext)],ret=i-a0))]
# --- Insider buying: company officers and big holders must report every purchase within two business days. Copying all
# of them is not worth it (+0.6% over the market in 60 sessions, 22,550 cases since 2008). It paid only when the market
# was below its 200-day average and the stock was 30% or more below its 52-week high (see INS_STATS). Held 60 sessions,
# no stop in the study. Source: openinsider.com (built on SEC Form 4). 43% of historical cases have no price data today
# (delisted), which flatters the numbers.
INS=dict(band=-5.0,days=14,minval=50,dd=0.30,px=5.0,adv=5e6,fresh=5,hold=60,loss=0.38)
INS_COUNCIL=dict(date='2026-11-19',bands=[['0–5%',372,1.6,0.9,52],['5–15%',509,8.0,6.3,61],['15%+',373,20.0,16.7,69]],
    per=[['2008–2012',474,10.5,10.5,61],['2013–2017',74,0.9,-0.3,56],['2018–2021',365,14.7,9.3,38],['2022–2026',342,5.0,4.3,14]],
    fill=[['2008–2012',4.1,-14.2,-56.9],['2018–2021',9.1,-2.3,-28.9],['2022–2026',4.3,0.1,-9.7]],beta=1.27,net22=2.3,bar=5.0)
INS_GRADE=dict(A=dict(n=1255,ex=9.6,beat=61,win=69,avg=16.2,q05=-34.4,old=[548,9.2,62],new=[707,10.0,60],tg=[[5,93,2.8,12],[8,87,4.3,18],[10,83,5.3,22],[15,74,7.7,30],[20,63,8.9,37],[30,44,11.3,46]]),
    B=dict(n=2825,ex=4.0,beat=54,win=62,avg=9.7,q05=-39.6,tg=[[5,89,2.1,15],[8,82,3.1,21],[10,78,3.9,25],[15,67,5.4,33],[20,56,6.5,39],[30,38,8.0,48]]),
    pts=[['مديران أو أكثر اشتروا في نفس اليوم',2,584,12.6,63],['رفعوا حصتهم 20% أو أكثر',1,1602,7.3,58],['دفعوا أعلى من إغلاق اليوم السابق',1,2115,6.7,57],['المشتري مالك كبير فقط (ليس مديراً)',-1,750,5.2,51]],
    out=dict(n=3445,ex=0.0,beat=48),noise=[['مشترٍ روتيني (نفس الشهر كل سنة)',538,0.1,45],['أول شراء منذ سنتين',1894,5.0,57],['سجل المدير السابق رابح',949,6.4,56],['المدير التنفيذي',1085,4.7,54]])
INS_STATS=dict(tg=[[5,90,2.3,14],[8,84,3.5,20],[10,80,4.3,24],[15,70,6.1,32],[20,58,7.2,39],[30,40,9.0,47]],n=4080,win=64,avg=11.7,med=9.1,ex=5.7,beat=56,q05=-37.8,al=-19.7,aw=28.9,since=2008,allex=0.6,alln=22550,above=dict(ex=-0.9,beat=45),
    per=[['2008–2012',1396,59,6.1,6.2,56],['2013–2017',373,64,6.9,1.6,57],['2018–2021',1012,85,30.0,12.4,64],['2022–2026',1299,55,4.8,1.2,49]])
def _ydaily(s,days=420):
    import time
    now=int(time.time());u=f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s.replace('.','-'))}?period1={now-days*86400}&period2={now}&interval=1d"
    for _ in range(3):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30))['chart']['result'][0];q=lastclose(r)['indicators']['quote'][0]
            return [(a,o,h,l,c,v or 0) for a,o,h,l,c,v in zip(r['timestamp'],q['open'],q['high'],q['low'],q['close'],q['volume']) if o and h and l and c]
        except Exception: pass
    return None
def earnings_soon(days=12):
    # symbol -> next earnings date within the coming sessions. Empty on any failure.
    out={};day=ny_now().date()
    for k in range(days):
        dd=day+d.timedelta(days=k)
        if dd.weekday()>4: continue
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request('https://api.nasdaq.com/api/calendar/earnings?date='+dd.isoformat(),headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64)','Accept':'application/json'}),timeout=20))
            for x in ((r.get('data') or {}).get('rows') or []): out.setdefault(x['symbol'].replace('/','.'),dd.isoformat())
        except Exception: pass
    return out
def insiders():
    import re
    sp=_ydaily('SPY',420)
    if not sp or len(sp)<210: return None
    sc=[x[4] for x in sp];mkt=round((sc[-1]/(sum(sc[-200:])/200)-1)*100,1);out=dict(mkt=mkt,on=mkt<0,deep=mkt<=INS['band'],band='0-5' if mkt>-5 else '5-15' if mkt>-15 else '15+',list=[],seen=0)
    u=f"http://openinsider.com/screener?s=&o=&pl=&ph=&ll=&lh=&fd={INS['days']}&fdr=&td=0&tdr=&fdlyl=&fdlyh=&daysago=&xp=1&vl={INS['minval']}&vh=&ocl=&och=&sic1=-1&sicl=100&sich=9999&grp=0&nfl=&nfh=&nil=&nih=&nol=&noh=&v2l=&v2h=&oc2l=&oc2h=&sortcol=0&cnt=1000&page=1"
    try: h=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=90).read().decode('utf8','ignore')
    except Exception: return None
    i=h.find('class="tinytable"');j=h.find('</table>',i);G={};num=lambda x:float(re.sub(r'[^0-9.\-]','',x) or 0)
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>',h[i:j],re.S)[1:]:
        c=[re.sub('<[^>]+>','',x).replace('&nbsp;',' ').replace('&amp;','&').strip() for x in re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)]
        if len(c)<13: continue
        tk=c[3].split('>')[-1].strip()
        if not tk or not tk.replace('.','').isalnum(): continue
        g=G.setdefault(tk,dict(name=c[4],ins={},val=0.0,fd=c[1][:10],days={},own=0.0,buys=[]));g['ins'][c[5]]=c[6];g['val']+=num(c[12]);g['fd']=max(g['fd'],c[1][:10])
        g['days'].setdefault(c[1][:10],set()).add(c[5]);g['own']=max(g['own'],100.0 if c[11].strip()=='New' else num(c[11]));g['buys'].append((c[2][:10],num(c[8])))
    out['seen']=len(G)
    if not out['on']: return out
    with cf.ThreadPoolExecutor(10) as ex: px=dict(zip(G,ex.map(_ydaily,G)))
    for tk,g in G.items():
        B=px.get(tk)
        if not B or len(B)<200: continue
        k=next((k for k,x in enumerate(B) if ny_date(x[0]).isoformat()>g['fd']),None)   # first session after the filing day
        n=len(B);cur=B[-1][4];ref=B[k][1] if k is not None else cur;age=(n-1-k) if k is not None else 0
        if age>INS['fresh']: continue
        e=k if k is not None else n;hi=max(x[2] for x in B[max(0,e-252):e]);dd=1-B[e-1][4]/hi;adv=sorted(x[4]*x[5] for x in B[e-20:e])[10]
        if dd<INS['dd'] or ref<INS['px'] or adv<INS['adv']: continue
        r2=lambda v:round(v,2);tt=sorted(set(g['ins'].values()));lim=r2(ref*1.03)
        same=max(len(v) for v in g['days'].values());prem=[]
        for td,pp in g['buys']:
            kk=next((q for q,x in enumerate(B) if ny_date(x[0]).isoformat()>=td),None)
            if kk and pp>0: prem.append(pp/B[kk-1][4]-1)
        prem=sum(prem)/len(prem) if prem else 0.0;tl=' '.join(tt).lower();ten=('10%' in tl) and not any(w in tl for w in ('ceo','cfo','dir','pres','coo','chief','officer','vp','vice'))
        why=[];pts=0
        if same>=2: pts+=2;why.append(f'{same} اشتروا في نفس اليوم')
        if g['own']>=20: pts+=1;why.append(f"رفعوا حصتهم {round(g['own'])}%")
        if prem>0: pts+=1;why.append(f'دفعوا أعلى من الإغلاق بـ {round(prem*100,1)}%')
        if ten: pts-=1;why.append('المشتري مالك كبير فقط')
        grade='A' if pts>=2 else 'B' if pts==1 else 'C'
        out['list'].append(dict(s=tk,name=g['name'],n=len(g['ins']),titles=', '.join(tt)[:60],val=round(g['val']),date=g['fd'],ref=r2(ref),cur=r2(cur),chg=round((cur/ref-1)*100,1),dd=round(dd*100),hi=r2(hi),
            adv=round(adv/1e6,1),band=out['band'],same=same,own=round(g['own']),prem=round(prem*100,1),pts=pts,grade=grade,why=why,age=age,left=INS['hold']-age,vl=INS['fresh']-age,lim=lim,missed=cur>lim,stop=r2(cur*(1-INS['loss'])),tgt=r2(hi),geo=dict(bars=[[r2(x[1]),r2(x[2]),r2(x[3]),r2(x[4])] for x in B[-170:]],ent=(k-(n-min(n,170))) if k is not None else None)))
    out['list'].sort(key=lambda x:(x['missed'],-x['pts'],-x['n'],-x['val']))
    return out
def _geo(Dd,pat,i0,i,ext):
    # What the page needs to draw a pattern signal on its own timeframe: the bars, the two fitted lines, the six
    # pivots they were fitted to, the bar that closed below the lower line and the bar that closed back inside.
    n=len(Dd);a0=max(0,pat['x0']-6,n-170);r=lambda v:round(v,2);u=lambda x:pat['bu']+pat['mu']*x;lo=lambda x:pat['bl']+pat['ml']*x;x0=max(pat['x0'],a0)
    return dict(bars=[[r(x[1] or x[4]),r(x[2]),r(x[3]),r(x[4])] for x in Dd[a0:]],up=[[x0-a0,r(u(x0))],[n-1-a0,r(u(n-1))]],lo=[[x0-a0,r(lo(x0))],[n-1-a0,r(lo(n-1))]],
        ph=[[j-a0,r(p)] for j,p in pat['A'] if j>=a0],pl=[[j-a0,r(p)] for j,p in pat['B'] if j>=a0],brk=[i0-a0,r(ext)],ret=i-a0)
def patterns(s,Dd,tf='d'):
    # Dd rows: (ts,open,high,low,close,volume). Intraday callers pass closed bars only.
    cfg=PCFG[tf];now=ny_now()
    if tf=='d' and Dd and ny_date(Dd[-1][0])==now.date() and (now.hour,now.minute)<MK['close']: Dd=Dd[:-1]
    Dd=Dd[-460:];n=len(Dd)
    if n<300: return []
    K=5;h=[x[2] for x in Dd];l=[x[3] for x in Dd];c=[x[4] for x in Dd];PH=[];PL=[];pat=None;st=None;out=[]
    def fit(P):
        k=len(P);mx=sum(p[0] for p in P)/k;my=sum(p[1] for p in P)/k;sxx=sum((p[0]-mx)**2 for p in P)
        m=sum((p[0]-mx)*(p[1]-my) for p in P)/sxx;b=my-m*mx
        return m,b,max(abs(p[1]-(m*p[0]+b))/p[1] for p in P)
    for i in range(K*2,n):
        j=i-K;newp=False
        if h[j]==max(h[j-K:j+K+1]): PH.append((j,h[j]));newp=True
        if l[j]==min(l[j-K:j+K+1]): PL.append((j,l[j]));newp=True
        if st is None and newp and len(PH)>=3 and len(PL)>=3:
            A=PH[-3:];B=PL[-3:];x0=min(A[0][0],B[0][0])
            if 25<=i-x0<=150:
                mu,bu,du=fit(A);ml,bl,dl=fit(B)
                if du<=cfg['tol'] and dl<=cfg['tol']:
                    u0,u1,l0,l1=mu*x0+bu,mu*i+bu,ml*x0+bl,ml*i+bl
                    if min(u0,u1,l0,l1)>0 and u1>l1 and u0>l0:
                        mid=(u0+l0)/2;cu=(u1-u0)/mid;cl=(l1-l0)/mid;w0=(u0-l0)/mid;w1=(u1-l1)/mid
                        if w1>=cfg['wmin'] and w0<=0.6 and cu<=-cfg['F'] and cl<=-cfg['F'] and l1<c[i]<u1:
                            pat=dict(typ='falling_wedge' if w1<0.7*w0 else 'down_channel',mu=mu,bu=bu,ml=ml,bl=bl,born=i,x0=x0,A=A,B=B)
                        else: pat=None
        if pat is None: continue
        u=pat['bu']+pat['mu']*i;lo=pat['bl']+pat['ml']*i
        if st is None:
            if i-pat['born']>40 or u<=lo: pat=None
            elif c[i]<lo*(1-cfg['brk']) and i>pat['born']: st=(i,l[i])
            elif c[i]>u*(1+cfg['brk']): pat=None
        else:
            i0,ext=st;ext=min(ext,l[i]);st=(i0,ext)
            if c[i]>lo:
                if i>=n-cfg['fresh']:   # a fresh signal: returned inside within the last few closed bars
                    e=c[i];alive=True;tg=u
                    for jj in range(i+1,n):
                        if h[jj]>=pat['bu']+pat['mu']*jj or c[jj]<ext: alive=False;break
                    cur=c[-1];tgn=pat['bu']+pat['mu']*(n-1)
                    if alive and tg>e*1.01 and tgn>cur*1.01:
                        out.append(dict(s=s,tf=tf,typ=pat['typ'],date=ny_date(Dd[i][0]).isoformat() if tf=='d' else d.datetime.fromtimestamp(Dd[i][0],_tz()).strftime('%Y-%m-%d %H:%M'),close=round(e,2),cur=round(cur,2),chg=round((cur/e-1)*100,1),tgt=round(tg,2),stop=round(ext,2),rew=round((tg/e-1)*100,1),risk=round((1-ext/e)*100,1),age=n-1-i,geo=_geo(Dd,pat,i0,i,ext)))
                pat=None;st=None
            elif i-i0>=5: pat=None;st=None
    return out
def ny_now(): return d.datetime.now(_tz())            # "now" on the current market's clock
def ny_date(ts): return d.datetime.fromtimestamp(ts,_tz()).date()
def wk(ts): return d.datetime.fromtimestamp(ts+MK['wd']*86400,d.timezone.utc).isocalendar()[:2]   # trading-week key of a bar
def wkd(day): return (day+d.timedelta(days=MK['wd'])).isocalendar()[:2]
def week_open(now):
    tw=(now.weekday()+MK['wd'])%7   # 0 = first trading day of the week, 4 = last
    return tw<4 or (tw==4 and (now.hour,now.minute)<MK['close'])
# --- Contrarian study: what the crowd typically does on a signal, and what happened next ---
# key: (crowd action, contrarian direction) ; +1 = contrarian buys, -1 = contrarian sells/avoids
CT={'panic':1,'fomo':-1,'hi52':-1,'lo52':1,'rsi70':1,'rsi30':-1,'golden':-1,'death':1}
CT_TGT={'panic':0.072,'lo52':0.059}  # average 60-day gain after each signal = the target used for grading
CFEATS=['ret1','rvol','dd52','trend200','rsi','mkt','vol20','mom60','gap','clv','panic']
CMODEL={"w": [0.0589, -0.0822, -0.3486, 0.1517, -0.0816, -0.1833, 0.3906, -0.0739, 0.1353, -0.0104, -0.0459], "b": 1.4105, "mu": [-0.08854, 3.604136, -0.331989, -0.146995, 30.99618, -0.031611, 0.033559, -0.143723, -0.039988, 0.23586, 0.539514], "sd": [0.069585, 2.351438, 0.173095, 0.223767, 8.987024, 0.116046, 0.01931, 0.218932, 0.065726, 0.223017, 0.498436], "cut": [0.745, 0.8266], "info": {"n_train": 7238, "n_test": 5568, "base_test": 74.2, "auc_train": 0.669, "auc_test": 0.68, "test": {"C": [2519, 63.9], "B": [2099, 78.6], "A": [950, 92.0]}, "base": {"panic": 70.9, "lo52": 77.5}, "n": {"panic": 2735, "lo52": 2833}}}  # from train_ct.py
COLLECT=None  # train_ct.py sets this to a list to gather (time, kind, features, outcome)
def cscore(f):
    if not CMODEL or not f: return None
    import math
    z=CMODEL['b']+sum(CMODEL['w'][j]*((f[j]-CMODEL['mu'][j])/CMODEL['sd'][j]) for j in range(len(CFEATS)))
    pr=1/(1+math.exp(-z));return round(pr*100),('A' if pr>=CMODEL['cut'][1] else 'B' if pr>=CMODEL['cut'][0] else 'C')
def contrarian(s,Dd):
    full=Dd;ny=ny_now()
    if Dd and ny_date(Dd[-1][0])==ny.date() and (ny.hour,ny.minute)<MK['close']: Dd=Dd[:-1]  # today's candle not closed
    n=len(Dd)
    if n<320: return None
    from collections import deque
    c=[x[4] for x in Dd];o=[x[1] for x in Dd];v=[x[5] for x in Dd];t=[x[0] for x in Dd]
    hi=[x[2] for x in Dd];lw=[x[3] for x in Dd];cf={}
    cs=[0.0];vs=[0.0]
    for i in range(n): cs.append(cs[-1]+c[i]);vs.append(vs[-1]+v[i])
    ev=[];base={};last={};cand=[];hq=deque();lq=deque();lastHi=lastLo=-999;ag=al=0.0;rsi_prev=50.0;ma_prev=None
    def fire(k,i):
        if i-last.get(k,-99)<20: return
        last[k]=i
        if k in CT_TGT:
            r=[c[j]/c[j-1]-1 for j in range(i-19,i+1)];m=sum(r)/20;rg=hi[i]-lw[i];av=(vs[i]-vs[i-50])/50
            kk=wk(t[i])
            cf[(k,i)]=[c[i]/c[i-1]-1,min(v[i]/av,8) if av>0 else 1.0,c[i]/max(c[hq[0]] if hq else c[i],c[i])-1,c[i]/((cs[i+1]-cs[i-199])/200)-1,
                rsi,SPY.get(kk,0.0),(sum((x-m)**2 for x in r)/20)**.5,c[i]/c[i-60]-1,o[i]/c[i-1]-1,(c[i]-lw[i])/rg if rg>0 else 0.5,1.0 if k=='panic' else 0.0]
            if COLLECT is not None and i+60<n:
                e=o[i+1]
                COLLECT.append((t[i],k,cf[(k,i)],1 if max(hi[i+1:i+61])>=c[i]*(1+CT_TGT[k]) else 0,([x/e-1 for x in hi[i+1:i+61]],[x/e-1 for x in lw[i+1:i+61]],[x/e-1 for x in c[i+1:i+61]],0.0)))
        if i+1>=n:
            if i>=n-10: cand.append((k,i))
            return
        e=o[i+1];f20=c[i+20]/e-1 if i+20<n else None;f60=c[i+60]/e-1 if i+60<n else None
        ev.append((k,t[i]//2629800,f20,f60))
        if i>=n-10: cand.append((k,i))
    for i in range(1,n):
        ch=c[i]-c[i-1];g=max(ch,0);l=max(-ch,0)
        if i<=14: ag+=g/14;al+=l/14
        else: ag=(ag*13+g)/14;al=(al*13+l)/14
        rsi=100-100/(1+ag/al) if al>0 else 100.0
        # rolling 252-day high/low of close, excluding today
        if i>=253:
            while hq and hq[0]<i-252: hq.popleft()
            while lq and lq[0]<i-252: lq.popleft()
            if c[i]>c[hq[0]]:
                if i-lastHi>60: fire('hi52',i)
                lastHi=i
            if c[i]<c[lq[0]]:
                if i-lastLo>60: fire('lo52',i)
                lastLo=i
        while hq and c[hq[-1]]<=c[i]: hq.pop()
        hq.append(i)
        while lq and c[lq[-1]]>=c[i]: lq.pop()
        lq.append(i)
        if i>=200:
            r=ch/c[i-1];av=(vs[i]-vs[i-50])/50
            if av>0 and v[i]>=2.5*av:
                if r<=-0.07: fire('panic',i)
                elif r>=0.07: fire('fomo',i)
            if rsi_prev<70<=rsi: fire('rsi70',i)
            if rsi_prev>30>=rsi: fire('rsi30',i)
            ma=(cs[i+1]-cs[i-49])/50-(cs[i+1]-cs[i-199])/200
            if ma_prev is not None:
                if ma_prev<=0<ma: fire('golden',i)
                if ma_prev>=0>ma: fire('death',i)
            ma_prev=ma
            if i%5==0 and i+60<n:
                e=o[i+1];m=t[i]//2629800;bb=base.setdefault(m,[0.0,0.0,0])
                bb[0]+=c[i+20]/e-1;bb[1]+=c[i+60]/e-1;bb[2]+=1
        rsi_prev=rsi
    cur=full[-1][4]
    cd=[dict(s=s,k=k,date=ny_date(t[i]).isoformat(),sig=round(c[i],2),cur=round(cur,2),chg=round((cur/c[i]-1)*100,1),mx=round(max([x[2] for x in full[i+1:]]+[cur]),2),age=n-1-i,f=cf.get((k,i))) for k,i in cand]
    return ev,base,cd
# --- Contrarian on more stocks (owner, 2026-11-30: «خلنا نركز عليها ... عطني خيارات اكثر»). The same buy-against-the-crowd
# signals (panic, 52-week low) on 967 liquid US stocks outside the S&P 500 (price $10+, $20M+ traded a day, from the
# insider-study universe). Checked on their own history: panic beat the market by +3.4% in 60 sessions (10,649 cases,
# both halves positive), 52-week low +6.4% but not stable (t 1.2); grades still separate (A 87%, C 63-67% reached the
# target). Survivors only, so an upper bound: only grades A and B are listed. Full daily run only.
CT_X=dict(panic=dict(n=10649,pos60=55,ex60=3.4,raw60=8.2,ok=True),lo52=dict(n=7487,pos60=59,ex60=6.4,raw60=9.0,ok=False),hit=dict(A=87,B=78,C=65),names=967)
CT_EXTRA="AA AAL AAOI AAON AAP ABCB ABCL ABG ABM ACAD ACHC ACI ACIW ACLS ACM ADC ADMA ADPT ADUS AEHR AEIS AEO AER AFG AFRM AG AGCO AGIO AGO AGX AGYS AI AIQ AIR AIT AKR ALC ALG ALGM ALGT ALK ALKS ALKT ALLY ALNY ALRM ALSN ALV AM AMBA AMG AMH AMKR AMLX AMN AMR AMRX AMSC AN ANAB ANDE ANF ANIP APAM APG APLD APLE APPF APPN AR ARCB ARIS ARM ARMK AROC ARQT ARR ARW ARWR ASB ASH ASND ASO ASST ASTS ASX ATEN ATI ATMU ATR ATRC ATRO AUB AVA AVAV AVNT AVPT AVT AVTR AWI AX AXGN AXS AXSM AXTA AXTI AYI AZTA AZZ B BABA BAH BANC BAND BBIO BBT BBWI BC BCC BCO BCPC BDC BEAM BELFB BFAM BFH BGC BH BHE BHF BHVN BILL BIO BIP BJ BJRI BKE BKU BL BLBD BLDR BLKB BMA BMI BMRN BNL BOH BOKF BOOT BOX BP BPOP BRBR BRKR BROS BRX BRZE BSY BTU BURL BWA BWIN BWXT BXMT BYD BZ CACC CACI CAG CAKE CALM CALX CAR CARG CATY CAVA CBOE CBRL CBSH CBT CC CCK CDE CE CECO CELC CELH CENX CERT CFR CG CGCP CGNX CHDN CHE CHEF CHH CHRD CHWY CIGI CLDX CLF CLH CLMT CLS CMC CNH CNK CNM CNO CNR CNS CNX CNXC COCO COGT COHU COLB COLD COLM COMP CORT CP CPB CPNG CPRI CR CRAI CRBG CRC CRDO CRGY CRI CRK CROX CRS CRSP CRUS CSL CSTM CSW CTRE CUBI CUZ CVBF CVCO CVI CVLT CVSA CW CWEN CWK CWST CXT CXW CYTK CZR DAN DAR DAVE DBX DCI DCO DDS DINO DIOD DK DKNG DKS DLO DNLI DNOW DNTH DOCN DOCS DOCU DORM DOX DRH DRS DT DTM DUOL DV DXC DXPE DY DYN EAT EBC ECPG EEFT EFOR EGP EHC ELAN ELF ELS EMN ENB ENOV ENPH ENR ENS ENSG ENTG ENVA EPD EPR EPRT EQH ERAS ESAB ESI ESNT ESTA ESTC ET ETSY EVR EWBC EWTX EXEL EXLS EXP EXPO EXTR EYE EZPW FAF FBIN FBP FCFS FCN FCNCA FELE FFBC FFIN FHB FHN FIBK FIGS FIVE FIVN FLG FLR FLS FLUT FLYW FMX FN FNB FND FNF FORM FOUR FR FRPT FRSH FSLY FSS FTAI FTDR FTI FTRE FUL FULT FUN G GAP GATX GBCI GCT GEO GFF GFS GGAL GGG GH GHC GKOS GLOB GLPI GME GNTX GO GOLD GOLF GPGI GPI GPK GPOR GSAT GSHD GTES GTLB GTX GVA GWRE GXO H HAE HALO HASI HAYW HCC HCI HEI HESM HGV HHH HIMS HIW HL HLI HLNE HNI HOG HOMB HP HQY HR HRB HRI HRMY HROW HTO HUBG HUBS HURN HWC HWKN HXL HYMC HZN IBOC IBP ICHR ICUI IDA IDCC IDEV IDYA IESC IGLB IMAX IMNM IMVT INDB INGR INOD INSM INSP INSW INTA IONQ IONS IOT IPGP IRDM IRON IRT IRTC ITGR ITRI ITT JAVA JAZZ JEF JHX JIVE JLL JXN KALU KBH KBR KD KEX KFY KGS KLIC KMPR KMT KMX KN KNSA KNSL KNTK KNX KOD KRC KRG KRYS KSS KTB KTOS KWR KYMR LAD LAMR LAUR LAZ LBRT LBTYA LCII LEA LECO LEU LFST LFUS LGND LION LIVN LKQ LLYVK LMAT LMND LNC LNG LOGI LOPE LPG LPLA LPX LQDA LRN LSCC LSTR LTH LW LYFT M MAC MAN MANH MAT MATX MC MCY MDB MDGL MDU MEDP MELI MGY MHK MHO MIDD MIR MIRM MKL MKSI MKTX MLI MLYS MMS MMSI MOD MOH MORN MP MPLX MRCY MSA MSGE MSM MSTR MTCH MTDR MTG MTH MTN MTRN MTSI MTZ MUR MUSA MWA MXL MYRG MZTI NAMS NBIX NBR NCNO NE NEO NEOG NET NEU NFG NHI NIC NJR NKTR NLY NNN NOBL NOG NOV NPO NSIT NSP NTNX NTRA NTST NU NUTX NVDL NVST NVT NXST NXT NYT OC OGE OGN OGS OHI OII OKLO OLED OLLI OLN OMCL OMF ONB ONON OPCH OPLN ORA ORI ORKA OSCR OSIS OSK OUST OUT OVV PAA PAG PAGP PARR PATH PATK PAY PAYC PB PBF PBH PBI PCOR PCTY PCVX PD PDFS PEB PECO PEGA PEN PENN PFGC PFSI PGNY PGY PHIN PI PII PINS PIPR PJT PK PL PLAB PLMR PLNT PLPC PLXS PNFP POOL POR POST POWI POWL PPC PPTA PR PRAX PRCT PRGO PRGS PRI PRIM PRKS PRM PRMB PRVA PSIX PSMT PSN PTCT PTGX PULS PVH PVLA PZZA QLYS QSR R RARE RBA RBC RCUS RDN RDNT REAL RELY REPL REXR REYN REZI RGA RGEN RGLD RH RHI RHP RIOT RIVN RKT RLAY RLI RMBS RNG RNR RNST ROAD ROG ROIV RPM RPRX RRC RRR RRX RS RSI RVLV RVMD RXO RYAN RYN RYTM S SAIA SAIC SAM SANM SBCF SBH SBLK SBRA SCCO SCI SE SEB SEDG SEI SEIC SEZL SF SFBS SFM SFNC SG SGI SGRY SHAK SHLD SHOO SIG SIGI SIRI SITE SITM SKT SKWD SKY SKYW SKYY SLAB SLG SLGN SLM SLS SM SMG SMMT SMPL SMTC SN SNDR SNEX SNOW SNX SOFI SON SONO SPAB SPB SPHR SPXC SR SRAD SRPT SRRK SSB SSD SSNC SSRM ST STAG STEP STOK STRA STRL STWD SUI SUN SUPN SWX SXI SXT SYM SYNA TAL TALO TAP TARS TBBK TDC TDS TDW TEAM TENB TEVA TEX TFX TGTX THC THG THO TKR TLN TM TMDX TNDM TNET TNGX TNL TOL TOST TPB TPC TREX TRN TRNO TRU TRVI TSM TTC TTD TTEK TTMI TW TWST TXG TXRH UBSI UCB UCTT UFPI UFPT UGI UMBF UNF UNFI UNM UPST URGN USFD USO UTHR UTI VAC VAL VC VCTR VCYT VECO VERA VERX VFC VIAV VICR VIRT VKTX VLY VMI VNO VNOM VNT VOYA VRDN VRNS VSAT VSEC VSH VVV VVX W WAFD WAL WCC WCN WDFC WERN WES WEX WFRD WGS WH WHR WINA WING WK WLDN WLK WMG WMS WPC WRBY WSBC WSC WSFS WSO WT WTFC WTM WTRG WTS WTTR WULF WWD XENE XMTR XPO YELP YOU YPF YUMC Z ZD ZETA ZION ZM ZS ZWS"
# The rule as an account (studied 2026-12-03): 10 slots of 10% on 621 S&P 500 names since 2007, entry up to 20 sessions
# after the signal while the price is within -8%..+2% of it, exit at the target or after 60 sessions, 0.1% cost a trade.
# Yearly return, worst drawdown, first half, second half. Survivors only: every figure is an upper bound.
CT_TMUL=1.5   # target = 1.5 x the kind's average 60-session gain: beat 1.0 in both halves, with and without the stop
CT_ACCT=dict(d='2026-12-04',names=621,since=1996,h1='1996–2011',h2='2011–2026',cover=67,rows=[
    ['شراء أعضاء المؤشر وقتها والاحتفاظ بها',11.0,-58,11.0,10.9,None,4],
    ['القاعدة القديمة: هدف ×1 ووقف 20%',3.1,-60,-0.5,6.9,68,-15],
    ['هدف ×1.5 ووقف 20% (المعتمدة الآن)',5.2,-57,2.3,8.3,62,-10],
    ['هدف ×1.5 بلا وقف',6.2,-58,4.4,8.2,64,4],
    ['هبوط حاد فقط · هدف ×1.5 بلا وقف',6.4,-62,1.2,11.9,64,0],
    ['قاع 52 أسبوعاً فقط · هدف ×1.5 بلا وقف',2.1,-58,0.3,3.9,65,1]])
# Close below the lowest close of the previous 20 sessions (a trend traders' sell signal), bought against them.
# Found by the strategy robot (2026-12-04), same account harness as CT_ACCT: S&P 500 members since 1996, 10 slots,
# target +4.4% (1.5 x its average 60-session gain), stop 20% under the signal, 60 sessions. Added at the owner's order
# («اذا هي افضل من القاعده الحاليه اكيد ضيفها بس تكون ف قسم مختلف»). Survivors only: an upper bound.
DC_STATS=dict(d='2026-12-04',cagr=8.7,dd=-51.3,h1=6.9,h2=10.6,c0002=2.0,win=75,tgt=4.4,base=4.4,hold=10.8,trades=3132)
def donch(tails):
    out=[]
    for s,T in tails.items():
        c=[x[3] for x in T];n=len(c);last=-99;sig=None
        for i in range(20,n):
            if c[i]<min(c[i-20:i]) and i-last>=20: sig=last=i
        if sig is None or n-1-sig>=10 or c[sig]<10: continue
        sp=c[sig];tg=round(sp*(1+DC_STATS['tgt']/100),2);mx=max([x[1] for x in T[sig+1:]]+[c[-1]])
        if mx>=tg: continue
        out.append(dict(s=s,date=T[sig][0],sig=round(sp,2),cur=round(c[-1],2),chg=round((c[-1]/sp-1)*100,1),tgt=tg,stop=round(sp*0.8,2),up=round((tg/c[-1]-1)*100,1),mx=round(mx,2),age=n-1-sig))
    out.sort(key=lambda x:(not(-8<x['chg'] and x['cur']<=x['sig']*1.02),abs(x['chg'])));return out
# Failed breakout bought against the breakout traders: a close at a 252-session high within the last 15 sessions, then a
# close 10%+ under the highest close of those sessions. Robot result (2026-12-04, S&P 500 members since 1996, same
# harness): 7.4% a year, drawdown -34%, 74% of trades win, target +6.2% (1.5 x its average 60-session gain); every
# 5-year block positive; random entries with the same count 5.7-6.7%; windows 10-30 and falls 8-15% gave 5.6-8.6%.
# Weaker than the 20-day low since 2011 (about 6% against 9-14%). Owner: «نبغا نضيف الي حركتها اكبر». Survivors only.
FB_STATS=dict(d='2026-12-04',cagr=7.4,dd=-34,win=74,tgt=6.2,rnd='5.7% إلى 6.7%',dc=9.0,hold=10.8,per=[12.6,10.8,2.7,6.7,5.6,6.7],lo=5.6,hi=8.6)
def failb(s,Dd):
    ny=ny_now()
    if Dd and ny_date(Dd[-1][0])==ny.date() and (ny.hour,ny.minute)<MK['close']: Dd=Dd[:-1]
    c=[x[4] for x in Dd];n=len(c)
    if n<290: return []
    last=-99;sig=None
    for i in range(n-40,n):
        if c[i]<10 or i-last<20: continue
        if c[i]<=0.9*max(c[i-14:i+1]) and any(c[j]>=max(c[j-251:j+1]) for j in range(i-15,i)): sig=last=i
    if sig is None or n-1-sig>=10: return []
    sp=c[sig];tg=round(sp*(1+FB_STATS['tgt']/100),2);mx=max([x[2] for x in Dd[sig+1:]]+[c[-1]])
    if mx>=tg: return []
    return [dict(s=s,date=ny_date(Dd[sig][0]).isoformat(),sig=round(sp,2),cur=round(c[-1],2),chg=round((c[-1]/sp-1)*100,1),tgt=tg,stop=round(sp*0.8,2),up=round((tg/c[-1]-1)*100,1),mx=round(mx,2),age=n-1-sig)]
def ct_extra(cst,tails,P=''):
    S=[s for s in CT_EXTRA.split() if s not in tails]
    with cf.ThreadPoolExecutor(12) as ex: got=list(ex.map(lambda s:(s,_ydaily(s,560)),S))
    out=[];ok=0
    for s,B in got:
        if not B or len(B)<330 or B[-1][4]<10: continue
        ok+=1;tails[s]=[(ny_date(x[0]).isoformat(),x[2],x[3],x[4],x[1]) for x in B[-150:]]
        try: r=contrarian(s,B)
        except Exception: r=None
        if not r: continue
        cd=sorted([c for c in r[2] if c['k'] in ('panic','lo52') and (cst.get(c['k']) or {}).get('vd')=='win'],key=lambda c:c['date'],reverse=True)
        if not cd: continue
        c=cd[0];c.update(vd='win',dir=1,act='buy_contra',ext=True,unproven=not CT_X[c['k']]['ok']);c['tgt']=round(c['sig']*(1+CT_TMUL*cst[c['k']]['raw60']/100),2)
        sc=cscore(c.get('f'));c.pop('f',None)
        if not sc or sc[1]=='C' or c['mx']>=c['tgt']: continue
        c['pr'],c['grade']=sc;out.append(c)
    print(P+'CT_EXTRA',len(S),'names,',ok,'downloaded,',len(out),'candidates')
    return out
def ct_stats(evs,base):
    import statistics as S
    bm={m:(x[0]/x[2],x[1]/x[2]) for m,x in base.items() if x[2]>=20}
    out={}
    for k,dr in CT.items():
        E=[e for e in evs if e[0]==k and e[3] is not None and e[1] in bm]
        if len(E)<200: continue
        mon={}
        for _,m,f20,f60 in E: mon.setdefault(m,[]).append((f20-bm[m][0],f60-bm[m][1]))
        ex60=[S.mean(x[1] for x in v) for v in mon.values()];ex20=[S.mean(x[0] for x in v) for v in mon.values()]
        ms=sorted(mon);cut=ms[len(ms)//2]  # split this market's own history in two halves, to check the effect holds in both
        h1=[S.mean(x[1] for x in v) for m,v in mon.items() if m<cut];h2=[S.mean(x[1] for x in v) for m,v in mon.items() if m>=cut]
        m60=S.mean(ex60);tt=m60/(S.stdev(ex60)/len(ex60)**.5)
        a1=S.mean(h1) if h1 else 0;a2=S.mean(h2) if h2 else 0
        if tt*dr>2 and a1*dr>0 and a2*dr>0: vd='win'      # doing the opposite of the crowd worked
        elif tt*dr<-2 and a1*dr<0 and a2*dr<0: vd='lose'  # the crowd was right
        else: vd='none'
        out[k]=dict(n=len(E),raw60=round(100*S.mean(e[3] for e in E),1),pos60=round(100*sum(e[3]>0 for e in E)/len(E)),ex20=round(100*S.mean(ex20),1),ex60=round(100*m60,1),t=round(tt,1),h1=round(100*a1,1),h2=round(100*a2,1),dir=dr,vd=vd)
    return out
def zigzag(B):
    P=[];trend=0;ext=B[0]
    for b in B:
        if trend>=0:
            if b[2]>=ext[2]: ext=b
            if b[1]<=ext[2]*(1-REV): P.append((ext[0],ext[2]));trend=-1;ext=b;continue
        if trend<=0:
            if b[1]<=ext[1]: ext=b
            if b[2]>=ext[1]*(1+REV): P.append((ext[0],ext[1]));trend=1;ext=b
    return P
def track(B):
    idx={b[0]:i for i,b in enumerate(B)};levels=[];ev=[]
    for t,price in zigzag(B):
        if any(L['a'] and abs(L['p']-price)/price<=TOL for L in levels): continue
        L={'p':price,'a':True,'h':1};levels.append(L);st='away';p=price
        for j in range(idx[t]+1,len(B)):
            lo,hi,c=B[j][1],B[j][2],B[j][3]
            if st=='away':
                if hi>=p*(1+2*TOL+.05): side,st='S','wait'
                elif lo<=p*(1-2*TOL-.05): side,st='R','wait'
            elif st=='wait':
                if (side=='S' and lo<=p*(1+TOL)) or (side=='R' and hi>=p*(1-TOL)):
                    st='touch';w=[x[3] for x in B[max(0,j-40):j]];tr='up' if B[j-1][3]>sum(w)/len(w) else 'dn'
            else:
                if (side=='S' and c<p*(1-BRK)) or (side=='R' and c>p*(1+BRK)): ev.append((L['h'],1,side,tr));L['a']=False;break
                if (side=='S' and hi>=p*(1+REV)) or (side=='R' and lo<=p*(1-REV)): ev.append((L['h'],0,side,tr));L['h']+=1;st='wait'
    return levels,ev
MODEL={"w": [0.2222, 0.0105, 0.0613, 0.091, 0.0657, -0.1411, 0.0486, 0.0518, 0.1216, 0.1329, -0.0496], "b": 0.477, "mu": [0.0328, 0.72148, 4.01462, 1.16078, 0.52638, -0.10803, -0.02809, 0.33343, 0.08595, 0.01259, -0.09784], "sd": [0.01849, 0.44827, 1.30825, 0.62904, 0.24674, 0.16369, 0.11541, 0.28163, 0.04494, 0.00875, 0.15055], "cut": [0.566, 0.6497], "info": {"n_train": 2463, "n_test": 1349, "base_test": 65.0, "auc_train": 0.611, "auc_test": 0.611, "test": {"C": [506, 56.1], "B": [497, 66.8], "A": [346, 75.4]}, "test_mid": {"C": [260, 56.5], "B": [192, 66.1], "A": [94, 68.1]}, "base_test_mid": 61.9, "n_test_mid": 546}}  # from train_model.py: logistic model scoring weekly buy-side false breakouts
FEATS=['pen','same','holds','rvol','clv','trend','mkt','pos','atr','margin','mom13']
DAYS=[]
def spy_map():
    # market regime per trading week: the market index relative to its 40-week average.
    # MK['index'] is one symbol, or a basket of leading stocks averaged equally when no index history is available.
    def weekly(sym):
        u="https://query1.finance.yahoo.com/v8/finance/chart/"+urllib.parse.quote(sym)+"?period1=0&period2=4000000000&interval=1d"
        for _ in range(3):
            try:
                r=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40))['chart']['result'][0]
                W={};dd=[]
                for a,c in zip(r['timestamp'],r['indicators']['quote'][0]['close']):
                    if c: W[wk(a)]=c;dd.append(ny_date(a))
                if len(dd)>len(DAYS): DAYS[:]=dd   # longest history = the market's trading calendar
                return W
            except Exception: pass
        return {}
    SPYR.clear();syms=MK['index'] if isinstance(MK['index'],list) else [MK['index']]
    Ws=[w for w in (weekly(x) for x in syms) if len(w)>60]
    if not Ws: return {}
    ks=sorted(set().union(*Ws));lvl={};v=100.0
    for a,b in zip(ks,ks[1:]):
        r=[w[b]/w[a]-1 for w in Ws if a in w and b in w]
        if r: v*=1+sum(r)/len(r)
        lvl[b]=v
    ks=sorted(lvl);SPYR.update({ks[i]:lvl[ks[i]]/lvl[ks[i-26]]-1 for i in range(26,len(ks))})
    return {ks[i]:lvl[ks[i]]/(sum(lvl[k] for k in ks[i-40:i])/40)-1 for i in range(40,len(ks))}
def feats(C,i,p,lo,holds,spy):
    # C: closed weekly bars [ts,low,high,close,vol]; i: signal week. Returns None if history is too short.
    if i<53: return None
    b=C[i];c=b[3];k=wk(b[0])
    if k not in spy: return None
    av=sum(x[4] for x in C[i-20:i])/20;rg=b[2]-b[1]
    return dict(pen=1-lo/p,same=1.0 if C[i-1][3]>=p else 0.0,holds=min(holds,8),rvol=min(b[4]/av,5) if av>0 else 1.0,
        clv=(c-b[1])/rg if rg>0 else 0.5,trend=c/(sum(x[3] for x in C[i-40:i])/40)-1,mkt=spy[k],pos=pos52(C[i-52:i+1],c),
        atr=sum((x[2]-x[1])/x[3] for x in C[i-10:i])/10,margin=c/p-1,mom13=c/C[i-13][3]-1)
def score(f):
    if not MODEL or not f: return None
    import math
    z=MODEL['b']+sum(MODEL['w'][j]*((f[n]-MODEL['mu'][j])/MODEL['sd'][j]) for j,n in enumerate(FEATS))
    pr=1/(1+math.exp(-z));g='A' if pr>=MODEL['cut'][1] else 'B' if pr>=MODEL['cut'][0] else 'C'
    return round(pr*100),g
SPY={}
MID=(0.2,0.8)  # user's choice: only signals in the middle of the 52-week range, not near its top or bottom
def pos52(W,c):
    h=max(x[2] for x in W);l=min(x[1] for x in W)
    return (c-l)/(h-l) if h>l else 0.5
def fakeouts(s,lv,B):
    # Weekly false breakout: price traded 1-8% through a strong level (>=3 holds) and a CLOSED weekly candle
    # closed back inside the zone. The 4 weekly closes before the break must all be on the right side of the level
    # (clean 'above -> pierce -> close back above' shape, not chop around the level). Signals from the last 4 closed weeks are tracked: dropped once a weekly close
    # goes beyond the wick (stop), flagged once price has already reached target 1/2/3.
    ny=ny_now();C=B
    if wk(B[-1][0])==wkd(ny.date()) and week_open(ny): C=B[:-1]  # week not closed
    if len(C)<10: return []
    out=[];seen=set();cur=B[-1][3]
    for k in range(4):
        i=len(C)-1-k;last=C[i];prev=C[i-1];pre=[x[3] for x in C[i-5:i-1]];w=C[i-1:i+1];after=B[i+1:]
        lo=min(x[1] for x in w);hi=max(x[2] for x in w);wks=ny_date(last[0]).isoformat();c=last[3]
        ps=pos52(C[max(0,i-52):i+1],c)
        if not(MID[0]<=ps<=MID[1]): continue
        for L in lv:
            p=L['p']
            if not L['a'] or L['h']<3: continue
            up=min(pre)>p and p<=c<=p*(1+TOL) and p*0.92<=lo<=p*0.99 and (prev[3]<p or last[1]<=p*0.99)
            dn=max(pre)<p and p*(1-TOL)<=c<=p and p*1.01<=hi<=p*1.08 and (prev[3]>p or last[2]>=p*1.01)
            if not(up or dn) or (round(p,2),up) in seen: continue
            seen.add((round(p,2),up))
            if up:
                T=[c*1.05,c*1.087,c*1.12];mx=max([x[2] for x in after],default=0);hit=sum(mx>=x for x in T)
                if hit or last[2]>=T[0] or any(x[3]<lo for x in after): continue  # reached a target already (even inside the signal candle), or stopped out
                sc=score(feats(C,i,p,lo,L['h'],SPY))
                out.append(dict(s=s,side='دعم',level=round(p,2),holds=L['h'],close=round(c,2),ext=round(lo,2),pen=round((1-lo/p)*100,1),wk=wks,age=k,pos=round(ps*100),hit=hit,pr=sc[0] if sc else None,grade=sc[1] if sc else None,cur=round(cur,2),chg=round((cur/c-1)*100,1),T=[round(x,2) for x in T],kind='ذيل في نفس الشمعة' if prev[3]>=p else 'رجوع بعد إغلاق تحت المستوى'))
            else:
                T=[c*0.95,c*0.946,c*0.88];mn=min([x[1] for x in after],default=9e9);hit=sum(mn<=x for x in T)
                if hit or last[1]<=T[0] or any(x[3]>hi for x in after): continue
                out.append(dict(s=s,side='مقاومة',level=round(p,2),holds=L['h'],close=round(c,2),ext=round(hi,2),pen=round((hi/p-1)*100,1),wk=wks,age=k,pos=round(ps*100),hit=hit,cur=round(cur,2),chg=round((cur/c-1)*100,1),T=[round(x,2) for x in T],kind='ذيل في نفس الشمعة' if prev[3]<=p else 'رجوع بعد إغلاق فوق المستوى'))
    return out
# --- Self-tracking: every suggestion is logged the first day it is shown, then graded win/loss from later prices,
# whether or not the user traded it. Live results adjust the shown probability (Bayesian shrinkage toward the
# backtest rate) and pause a category whose live record turns bad; a paused category keeps being logged in the
# background and is switched back on if its record recovers.
LOGF=os.path.join(H,'log.txt')
PRIOR={'fake|A':(68,20),'fake|B':(66,20),'fake|C':(57,20),'fake4':(60,20),'ct|panic':(71,20),'ct|lo52':(78,20)}  # (expected win %, weight)
HORIZON={'sch':60,'dip':88,'gap':30,'fake':91,'fake4':45,'ct':88,'pat':60,'pat4':30,'pat1':14,'tl':60,'pt':60,'ins':90,'mj':88,'lp':88}  # calendar days before an unresolved suggestion counts as a miss
def resolve(e,tl,now):
    # returns ('win'|'loss', date) or None while still open
    d0=d.date.fromisoformat(e['d'])
    bars=[b for b in tl if d.date.fromisoformat(b[0])>d0 and (e['kind']!='fake' or wkd(d.date.fromisoformat(b[0]))!=wkd(d0))]  # weekly signals: track from the next trading week
    win=next((b[0] for b in bars if b[1]>=e['tgt']),None);loss=None
    if e['stop']:
        if e['kind']=='fake':  # stop = a closed weekly candle below the wick
            wk={}
            wb={}
            for b in bars: wb[wkd(d.date.fromisoformat(b[0]))]=b
            cw=wkd(now.date());closed=not week_open(now)
            loss=next((b[0] for k,b in sorted(wb.items()) if (k!=cw or closed) and b[3]<e['stop']),None)
        elif e['kind'] in ('mj','lp'): loss=next((b[0] for b in bars if b[2]<=e['stop']),None)   # the study's rule: the low touches the stop
        else: loss=next((b[0] for b in bars if b[3]<e['stop']),None)
    if win and (not loss or (win<loss if e['kind'] in ('mj','lp') else win<=loss)): return 'win',win
    if loss: return 'loss',loss
    if (now.date()-d0).days>HORIZON[e['kind']]: return 'loss',now.date().isoformat()
    return None
# --- Claude's own paper account (owner, 2026-11-21: "study trading from zero and start trading yourself"). It is not a
# new signal: it is a written playbook applied to the tool's own paper trades, so it needs no extra run. Rules (BOOK):
# take only setup types whose studied success rate is at least minprior, risk a fixed share of the account per trade,
# cap each position, cap the open positions and the new positions per day (losses come in clusters), never add after a loss.
BOOK=dict(v=3,start='2026-11-21',cap=10000.0,risk=0.01,maxpos=0.10,flat=0.10,maxopen=10,perday=3,minprior=55,only=['ct|panic','ct|lo52'])   # v3 (2026-12-04): the account trades only the contrarian signals, 10% a position (panic alone lost its lead in the test since 1996)
def claude_book(mine,cats):
    pr=lambda e:(cats.get(e['cat']) or {}).get('prior') or 0
    E=[e for e in mine if e.get('first','')>=BOOK['start'] and 'pt' in e and pr(e)>=BOOK['minprior'] and (cats.get(e['cat']) or {}).get('on',True) and (not BOOK.get('only') or e['cat'] in BOOK['only'])]
    ev=[]
    for e in E:
        pt=e['pt']
        if pt['status']=='pending' or pt.get('entry') is None: continue
        ev.append((e['first'],1,-pr(e),e))
        if pt['status']=='closed': ev.append((pt['exit'],0,0,e))
    ev.sort(key=lambda x:x[:3]);eq=BOOK['cap'];op={};day={};closed=[];skipped=0;curve=[[BOOK['start'],eq]]
    for dt,typ,_,e in ev:
        k=e['id'];pt=e['pt']
        if typ==0:
            if k in op:
                sz=op.pop(k);pnl=sz*pt['ret']/100;eq+=pnl;curve.append([dt,round(eq,2)])
                closed.append(dict(s=e['s'],kind=e['kind'],cat=e['cat'],size=round(sz),ret=pt['ret'],pnl=round(pnl,2),entry=pt['entry'],d=e['first'],exit=dt))
        elif len(op)>=BOOK['maxopen'] or day.get(dt,0)>=BOOK['perday']: skipped+=1
        else:
            S=pt.get('S');op[k]=min(BOOK['maxpos']*eq,BOOK['risk']*eq/S if isinstance(S,float) and S>0 else BOOK['flat']*eq);day[dt]=day.get(dt,0)+1
    byid={e['id']:e for e in E};opn=[]
    for k,sz in op.items():
        e=byid[k];pt=e['pt'];opn.append(dict(s=e['s'],kind=e['kind'],cat=e['cat'],size=round(sz),ret=pt.get('ret',0),pnl=round(sz*pt.get('ret',0)/100,2),entry=pt['entry'],d=e['first'],tgt=e.get('tgt'),stop=e.get('stop'),prior=pr(e)))
    un=sum(x['pnl'] for x in opn);w=sum(1 for x in closed if x['pnl']>0)
    pend=[dict(s=e['s'],kind=e['kind'],cat=e['cat'],entry=e['entry'],tgt=e.get('tgt'),stop=e.get('stop'),prior=pr(e),d=e['first']) for e in sorted(E,key=lambda e:-pr(e)) if e['pt']['status']=='pending']
    return dict(rules=BOOK,equity=round(eq,2),unreal=round(un,2),total=round(eq+un,2),ret=round((eq+un)/BOOK['cap']*100-100,2),open=opn,closed=closed[-30:][::-1],n=len(closed),wins=w,skipped=skipped,pending=pend,curve=curve[-200:],
        types=sorted([[c,v['prior']] for c,v in cats.items() if (v.get('prior') or 0)>=BOOK['minprior']],key=lambda x:-x[1]))
def selflearn(fake,fake4,ccand,tails,labs,pats=(),gps=(),dps=(),scs=(),tls=(),ptr=(),ins=(),mjs=(),lps=()):
    now=ny_now();today=now.date().isoformat()
    try: log=json.load(open(LOGF,encoding='utf8'))
    except Exception: log=[]
    have={e['id'] for e in log}
    def add(kind,s,dt,key,entry,tgt,stop,cat,pr,grade=None):
        i=f"{kind}|{s}|{dt}|{key}"
        if i in have and grade:
            for e in log:
                if e['id']==i and not e.get('grade') and 'pt' not in e: e['grade']=grade;e['pr']=pr
        if i not in have: have.add(i);log.append(dict(id=i,mk=MK['id'],kind=kind,s=s,d=dt,entry=entry,tgt=tgt,stop=stop,cat=cat,pr=pr,first=today,status='open',res=None,grade=grade))
        return i
    for f in fake:
        if f['side']=='دعم': f['cat']='fake|'+(f.get('grade') or 'B');f['lid']=add('fake',f['s'],f['wk'],f['level'],f['close'],f['T'][0],f['ext'],f['cat'],f.get('pr'),f.get('grade'))
    for g in gps: g['cat']='gap|'+g['b'];g['lid']=add('gap',g['s'],g['conf'],g['b'],g['ref'],g['pc'],None,g['cat'],None)
    for x in scs: x['cat']='sch';x['lid']=add('sch',x['s'],x['date'],'all',x['ref'],x['tgt'],None,'sch',None)
    for x in dps: x['cat']='dip';x['lid']=add('dip',x['s'],x['date'],'deep',x['ref'],x['tgt'],None,'dip',None)
    for p in pats:
        kd={'d':'pat','h4':'pat4','h1':'pat1'}[p['tf']];p['cat']=kd+'|'+p['typ'];p['lid']=add(kd,p['s'],p['date'][:10],p['typ']+'|'+p['date'][10:],p['close'],p['tgt'],p['stop'],p['cat'],None)
    for x in ins: x['cat']='ins|'+x['grade']+'|'+x.get('band','');x['lid']=add('ins',x['s'],x['date'],'buy',x['ref'],round(x['ref']*1.15,2),None,x['cat'],None,x['grade'])
    for x in ptr: x['cat']='pt';x['lid']=add('pt',x['s'],x['date'],x['typ'],x['ref'],x['tgt'],x['stop'],'pt',None)
    for x in tls: x['cat']='tl';x['lid']=add('tl',x['s'],x['date'],'up',x['ref'],x['tgt'],x['stop'],'tl',None)
    for x in mjs:   # Mujtaba's theory: every fresh break is paper-traded, each grade on its own
        if x['state']=='buy': x['cat']='mj|'+x['grade'];x['lid']=add('mj',x['s'],x['date'],'brk',x['ref'],x['tgt'],x['stop'],x['cat'],None,x['grade'])
    for x in lps:
        if x['state']=='buy': x['cat']='lp';x['lid']=add('lp',x['s'],x['date'],'touch',x['ref'],x['tgt'],x['stop'],'lp',None)
    for f in fake4: f['cat']='fake4';f['lid']=add('fake4',f['s'],f['wk'][:10],f['level'],f['close'],f['T'][0],f['ext'],'fake4',None)
    for c in ccand:
        if c.get('act','').startswith('buy'): c['cat']='ct|'+c['k']+('|x' if c.get('ext') else '');c['lid']=add('ct',c['s'],c['date'],c['k'],c['sig'],c['tgt'],None,c['cat'],c.get('pr'),c.get('grade'))
    mine=[e for e in log if e.get('mk','us')==MK['id']]
    for e in mine:
        if 'pt' not in e or e['pt']['status']=='pending':  # the exit rule is frozen once the paper trade is actually entered
            lb=labs.get(e['kind']) or {};ch=lb['champ'] if lb.get('valid_ok') else DEFAULT_PT[e['kind']];g=e.get('grade')
            if e['kind'].startswith('pat') or e['kind'] in ('tl','pt'): ch=dict(ch,T=round(e['tgt']/e['entry']-1,4))  # target = the pattern's upper line
            if e['kind'] in ('mj','lp'): ch=dict(ch,T=round(e['tgt']/e['entry']-1,4),S=round(1-e['stop']/e['entry'],4))   # two daily ranges up or down, as in the study
            e['pt']=dict(T=ch['T'],S=ch['S'],maxd=MAXD[e['kind']],ok=ch['f']=='all' or (g in ('A','B') if ch['f']=='AB' else g=='A'),status='pending')
        if e['pt']['status']!='closed' and e['s'] in tails: paper(e,tails[e['s']])
    def pstat(E):
        cl=[e['pt']['ret'] for e in E if e['pt']['status']=='closed']
        return dict(n=len(E),open=sum(e['pt']['status']=='open' for e in E),pending=sum(e['pt']['status']=='pending' for e in E),closed=len(cl),win=round(100*sum(r>0 for r in cl)/len(cl)) if cl else None,avg=round(sum(cl)/len(cl),2) if cl else None,total=round(sum(cl),1) if cl else 0,
            unreal=round(sum(e['pt']['ret'] for e in E if e['pt']['status']=='open'),1))
    pp=dict(all=pstat(mine),champ=pstat([e for e in mine if e['pt']['ok']]),recent=[dict(s=e['s'],kind=e['kind'],ret=e['pt']['ret'],exit=e['pt']['exit'],entry=e['pt']['entry']) for e in sorted([e for e in mine if e['pt']['status']=='closed'],key=lambda e:e['pt']['exit'],reverse=True)[:20]])
    done=[]
    for e in mine:
        if e['status']=='open' and e['s'] in tails:
            r=resolve(e,tails[e['s']],now)
            if r: e['status'],e['res']=r;done.append(e)
    cats={}
    pri=dict(PRIOR);pri['tl']=(TL_STATS['win'],20);pri['pt']=(PT_STATS['win'],20);pri.update({f'ins|{g}|{b}':(p,20) for g,p in (('A',74),('B',67),('C',67)) for b in ('0-5','5-15','15+')});pri['dip']=(DIP_STATS[MK['id']]['win'],20);pri.update({'mj|A':(round(MJ_STATS['A']['win']),20),'mj|B':(round(MJ_STATS['B']['win']),20),'mj|C':(round(MJ_STATS['wild']['win']),20),'lp':(round(LP_STATS['win']),20)})
    if SCH_STATS[MK['id']]['on']: pri['sch']=(SCH_STATS[MK['id']]['win'],20)
    for b,v in GAP_STATS[MK['id']].items(): pri['gap|'+b]=(v['fill'],20)   # expected: the gap closes within 20 sessions
    for tf,kd in (('d','pat'),('h4','pat4'),('h1','pat1')):  # expected hit rate of each pattern on this market and timeframe
        for typ,v in PAT_STATS[MK['id']].get(tf,{}).items(): pri[kd+'|'+typ]=(round(100*v['far']/max(1,v['far']+v['stopd'])),20)
    tm=MODEL['info'].get('test_mid') or MODEL['info'].get('test') or {}
    for g,v in tm.items():  # expected rate per grade = what the model in use achieved on this market's recent unseen signals
        if v and v[1] is not None and v[0]>=15: pri['fake|'+g]=(round(v[1]),20)
    for c in list(pri)+sorted({e['cat'] for e in mine}-set(pri)):
        pr,k=pri.get(c,(50,10))
        E=[e for e in mine if e['cat']==c];w=sum(e['status']=='win' for e in E);l=sum(e['status']=='loss' for e in E);n=w+l
        post=(pr*k+100*w)/(k+n);on=not(n>=15 and 100*w/n<(34 if c in ('tl','pt') else 45))   # the trend trap aims at twice its risk: it breaks even near 34%
        cats[c]=dict(n=len(E),open=len(E)-n,w=w,l=l,rate=round(100*w/n) if n else None,prior=pr,adj=round(post),on=on)
    json.dump(log,open(LOGF,'w',encoding='utf8'),ensure_ascii=False)
    for f in fake:
        if 'cat' in f and f.get('pr') is not None: f['adj']=max(1,min(99,f['pr']+cats[f['cat']]['adj']-cats[f['cat']]['prior']))
    for x in fake4: x['adj']=cats['fake4']['adj']
    for p in pats: p['adj']=cats[p['cat']]['adj']
    for g in gps: g['adj']=cats[g['cat']]['adj']
    for x in tls: x['adj']=cats['tl']['adj']
    for x in ptr: x['adj']=cats['pt']['adj']
    for x in ins: x['adj']=cats[x['cat']]['adj']
    for x in dps: x['adj']=cats['dip']['adj']
    for x in scs: x['adj']=cats['sch']['adj']
    for c in ccand:
        if 'cat' in c and c.get('pr') is not None: c['adj']=max(1,min(99,c['pr']+cats[c['cat']]['adj']-cats[c['cat']]['prior']))
    ok=lambda x:'cat' not in x or cats[x['cat']]['on']
    recent=sorted([e for e in mine if e['status']!='open'],key=lambda e:e['res'],reverse=True)[:25]
    perf=dict(book=claude_book(mine,cats),cats=cats,paper=pp,labs=labs,total=len(mine),recent=[dict(s=e['s'],kind=e['kind'],d=e['d'],res=e['res'],status=e['status'],entry=e['entry'],tgt=e['tgt']) for e in recent],
        today=[dict(s=e['s'],kind=e['kind'],status=e['status']) for e in done],since=min([e['first'] for e in mine],default=today))
    return [f for f in fake if ok(f)],[f for f in fake4 if ok(f)],[c for c in ccand if ok(c)],[p for p in pats if ok(p)],[g for g in gps if ok(g)],perf,[x for x in dps if ok(x)],[x for x in scs if ok(x)]
# --- Continuous learning: every run rebuilds the full history of signals and their outcomes, refits each scoring
# model on everything except the most recent years, and compares it there (data it never saw) with the model in use.
# The challenger replaces the champion only if it separates wins from losses better on that recent period.
FCOLLECT=None
def levels_pit(B):
    # point-in-time levels: each has the dates it held and the date it broke, so history can be replayed honestly
    idx={b[0]:i for i,b in enumerate(B)};out=[]
    for t,p in zigzag(B):
        if any(abs(L['p']-p)/p<=TOL and L['t0']<t and (L['brk'] is None or L['brk']>t) for L in out): continue
        L={'p':p,'t0':t,'holds':[t],'brk':None};out.append(L);st='away'
        for j in range(idx[t]+1,len(B)):
            lo,hi,c=B[j][1:4]
            if st=='away':
                if hi>=p*(1+2*TOL+.05): side,st='S','wait'
                elif lo<=p*(1-2*TOL-.05): side,st='R','wait'
            elif st=='wait':
                if (side=='S' and lo<=p*(1+TOL)) or (side=='R' and hi>=p*(1-TOL)): st='touch'
            else:
                if (side=='S' and c<p*(1-BRK)) or (side=='R' and c>p*(1+BRK)): L['brk']=B[j][0];break
                if (side=='S' and hi>=p*(1+REV)) or (side=='R' and lo<=p*(1-REV)): L['holds'].append(B[j][0]);st='wait'
    return out
def fake_hist(B):
    if len(B)<260: return
    Ls=levels_pit(B)
    for i in range(60,len(B)-14):
        t=B[i][0];last=B[i];prev=B[i-1];c=last[3];lo=min(last[1],prev[1])
        for L in Ls:
            p=L['p']
            if not(p<=c<=p*1.03) or not(p*0.92<=lo<=p*0.99): continue
            h=sum(1 for x in L['holds'] if x<t)
            if L['t0']>=t or (L['brk'] and L['brk']<=t) or h<3: continue
            if min(x[3] for x in B[i-5:i-1])>p and (prev[3]<p or last[1]<=p*0.99):
                f=feats(B,i,p,lo,h,SPY)
                if not f: continue
                y=0
                for x in B[i+1:i+14]:
                    if x[2]>=c*1.05: y=1;break
                    if x[3]<lo: break
                FW=B[i+1:i+14];FCOLLECT.append((t,None,[f[n] for n in FEATS],y,([x[2]/c-1 for x in FW],[x[1]/c-1 for x in FW],[x[3]/c-1 for x in FW],lo/c-1)))
def relearn(data,old,years,pos_idx=None):
    # returns the model to use (old or retrained) with fresh validation numbers in ['info']
    try: import numpy as np
    except Exception: return old
    keep=dict(old,info=dict(old['info'],transfer=True,retrained=False,auc_new=None,auc_old=None,total=len(data)))  # not enough local data to judge
    if len(data)<200: return keep
    now=ny_now();cutd=d.datetime(now.year-years,now.month,1,tzinfo=d.timezone.utc);cut_ts=cutd.timestamp()
    T=np.array([a[0] for a in data],float);X=np.array([a[2] for a in data],float);Y=np.array([a[3] for a in data],float)
    tr=T<cut_ts;te=~tr
    if te.sum()<60: return keep
    def auc(p,y):
        r=p.argsort().argsort()+1;n1=y.sum();n0=len(y)-n1
        return float((r[y==1].sum()-n1*(n1+1)/2)/(n1*n0)) if n1 and n0 else 0.5
    def pred(m): return 1/(1+np.exp(-(((X-np.array(m['mu']))/np.array(m['sd']))@np.array(m['w'])+m['b'])))
    ao=auc(pred(old)[te],Y[te]);an=None;new=None;use=dict(old)
    if tr.sum()>=500:
        mu=X[tr].mean(0);sd=X[tr].std(0)+1e-9;Z=(X[tr]-mu)/sd;w=np.zeros(X.shape[1]);b=0.0
        for _ in range(3000):
            p=1/(1+np.exp(-(Z@w+b)));w-=0.3*(Z.T@(p-Y[tr])/tr.sum()+0.01*w);b-=0.3*(p-Y[tr]).mean()
        new=dict(w=[float(x) for x in w],b=float(b),mu=[float(x) for x in mu],sd=[float(x) for x in sd])
        Pn=pred(new);new['cut']=[float(np.quantile(Pn[tr],1/3)),float(np.quantile(Pn[tr],2/3))]
        an=auc(Pn[te],Y[te])
        if an>ao+0.003: use=new
    P=pred(use);cut=use['cut']
    def grades(m): return {g:[int((m&sel).sum()),round(100*float(Y[m&sel].mean()),1) if (m&sel).sum() else None] for g,sel in (('C',P<cut[0]),('B',(P>=cut[0])&(P<cut[1])),('A',P>=cut[1]))}
    info=dict(n_train=int(tr.sum()) if use is new else old['info']['n_train'],n_test=int(te.sum()),base_test=round(100*float(Y[te].mean()),1),test=grades(te),
        retrained=use is new,auc_new=round(an,3) if an is not None else None,auc_old=round(ao,3),since=cutd.date().isoformat(),total=len(data))
    if pos_idx is not None:
        mid=(X[:,pos_idx]>=MID[0])&(X[:,pos_idx]<=MID[1]);info['test_mid']=grades(te&mid);info['base_test_mid']=round(100*float(Y[te&mid].mean()),1) if (te&mid).sum() else None
    use['info']=info;return use
# --- Strategy lab + paper trading. Every run replays thousands of simulated trades over all history with a grid of
# exit rules (target, stop, grade filter). The rule with the best average net result on the older data becomes the
# champion; its result on the recent years it never saw is reported next to it. New suggestions are then paper-traded
# forward with the champion rule (virtual money only: nothing is ever sent to a broker).
COST=0.002  # round-trip cost assumed per simulated trade
GRID={'ct':([0.04,0.06,0.08,0.10,0.15,None],[0.05,0.08,0.12,0.20,None],(0.06,None)),'fake':([0.03,0.05,0.08,0.12,None],['wick',0.05,0.08,0.12,None],(0.05,'wick'))}
MAXD={'mj':60,'lp':60,'ins':60,'tl':40,'pt':40,'sch':40,'dip':60,'gap':20,'ct':60,'fake':65,'fake4':30,'pat':40,'pat4':20,'pat1':7};DEFAULT_PT={'mj':dict(T=None,S=None,f='all'),'lp':dict(T=None,S=None,f='all'),'ins':dict(T=0.15,S=None,f='all'),'tl':dict(T=None,S='wick',f='all'),'pt':dict(T=None,S='wick',f='all'),'sch':dict(T=SCH['tgt'],S=None,f='all'),'dip':dict(T=DIP['tgt'],S=None,f='all'),'gap':dict(T=None,S=None,f='all'),'pat':dict(T=None,S='wick',f='all'),'pat4':dict(T=None,S='wick',f='all'),'pat1':dict(T=None,S='wick',f='all'),'ct':dict(T=0.06,S=None,f='all'),'fake':dict(T=0.05,S='wick',f='all'),'fake4':dict(T=0.03,S='wick',f='all')}
def lab(kind,data,model,years,pos_idx=None):
    try: import numpy as np
    except Exception: return None
    if pos_idx is not None: data=[a for a in data if MID[0]<=a[2][pos_idx]<=MID[1]]
    if len(data)<300: return None
    now=ny_now();cut=d.datetime(now.year-years,now.month,1,tzinfo=d.timezone.utc).timestamp()
    T_=np.array([a[0] for a in data],float);X=np.array([a[2] for a in data],float)
    H=np.array([a[4][0] for a in data]);L=np.array([a[4][1] for a in data]);C=np.array([a[4][2] for a in data]);W=np.array([a[4][3] for a in data])
    P=1/(1+np.exp(-(((X-np.array(model['mu']))/np.array(model['sd']))@np.array(model['w'])+model['b'])));c0,c1=model['cut']
    F={'all':np.ones(len(data),bool),'AB':P>=c0,'A':P>=c1};tr=T_<cut;va=~tr;K=H.shape[1];rows=np.arange(len(data))
    def first(m):
        i=m.argmax(1);i[~m.any(1)]=K;return i
    def sim(T,S):
        ti=first(H>=T) if T else np.full(len(data),K);R=C[:,-1].copy()
        if S=='wick':
            si=first(C<W[:,None]);st=(si<ti)&(si<K);R[st]=C[rows[st],si[st]];tg=(ti<=si)&(ti<K)
        else:
            si=first(L<=-S) if S else np.full(len(data),K);st=(si<=ti)&(si<K);R[st]=-S if S else 0;tg=(ti<si)&(ti<K)
        if T: R[tg]=T
        return R-COST
    def stat(R,m): return dict(n=int(m.sum()),win=round(100*float((R[m]>0).mean())),avg=round(100*float(R[m].mean()),2)) if m.sum() else dict(n=0,win=None,avg=None)
    Ts,Ss,base=GRID[kind];res=[]
    for T in Ts:
        for S in Ss:
            R=sim(T,S)
            for f,m in F.items():
                if (m&tr).sum()>=150 and (m&va).sum()>=30: res.append(dict(T=T,S=S,f=f,tr=stat(R,m&tr),va=stat(R,m&va)))
    if not res: return None
    res.sort(key=lambda r:-r['tr']['avg']);Rb=sim(*base);good=[r for r in res if r['va']['avg']>0]
    return dict(champ=(good or res)[0],valid_ok=bool(good),top=res[:5],base=dict(T=base[0],S=base[1],f='all',tr=stat(Rb,tr),va=stat(Rb,va)),sims=len(data)*len(Ts)*len(Ss),signals=len(data),since=d.datetime.fromtimestamp(cut,d.timezone.utc).date().isoformat())
def plab(data,model,weekly,years=3,span=8):
    # Portfolio lab for "buy the fallen stock" signals: a real portfolio with limited slots, not an average per trade.
    # Rules are ranked on the older window by yearly return / worst drawdown; the winner is then reported on the
    # most recent years, which neither it nor the scoring model was fitted on, next to an equal-weight buy-and-hold
    # of the same stocks (the fair benchmark, since the stock list is today's survivors).
    import math
    if len(data)<400 or len(DAYS)<1500: return None
    di={x:i for i,x in enumerate(DAYS)};now=ny_now().date();cutd=d.date(now.year-years,now.month,1);a0=d.date(cutd.year-span,cutd.month,1)
    days_i=[i for i,x in enumerate(DAYS) if x>=a0]
    if not days_i: return None
    start=days_i[0];mid=next((i for i,x in enumerate(DAYS) if x>=cutd),None);end=len(DAYS)-1
    if mid is None or mid-start<500 or end-mid<250: return None
    sig={}
    for t,k,f,y,(H,L,C,_) in data:
        i=di.get(ny_date(t))
        if i is not None and i>=start-1:
            z=model['b']+sum(model['w'][j]*((f[j]-model['mu'][j])/model['sd'][j]) for j in range(len(f)))
            sig.setdefault(i,[]).append((1/(1+math.exp(-z)),C,L))
    thr={'all':0,'AB':model['cut'][0],'A':model['cut'][1]};cost=COST/2
    def run(N,f,stop,a,b):
        cash=1.0;pos=[];eq=[];n=0
        for i in range(a,b+1):
            keep=[]
            for p in pos:
                k=i-p[0]
                if k>=1 and stop and p[3][k-1]<=-stop: cash+=p[1]*(1-stop)*(1-cost);continue
                if k>=59: cash+=p[1]*(1+p[2][59])*(1-cost)
                else: keep.append(p)
            pos=keep;val=cash+sum(p[1]*(1+p[2][max(i-p[0]-1,0)]) if i>p[0] else p[1] for p in pos)
            for pr,C,L in sorted(sig.get(i-1,[]),key=lambda x:-x[0]):
                if len(pos)>=N or pr<thr[f]: break
                amt=min(val/N,cash)
                if amt<=0: break
                cash-=amt;pos.append([i,amt*(1-cost),C,L]);n+=1
            eq.append(cash+sum(p[1]*(1+p[2][min(i-p[0],59)]) for p in pos))
        yrs=(DAYS[b]-DAYS[a]).days/365.25;pk=0;dd=0
        for v in eq: pk=max(pk,v);dd=min(dd,v/pk-1)
        return dict(cagr=round((max(eq[-1],1e-9)**(1/yrs)-1)*100,1),maxdd=round(dd*100),n=n)
    res=[]
    for f in ('all','AB','A'):
        for N in (10,20):
            for stop in (None,0.12,0.20):
                tr=run(N,f,stop,start,mid-1)
                if tr['n']>=40: res.append(dict(T=None,S=stop,f=f,N=N,tr=tr,va=run(N,f,stop,mid,end)))
    if not res: return None
    res.sort(key=lambda r:-(r['tr']['cagr']/max(1,-r['tr']['maxdd'])))
    base=next((r for r in res if (r['f'],r['N'],r['S'])==('all',10,None)),res[-1])
    # fair benchmark over the recent window, from weekly closes
    cut_ts=d.datetime(cutd.year,cutd.month,cutd.day,tzinfo=d.timezone.utc).timestamp();acc={}
    for B in weekly:
        x=[b for b in B if b[0]>=cut_ts]
        if len(x)>years*40 and x[0][0]<cut_ts+21*86400:
            for b in x: v=acc.setdefault(wk(b[0]),[0.0,0]);v[0]+=b[3]/x[0][3];v[1]+=1
    ks=sorted(k for k,v in acc.items() if v[1]>=20);bench=None
    if len(ks)>50:
        ew=[acc[k][0]/acc[k][1] for k in ks];pk=0;dd=0
        for v in ew: pk=max(pk,v);dd=min(dd,v/pk-1)
        bench=dict(cagr=round((ew[-1]**(1/((DAYS[end]-cutd).days/365.25))-1)*100,1),maxdd=round(dd*100))
    return dict(port=True,champ=res[0],valid_ok=res[0]['va']['cagr']>0,base=base,bench=bench,sims=sum(r['tr']['n']+r['va']['n'] for r in res),signals=len(data),since=cutd.isoformat(),start=a0.isoformat())
def paper(e,tl):
    # forward virtual trade: bought at the open of the first session after the suggestion was first shown
    pt=e['pt'];bars=[b for b in tl if b[0]>e['first']]
    if not bars: return
    en=bars[0][4];pt['entry']=round(en,2);T,S=pt['T'],pt['S'];r=None
    for k,b in enumerate(bars):
        if isinstance(S,float) and b[2]<=en*(1-S): r=-S
        elif T and b[1]>=en*(1+T): r=T
        elif S=='wick' and e['stop'] and b[3]<e['stop']: r=b[3]/en-1
        elif k+1>=pt['maxd']: r=b[3]/en-1
        if r is not None: pt.update(status='closed',ret=round(100*(r-COST),2),exit=b[0]);return
    pt.update(status='open',ret=round(100*(bars[-1][3]/en-1),2))
def validity(fake,fake4,ccand,pats,gps,dps,scs):
    # Every suggestion carries how long it stays valid for a NEW entry: vl = units left after today, vu = unit
    # (w weeks, s sessions, b4 / b1 = 4-hour / 1-hour bars). It is removed when that runs out, when its target is
    # touched, or when its own cancel condition (a close below the stop, where the setup has one) is met.
    for f in fake: f['vl']=3-f['age'];f['vu']='w'
    for f in fake4: f['vl']=(9-f['age'])//2;f['vu']='s'
    for g in gps: g['vl']=2-g['age'];g['vu']='s'
    for p in pats: p['vl']=PCFG[p['tf']]['fresh']-1-p['age'];p['vu']={'d':'s','h4':'b4','h1':'b1'}[p['tf']]
    for c in ccand: c['vl']=10-c.get('age',0);c['vu']='s'
    for x in dps: x['vl']=DIP['fresh']-x['age'];x['vu']='s'
    for x in scs: x['vl']=SCH['fresh']-x['age'];x['vu']='s'
def grp(h): return '1' if h==1 else '2-3' if h<=3 else '4-6' if h<=6 else '7+'
def run_market(mid,base):
    global MK,MODEL,CMODEL,FCOLLECT,COLLECT
    MK=MARKETS[mid];MODEL,CMODEL=base;P='' if mid=='us' else mid.upper()+'_'
    DAYS.clear();SPY.clear();SPY.update(spy_map());FCOLLECT=[];COLLECT=[]
    rows=[l.split('\t') for l in open(os.path.join(H,MK['tickers']),encoding='utf8').read().splitlines() if l.strip()]
    S=[r[0].strip() for r in rows];names={r[0].strip():r[1].strip() for r in rows if len(r)>1};cev=[];cbase={};ccand=[]
    with cf.ThreadPoolExecutor(12) as ex: data=list(ex.map(get,S))
    okn=sum(1 for x in data if x)
    if okn<MK['minok'] or not SPY:
        print(P+'ERROR',f'only {okn} of {len(S)} stocks downloaded (index data: {bool(SPY)})');return None
    MODEL=relearn(FCOLLECT,MODEL,5,FEATS.index('pos'));CMODEL=relearn(COLLECT,CMODEL,3)
    labs={'fake':lab('fake',FCOLLECT,MODEL,5,FEATS.index('pos')),'ct':plab(COLLECT,CMODEL,[x[0] for x in data if x])}
    fake=[];fake4=[];tails={};pats=[];gps=[];dps=[];scs=[];pbs=[];tls=[];ptr=[];mjs=[];lps=[];fbs=[]
    for s,X in zip(S,data):
        if not X or len(X[0])<260: continue
        B,ct,X4,tl,pts,gp,dp,sc_,pb_,tl_,pt_,mj_,lp_,fb_=X;fbs+=fb_;mjs+=mj_;lps+=lp_;tails[s]=tl;pats+=pts;gps+=gp;dps+=dp;scs+=sc_;pbs+=pb_;tls+=tl_;ptr+=pt_
        if ct:
            cev+=ct[0];ccand+=ct[2]
            for m,x in ct[1].items():
                bb=cbase.setdefault(m,[0.0,0.0,0]);bb[0]+=x[0];bb[1]+=x[1];bb[2]+=x[2]
        lv,e=track(B)
        fake4+=fakeouts4h(s,lv,X4,B);fake+=fakeouts(s,lv,B)
    fake.sort(key=lambda f:(f['side']!='دعم',-(f.get('pr') or 0),f['age']))
    cst=ct_stats(cev,cbase)
    ccand=[dict(c,vd=cst[c['k']]['vd'],dir=cst[c['k']]['dir']) for c in ccand if c['k'] in cst and cst[c['k']]['vd']!='none']
    for c in ccand:
        # what this market's own history supports: buy against the crowd, buy with the crowd (only where the
        # opposite fails and the average 60-day gain is worth it), or avoid buying
        if c['vd']=='win': c['act']='buy_contra' if c['dir']>0 else 'avoid'
        elif MK.get('with_crowd') and c['dir']<0 and cst[c['k']]['raw60']>=3: c['act']='buy_with'
    ccand=[c for c in ccand if 'act' in c]
    ccand.sort(key=lambda c:c['date'],reverse=True)
    keep=[];seen=set()
    for c in ccand:
        if c['act'].startswith('buy'):
            c['tgt']=round(c['sig']*(1+CT_TMUL*cst[c['k']]['raw60']/100),2)
            sc=cscore(c.get('f'))
            if sc: c['pr'],c['grade']=sc
            if c['mx']>=c['tgt']: continue  # already reached its target once: drop it
        if (c['s'],c['act']) in seen: continue  # newest signal per stock only
        seen.add((c['s'],c['act']));keep.append(c)
    ccand=keep
    dcs=donch(tails) if mid=='us' else []
    if mid=='us':
        try: ccand+=ct_extra(cst,tails,P)
        except Exception as e: print(P+'CT_EXTRA_ERROR',str(e)[:120])
    for c in ccand: c.pop('f',None)
    pats.sort(key=lambda p:({'d':0,'h4':1,'h1':2}[p['tf']],p['age'],-p['rew']/max(p['risk'],0.1)))
    gps.sort(key=lambda g:(g['age'],g['gap']))
    dps.sort(key=lambda x:(x['age'],-x['depth']))
    scs.sort(key=lambda x:(x['age'],-x['cnt']))
    pbs.sort(key=lambda x:(x['age'],-x['depth']))
    INSD=insiders() if mid=='us' else None
    mkt=(INSD or {}).get('mkt')
    for x in mjs: x['grade']=None if x['state']!='buy' else 'C' if not x['calm'] else 'A' if (mkt is not None and mkt<0) else 'B'
    try:   # stocks outside the index (most insider buys): fetch their bars too, so their suggestions are entered and graded
        xtra=sorted({e['s'] for e in json.load(open(LOGF,encoding='utf8')) if e.get('mk','us')==mid and e['s'] not in tails and (e['status']=='open' or (e.get('pt') or {}).get('status')!='closed')}|{x['s'] for x in (INSD or {}).get('list') or [] if x['s'] not in tails})[:80]
        with cf.ThreadPoolExecutor(8) as ex: got=list(ex.map(lambda s_:_ydaily(s_,260),xtra))
        for s_,Bx in zip(xtra,got):
            if Bx: tails[s_]=[(ny_date(x[0]).isoformat(),x[2],x[3],x[4],x[1]) for x in Bx[-150:]]
        print(P+'EXTRA',len(xtra),'symbols outside the index;',sum(1 for b in got if b),'downloaded')
    except Exception as e: print(P+'EXTRA_ERROR',str(e)[:120])
    fake,fake4,ccand,pats,gps,perf,dps,scs=selflearn(fake,fake4,ccand,tails,labs,pats,gps,dps,scs,tls,ptr,(INSD or {}).get('list') or [],mjs,lps)
    validity(fake,fake4,ccand,pats,gps,dps,scs)
    tls=[x for x in tls if perf['cats'].get('tl',{}).get('on',True)];tls.sort(key=lambda x:(x['age'],-x['touches']))
    ptr=[x for x in ptr if perf['cats'].get('pt',{}).get('on',True)];ptr.sort(key=lambda x:(x['age'],-x['rew']))
    for x in tls+ptr: x['lim']=round(min(x['ref']*1.02,x['tgt']*0.995),2);x['missed']=x['cur']>x['lim']
    print(P+'SUMMARY',okn,'stocks',len(FCOLLECT),'historical false-breakout signals',len(COLLECT),'historical contrarian signals')
    print(P+'MODELS',json.dumps({k:{x:m['info'].get(x) for x in ('retrained','transfer','auc_new','auc_old','n_train','n_test','since','total')} for k,m in (('fake',MODEL),('ct',CMODEL))}))
    print(P+'LAB',json.dumps({k:(v and dict(champ=v['champ'],base=v['base'],sims=v['sims'])) for k,v in labs.items()}))
    print(P+'PAPER',json.dumps(dict(all=perf['paper']['all'],champ=perf['paper']['champ'])))
    print(P+'PERF',json.dumps(dict(cats=perf['cats'],resolved_today=perf['today']),ensure_ascii=False))
    print(P+'FAKEOUTS',json.dumps(fake,ensure_ascii=False))
    print(P+'FAKEOUTS_4H',json.dumps(fake4,ensure_ascii=False))
    print(P+'PATTERNS',json.dumps([{k:v for k,v in x.items() if k not in ('chart','geo')} for x in pats]))
    print(P+'GAPS',json.dumps(gps))
    print(P+'DIPS',json.dumps(dps))
    print(P+'SCHOOLS',json.dumps(scs))
    print(P+'PULLBACKS',json.dumps([{k:v for k,v in x.items() if k not in ('chart','mal')} for x in pbs]))
    print(P+'TREND_TRAP',json.dumps([{k:v for k,v in x.items() if k!='geo'} for x in tls]))
    print(P+'PATTERN_TRAP',json.dumps([{k:v for k,v in x.items() if k!='geo'} for x in ptr]))
    print(P+'CONTRARIAN_STATS',json.dumps(cst))
    print(P+'CONTRARIAN_CANDIDATES',json.dumps(ccand))
    need={x['s'] for x in fake+fake4+gps+dps+scs+ccand+[p for p in pats if p['tf']=='d']}
    charts={x:[[round(b[4],2),round(b[1],2),round(b[2],2),round(b[3],2)] for b in tails[x][-90:]] for x in need if x in tails}
    M=dict(charts=charts,fake=fake,fake4=fake4,gaps=gps,dips=dps,dstats=DIP_STATS[mid],schools=scs,sstats=SCH_STATS[mid],dcmp=DIP_CMP[mid],gstats=GAP_STATS[mid],gcmp=GAP_CMP[mid],audit=AUDIT[mid],tl=tls,tlstats=TL_STATS,pt=ptr,ptstats=PT_STATS,pton=perf['cats'].get('pt',{}).get('on',True),tlon=perf['cats'].get('tl',{}).get('on',True),pb=pbs,pbstats=PB_STATS[mid],pbtf=PB_TF[mid],pats=pats,pstats=PAT_STATS[mid],pall=PAT_ALL[mid],h4=MK['h4'],model=MODEL['info'],cmodel=CMODEL['info'],perf=perf,ct=dict(st=cst,cand=ccand,n=len(cev)),names=names,stocks=okn)
    mjs.sort(key=lambda x:(x['state']!='buy',{'A':0,'B':1,'C':2}.get(x.get('grade'),3),-x['dist']));M['mj']=dict(list=mjs,stats=MJ_STATS,mkt=mkt,tf=MJ_TF)
    lps.sort(key=lambda x:(x['state']!='buy',-x['npts'],x['dist']));M['lp']=dict(list=lps[:40],total=len(lps),stats=LP_STATS)
    if mid=='us':
        try: M['fx']=forex();print(P+'FOREX',M['fx']['ok'],'of',M['fx']['n'],'pairs;',sum(1 for x in M['fx']['list'] if x['state']=='buy'),'breaks',sum(1 for x in M['fx']['list'] if x['state']=='wait'),'waiting')
        except Exception as e: print(P+'FOREX_ERROR',str(e)[:160])
    try:   # live record of the contrarian buys; ct has no stop, so a loss only shows when the 88-day horizon ends
        lg=[e for e in json.load(open(LOGF,encoding='utf8')) if e.get('mk','us')==mid and e['kind']=='ct'];rec={}
        for k in ('panic','lo52'):
            E=[e for e in lg if e['cat']=='ct|'+k];op=[e for e in E if e['status']=='open' and (e.get('pt') or {}).get('ret') is not None]
            rec[k]=dict(n=len(E),w=sum(e['status']=='win' for e in E),l=sum(e['status']=='loss' for e in E),open=sum(e['status']=='open' for e in E),avg=round(sum(e['pt']['ret'] for e in op)/len(op),1) if op else None,under=sum(1 for e in op if e['pt']['ret']<0),since=min([e['first'] for e in E],default=None))
        M['ctrec']=rec;M['ctx']=CT_X;M['ctacct']=CT_ACCT
        M['ctall']=[dict(s=e['s'],k=e['cat'].split('|')[1],x=e['cat'].endswith('|x'),d=e['d'],g=e.get('grade'),tgt=e.get('tgt'),entry=(e.get('pt') or {}).get('entry'),ret=(e.get('pt') or {}).get('ret'),st=e['status'],ex=(e.get('pt') or {}).get('exit')) for e in sorted(lg,key=lambda e:e['d'],reverse=True)]
        fo=ct_follow(lg)
        if fo: M['ctall'],M['cts'],M['ctrec']=fo
    except Exception as e: print(P+'CTREC_ERROR',str(e)[:120])
    M['dc']=dict(list=dcs,stats=DC_STATS);print(P+'DONCH',len(dcs),'stocks')
    fbs.sort(key=lambda x:(not(-8<x['chg'] and x['cur']<=x['sig']*1.02),abs(x['chg'])));M['fb']=dict(list=fbs,stats=FB_STATS);print(P+'FAILB',len(fbs),'stocks')
    M['ins']=INSD;M['insstats']=INS_STATS;M['insgrade']=INS_GRADE;M['inscouncil']=INS_COUNCIL
    print(P+'INSIDERS',json.dumps(M['ins'] and dict(mkt=M['ins']['mkt'],on=M['ins']['on'],seen=M['ins']['seen'],list=[{k:v for k,v in x.items() if k!='geo'} for x in M['ins']['list']]),ensure_ascii=False))
    M['trades']=build_trades(M)
    ER=earnings_soon() if mid=='us' else {};M['earn_ok']=bool(ER)
    for x in M['trades']+M.get('tl',[])+M.get('pt',[])+M.get('pb',[])+((M.get('ins') or {}).get('list') or []):
        if x['s'] in ER: x['earn']=ER[x['s']]
    print(P+'EARNINGS',len(ER),'symbols report in the next days;',sum(1 for x in M['trades']+M.get('tl',[])+M.get('pt',[])+((M.get('ins') or {}).get('list') or []) if 'earn' in x),'of the listed trades')
    print(P+'TRADES',json.dumps([{k:v for k,v in t.items() if k not in ('chart','geo')} for t in M['trades'][:12]],ensure_ascii=False))
    return M
HIDE=('fake','fake4','pat4','pat1')   # dropped from the blotter by the review panel: break-even after costs or tiny samples. Still tracked in the background.
FALL=('dip','ct','gap')                # one correlated bet: buying stocks that have just fallen
# --- Audit of every suggestion type (Nov 2026). Twenty independent re-tests, one per type and market, each rebuilt the
# rule point-in-time on the full history and traded it as the blotter does (next open, the tool's target and stop,
# 0.2% cost). A type is kept only if its average net result is positive, it beats the equal-weight market over the
# same holding window, both halves of history are positive, the month-clustered t is 2 or more and it has 200+
# trades. Everything else is removed from the blotter and from the hourly signals: "unproven" = positive but not
# distinguishable from the market or from chance, "drop" = loses or lags the market. Most removed types do make
# money in absolute terms; what they lack is an edge over simply holding the market.
# Rows: [name, verdict, trades, win %, average net %, excess over the market %, note].
AUDIT_OFF={'us':('sch','fake','pat','ct','gap|2-4%'),'sa':('sch','fake','pat','ct','gap|2-4%','gap|7%+')}
AUDIT={'us':[['الهبوط العميق','keep',5329,83.1,4.31,1.21,'القاعدة بلا وقف؛ أي وقف يضعفها'],
  ['فجوة هبوط 4% فأكثر','keep',3596,64.3,2.16,0.79,'الأقوى فجوات 7%+ (فرق +1.45%)'],
  ['الهبوط من القمة','keep',18773,58.8,1.23,0.33,'أفضلية صغيرة وضعفت منذ 2000'],
  ['فجوة هبوط 2–4%','unproven',5888,68.6,1.15,0.18,'تربح مع السوق فقط'],
  ['توافق المدارس','unproven',2782,64.1,1.61,0.05,'الربح كله من صعود السوق'],
  ['نمط هابط · 4 ساعات','unproven',131,50.4,0.50,0.31,'131 صفقة فقط، والوتد يخسر'],
  ['نمط هابط · يومي','drop',1391,55.7,0.91,-0.09,'لا يتفوّق على السوق'],
  ['نمط هابط · ساعة','drop',493,42.2,-0.02,0.01,'الأهداف أصغر من التكلفة'],
  ['كسر كاذب أسبوعي','drop',1170,59.7,0.16,-0.55,'الخسارة المتوسطة أكبر من الربح المتوسط'],
  ['كسر كاذب · 4 ساعات','drop',122,56.6,-0.53,-0.68,'يخسر بعد التكلفة'],
  ['عكس المتداولين (ذعر / قاع 52 أسبوعاً)','drop',15004,75.5,1.03,-0.44,'يربح أقل من السوق للمدة نفسها']],
 'sa':[['الهبوط العميق','keep',1046,82.6,5.52,2.32,'القاعدة بلا وقف؛ أي وقف يضعفها'],
  ['فجوة هبوط 4–7%','keep',508,74.0,3.28,1.62,''],
  ['فجوة هبوط 2–4%','unproven',912,72.8,1.72,0.97,'قوة الدليل تحت 2'],
  ['فجوة هبوط 7%+','unproven',372,75.8,3.27,1.47,'قوة الدليل 0.5 فقط'],
  ['اختراق قمة 52 أسبوعاً (مع المتداولين)','unproven',1369,78.0,1.07,0.64,'قوة الدليل 0.5 فقط'],
  ['نمط هابط · ساعة و4 ساعات','unproven',418,43.3,0.18,0.14,'الوتد يخسر، والقناة 87 صفقة فقط'],
  ['نمط هابط · يومي','unproven',361,49.3,0.16,0.04,'النصف الثاني يخسر'],
  ['توافق المدارس','drop',312,55.0,-0.71,0.79,'يخسر'],
  ['كسر كاذب أسبوعي','drop',202,42.6,-0.63,-0.42,'يخسر في نصفي التاريخ'],
  ['الهبوط من القمة','drop',3322,49.9,-0.24,0.08,'يخسر مع الوقف']]}
def audit_off(cat,mid=None):
    return any(cat==p or (('|' not in p) and cat.startswith(p)) for p in AUDIT_OFF[mid or MK['id']])
def build_trades(M):
    # One ranked blotter of every buy setup whose conditions are complete.
    # - Setups whose study has NO stop (deep dip, all-schools, gap) are shown as "no stop" and sized from the loss of
    #   the worst 5% of their historical trades, not from an untested stop; their expected value uses the average loser.
    # - lim = the highest price worth paying (2% above the signal's reference price). Above it the row is "missed".
    # - Fall-buying setups are one bet: the best 3 are shown and share ONE risk budget, the rest are folded.
    T=[];ch=M.get('charts',{});lc=((M.get('perf') or {}).get('labs') or {}).get('ct') or {};champ=lc.get('champ') if lc.get('port') and lc.get('valid_ok') else None
    ds=M.get('dstats') or {};ss=M.get('sstats') or {}
    def add(kind,x,entry,stop,tgt,conf,date,d,base=None,ref=None,loss=None,al=None,exitby=None,fam=None):
        if kind in HIDE: return
        # A target defined as a % from the signal price is re-based to the latest price when the stock has fallen
        # since: the stated confidence was measured for that % move, not for a longer one.
        if base and entry and tgt and entry<base:
            t2=entry*tgt/base
            if t2<tgt: d=dict(d,tgt0=round(tgt,2));tgt=t2
        if loss: stop=entry*(1-loss/100)
        if not(entry and stop and tgt) or not(stop<entry<tgt): return
        if audit_off(x.get('cat') or kind): return
        rew=(tgt/entry-1)*100;risk=(1-stop/entry)*100;p=(conf or 50)/100;ev=p*rew-(1-p)*(al or risk)
        lim=round(min(ref*1.02,tgt*0.995),2) if ref else None
        T.append(dict(kind=kind,fam=fam or ('fall' if kind in FALL else kind),s=x['s'],entry=round(entry,2),stop=round(stop,2),tgt=round(tgt,2),rew=round(rew,1),risk=round(risk,1),rr=round(rew/risk,2),conf=conf,ev=round(ev,2),er=round(ev/risk,2),
            date=date,d=d,vl=x.get('vl'),vu=x.get('vu'),lim=lim,missed=bool(lim and entry>lim),nostop=bool(loss),exitby=exitby,chart=x.get('chart') or ch.get(x['s']),geo=x.get('geo')))
    for f in M.get('fake',[]):
        if f['side']=='دعم': add('fake',f,f['cur'],f['ext'],f['T'][0],f.get('adj') or f.get('pr'),f['wk'],dict(level=f['level'],grade=f.get('grade'),pos=f.get('pos'),holds=f.get('holds'),pen=f.get('pen')),f['close'])
    for f in M.get('fake4',[]): add('fake4',f,f['cur'],f['ext'],f['T'][0],f.get('adj'),f['wk'],dict(level=f['level'],pos=f.get('pos'),holds=f.get('holds'),pen=f.get('pen')))
    for p in M.get('pats',[]): add({'d':'pat','h4':'pat4','h1':'pat1'}[p['tf']],p,p['cur'],p['stop'],p['tgt'],p.get('adj'),p['date'],dict(typ=p['typ']),ref=p['close'])
    for g in M.get('gaps',[]): add('gap',g,g['cur'],None,g['pc'],g.get('adj'),g['conf'],dict(gap=g['gap'],gapdate=g['date'],typ=g['typ'],ext=g['ext']),g['ref'],g['ref'],loss=max(5,(1-g['ext']/g['cur'])*100),al=max(3,(1-g['deep']/g['cur'])*100),exitby=20-g.get('age',0))
    for x in M.get('dips',[]): add('dip',x,x['cur'],None,x['tgt'],x.get('adj'),x['date'],dict(depth=x.get('depth'),hi=x.get('hi'),typ=x['typ'],ext=x['ext'],left=x.get('left')),x['ref'],x['ref'],loss=abs(ds.get('worst',-31)),al=abs(ds.get('al',-23)),exitby=x.get('left'))
    for x in M.get('schools',[]): add('sch',x,x['cur'],None,x['tgt'],x.get('adj'),x['date'],dict(cnt=x.get('cnt'),ok=x.get('ok'),rsi=x.get('rsi'),typ=x['typ'],ext=x['ext'],left=x.get('left')),x['ref'],x['ref'],loss=abs(ss.get('worst',-15)),al=abs(ss.get('al',-9)),exitby=x.get('left'))
    for c in (M.get('ct') or {}).get('cand',[]):
        if not c.get('act','').startswith('buy'): continue
        g=c.get('grade')
        if champ and g and not(champ['f']=='all' or (g!='C' if champ['f']=='AB' else g=='A')): continue
        add('ct',c,c['cur'],c['cur']*(1-((champ or {}).get('S') or 0.20)),c.get('tgt'),c.get('adj') or c.get('pr'),c['date'],dict(k=c['k'],act=c['act'],grade=g,sig=c['sig']),c['sig'],c['sig'],fam=None if c['act']=='buy_contra' else 'with')
    T=[t for t in T if t['ev']>0];T.sort(key=lambda t:(t['missed'],-t['er']))
    seen=set();U=[]
    for t in T:   # one row per stock: its best setup
        if t['s'] not in seen: seen.add(t['s']);U.append(t)
    live=[t for t in U if t['fam']=='fall' and not t['missed']];k=min(3,len(live))
    for n,t in enumerate(live): t['fold']=n>=3;t['share']=k;t['cluster']=len(live)
    return U
DATAF=os.path.join(H,'data.txt')   # last full result, so the light intraday refresh can rebuild the page
def render(D,out):
    tp=os.path.join(H,'template.html')
    if not os.path.exists(tp): tp=os.path.join(H,'template.txt')  # name used by the copy stored with the artifact
    if D.get('us'): D['us']['sec']=SECTORS;D['us']['secx']=SECTORS_X
    json.dump(D,open(DATAF,'w',encoding='utf8'),ensure_ascii=False)
    open(out,'w',encoding='utf8').write(open(tp,encoding='utf8').read().replace('__DATA__',json.dumps(D,ensure_ascii=False)).replace('__DATE__',D.get('date') or d.date.today().isoformat()))
# Sector of each stock (added 2026-12-22, owner approved): the page warns when three open trades share one sector.
# SECTORS: S&P 500 names by GICS sector (Wikipedia list). SECTORS_X: names outside the index by Nasdaq's own sector, which
# disagrees with GICS for about a quarter of the names, so the page marks them with "≈".
SECTORS={"صحة": "A ABBV ABT ALGN AMGN BAX BDX BIIB BMY BSX CAH CI CNC COO COR CRL CVS DGX DHR DVA DXCM ELV EW GEHC GILD HCA HSIC HUM IDXX ILMN INCY IQV ISRG JNJ LH LLY MCK MDT MRK MRNA MTD PFE PODD REGN RMD RVTY SOLV STE SYK TECH TMO UHS UNH VEEV VRTX VTRS WAT WST ZBH ZTS", "تقنية": "AAPL ACN ADBE ADI ADSK AKAM AMAT AMD ANET APH AVGO CDNS CDW CIEN COHR CRM CRWD CSCO CTSH DDOG DELL FFIV FICO FLEX FSLR FTNT GDDY GEN GLW HPE HPQ IBM INTC INTU IT JBL KEYS KLAC LITE LRCX MCHP MPWR MRVL MSFT MSI MU NOW NTAP NVDA NXPI OKTA ON ORCL P PANW PLTR PTC Q QCOM ROP SMCI SNDK SNPS STX SWKS TDY TEL TER TRMB TWLO TXN TYL VRSN WDAY WDC ZBRA", "استهلاك كمالي": "ABNB AMZN APTV AZO BBY BKNG CCL CMG CVNA DASH DECK DHI DPZ DRI EBAY EXPE F GM GPC GRMN HAS HD HLT LEN LOW LULU LVS MAR MCD MGM NCLH NKE NVR ORLY PHM RCL RL ROST SBUX SN TJX TPR TSCO TSLA ULTA WSM WYNN YUM", "مالي": "ACGL AFL AIG AIZ AJG ALL AMP AON APO ARES AXP BAC BEN BLK BNY BRK-B BRK.B BRO BX C CB CBOE CFG CINF CME COF COIN CPAY EG ERIE FDS FIS FISV FITB GL GPN GS HBAN HIG HOOD IBKR ICE IVZ JKHY JPM KEY KKR L MA MCO MET MRSH MS MSCI MTB NDAQ NTRS PFG PGR PNC PRU PYPL RF RJF RKT SCHW SPGI STT SYF TFC TROW TRV USB V WFC WRB WTW XYZ", "استهلاك أساسي": "ADM BF-B BF.B BG CASY CHD CL CLX COST DG DLTR EL GIS HRL HSY KDP KHC KMB KO KR MDLZ MKC MNST MO PEP PG PM SJM STZ SYY TGT TSN VYLR WMT", "صناعة": "ADP ALLE AME AOS AXON BA BE BR CARR CAT CHRW CMI CPRT CSX CTAS DAL DD DE DOV EFX EME EMR ETN EXPD FAST FDX FDXF FERG FIX FTV GD GE GEV GNRC GWW HII HON HONA HUBB HWM IEX IR ITW J JBHT JCI LDOS LHX LII LMT LUV MAS MMM NDSN NOC NSC ODFL OTIS PAYX PCAR PH PNR PWR ROK ROL RSG RTX SNA SWK TDG TT TXT UAL UBER UNP UPS URI VLTO VRSK VRT WAB WM XYL", "كهرباء ومرافق": "AEE AEP AES ATO AWK CEG CMS CNP D DTE DUK ED EIX ES ETR EVRG EXC FE LNT NEE NI NRG PCG PEG PNW PPL SO SRE VST WEC XEL", "مواد": "ALB AMCR APD AVY BALL CF CRH DOW ECL FCX IFF IP LIN LYB MLM MOS NEM NUE PKG PPG SHW STLD SW VMC", "عقار": "AMT ARE BXP CBRE CCI CPT CSGP DLR DOC EQIX ESS EXR FRT HST INVH IRM KIM MAA O PLD PSA REG SBAC SPG UDR VICI VMRK VTR WELL WY", "طاقة": "APA BKR COP CVX DVN EOG EQT EXE FANG HAL KMI MPC OKE OXY PSX SLB TPL TRGP VLO WMB XOM", "اتصالات وإعلام": "APP CHTR CMCSA DIS ECHO FOX FOXA GOOG GOOGL LYV META NFLX NWS NWSA OMC RDDT SKYD T TKO TMUS TTWO VZ"}
SECTORS_X={"صناعة": "AA AAON AEHR AGCO AIR ALG ANDE ARCB ATI ATR ATRO AVAV AVNT AVTR AWI AZZ BC BCO BCPC BDC BIO BMI BRKR BWXT CBT CC CCK CE CENX CGNX CLH CMC CNH COHU CP CR CRS CSL CSTM CSW CXT DCI DCO DRS DXPE DY EMN ENTG ESAB ESI EXP FLR FLS FSS FTAI FUL GFF GGG GOLD GTES GVA HAYW HEI HL HRI HUBG HXL IESC ITRI ITT JHX KALU KBR KMT KNX KTB KTOS KWR LECO LEU LSTR MDU MIDD MIR MKSI MLI MSM MTRN MTZ MWA MYRG NEU NPO NVT NXST OC OLN OSK OUST PLPC PRIM PRM PSIX PVH RBC REZI RGLD RIVN ROAD ROG RRX RS SAIA SEB SLGN SMG SNDR SPXC SSRM ST STRL SXI SXT SYM TEX THO TKR TM TRN TXG VFC VMI VNT VVV WDFC WERN WLK WSC WTS ZWS", "استهلاك كمالي": "AAL AAP ABG ABM ACM AEO AER AGX AIT ALGT ALK ALSN ALV AMN AMSC AN ANF APG ARMK ASH ASO ASTS ATMU AXTA AYI BABA BAH BBWI BCC BFAM BH BJ BJRI BKE BLBD BLDR BOOT BROS BURL BWA BYD CAKE CALX CAR CAVA CBRL CHDN CHEF CHH CHWY CNK CNM COLM CPNG CPRI CRAI CRI CROX CVCO CZR DAN DKNG DKS DLO DNOW DORM EAT EFOR ELF ETSY EXLS EXPO EZPW FCFS FCN FELE FIGS FIVE FLYW FND FOUR FTDR FTI FUN G GAP GATX GCT GEO GME GNTX GOLF GPI GPK GSAT GTX GXO H HGV HNI HOG HQY HRB HURN HWKN IBP IMAX INSW IRDM KBH KEX KFY KMX KSS LAD LCII LEA LION LKQ LLYVK LPG LTH LYFT M MAN MAT MATX MELI MHK MHO MMS MOD MSGE MTH MTN MUSA NOV NSIT NSP NUTX NYT OLLI ONON OPLN PAG PATK PAY PENN PFGC PHIN PII PK PLNT POOL PRKS PSMT PZZA QSR R RBA REAL RELY REYN RH RHI RPM RRR RSI RVLV RXO SBH SBLK SCI SE SEI SG SGI SHAK SHOO SIG SIRI SITE SKY SKYW SON SPHR SSD TDW TNET TNL TOL TPB TPC TTC TTEK TXRH UNF UNFI USFD VC VSAT VSEC VVX W WCC WEX WFRD WH WHR WINA WING WLDN WMG WMS WSO XMTR XPO YELP YUMC Z", "تقنية": "AAOI ACIW ACLS AEIS AGYS AI ALGM ALKT ALRM AMBA AMKR APLD APPF APPN ARM ARW ASX AVPT AVT AXTI AZTA BAND BHE BILL BL BLKB BOX BRZE BSY BZ CACI CARG CERT CLS CNXC CRDO CRUS CVLT CW DBX DIOD DOCN DOCS DOCU DOX DT DUOL DXC ENPH ESTC FIVN FLUT FORM FRSH FSLY GFS GLOB GTLB GWRE HUBS ICHR INOD INTA IONQ IOT IPGP KD KLIC LOGI LSCC MANH MDB MRCY MSTR MTCH MTSI MXL NCNO NET NTNX NXT OLED OMCL OSIS PATH PAYC PCOR PCTY PD PDFS PEGA PI PINS PL PLAB PLXS POWI PRGS PSN QLYS RMBS RNG S SAIC SANM SEDG SITM SLAB SMTC SNOW SNX SRAD SSNC SYNA TDC TEAM TENB TOST TSM TTD TTMI UCTT VECO VERX VIAV VICR VRNS VSH WK YOU ZETA ZM ZS", "مالي": "ABCB AFG AFRM AGO ALLY AMG APAM ASB ASST AUB AX AXS BANC BBT BFH BGC BHF BKU BMA BOH BOKF BPOP BWIN CACC CATY CBSH CG CIGI CNO CNS COLB COMP CRBG CUBI CVBF CWK DAVE EBC ECPG EEFT ENVA EQH ESNT EVR EWBC FAF FBP FCNCA FFBC FFIN FHB FHN FIBK FLG FNB FNF FULT GBCI GGAL GPGI GSHD HASI HCI HLI HLNE HOMB HWC INDB JEF JLL JXN KMPR KNSL LAZ LMND LNC LPLA MC MCY MKL MKTX MORN MTG NIC NU OMF ONB ORI PB PFSI PGY PIPR PJT PLMR PNFP PRI RDN RGA RIOT RLI RNR RNST RYAN SBCF SEIC SEZL SF SFBS SFNC SIGI SKWD SLM SNEX SOFI SSB STEP TBBK THG TRNO TRU TW UBSI UCB UMBF UNM UPST VAC VCTR VIRT VLY VOYA WAFD WAL WSBC WSFS WT WTFC WTM WULF ZION", "صحة": "ABCL ACAD ACHC ADMA ADPT ADUS AGIO ALC ALKS ALNY AMLX AMRX ANAB ANIP ARQT ARWR ASND ATRC AXGN AXSM BBIO BEAM BHVN BMRN CELC CHE CLDX COGT CORT CRSP CYTK DNLI DNTH DYN EHC ELAN ENOV ENSG ERAS ESTA EWTX EXEL EYE FTRE GH GKOS HAE HALO HIMS HRMY HROW ICUI IDYA IMNM IMVT INSM INSP IONS IRON IRTC JAZZ KNSA KOD KRYS KYMR LFST LGND LIVN LMAT LQDA MDGL MEDP MIRM MLYS MMSI MOH MSA NAMS NBIX NEO NEOG NKTR NTRA NVST OPCH ORKA OSCR PBH PCVX PEN PGNY PRAX PRCT PRGO PRVA PTCT PTGX PVLA RARE RCUS RDNT REPL RGEN RLAY ROIV RPRX RVMD RYTM SGRY SLS SMMT SRPT SRRK STOK SUPN TARS TEVA TFX TGTX THC TMDX TNDM TNGX TRVI TWST UFPT URGN UTHR VCYT VERA VKTX VRDN WGS WRBY XENE", "استهلاك أساسي": "ACI BRBR CAG CALM CELH COCO CPB DAR FMX FRPT GO INGR KN LW MZTI POST PPC PRMB SAM SFM SMPL SONO TAP", "عقار": "ADC AKR AMH APLE ARR BNL BRX BXMT COLD CTRE CUZ CVSA CXW DRH EGP ELS EPR EPRT FR GHC GLPI HHH HIW HR IRT KRC KRG LAMR LAUR LOPE LRN MAC NHI NLY NNN NTST OHI OUT PEB PECO REXR RHP RYN SBRA SKT SLG STAG STRA STWD SUI TAL UTI VNO WPC", "مواد": "AG B CDE CLF FBIN HYMC LPX MP PPTA SCCO TREX UFPI", "كهرباء ومرافق": "AM AROC AVA BIP CWEN CWST DTM EPD FN HTO HZN IDA KGS KNTK LNG NFG NJR OGE OGS OKLO ORA POR SR SWX TLN UGI WCN WES WTRG", "طاقة": "AMR AR BP BTU CHRD CLMT CNR CNX CRC CRGY CRK CVI DINO DK ENB GPOR HCC HESM HP LBRT LFUS MGY MPLX MTDR MUR NBR NE NOG OII OVV PAA PAGP PARR PBF POWL PR RRC SM TALO VNOM WTTR WWD YPF", "اتصالات وإعلام": "ATEN EXTR LBTYA TDS ZD"}
CT_STOP=0.20   # stop of the contrarian trades as the owner trades them: 20% under the signal price
def ct_follow(L):
    # Honest record of every logged contrarian buy (owner approved, 2026-12-22). The log keeps ct without a stop, so it could
    # only show wins until the 88-day horizon. Here each signal is replayed on daily bars the way it is traded: entry at the
    # first open after the signal was listed, not entered when that open is already at the target, stop 20% under the signal
    # price, exit at the target or after 60 sessions; when one day touches both, the stop counts. The same days in SPY beside it.
    # Returns (rows, summary, per-kind record) or None when prices are missing for more than a few names.
    L=[e for e in L if e['kind']=='ct' and e['cat'].split('|')[1]!='hi52']
    if not L: return None
    span=(ny_now().date()-d.date.fromisoformat(min(e['first'] for e in L))).days+10;S=sorted({e['s'] for e in L})
    with cf.ThreadPoolExecutor(12) as ex: got=dict(zip(['SPY']+S,ex.map(lambda s:_ydaily(s,span),['SPY']+S)))
    if not got['SPY'] or sum(1 for s in S if not got[s])>max(3,len(S)*0.05): return None
    B={s:[(ny_date(x[0]).isoformat(),*x[1:5]) for x in b] for s,b in got.items() if b};spy={x[0]:x for x in B['SPY']};rows=[]
    for e in sorted(L,key=lambda e:e['d'],reverse=True):
        r=dict(s=e['s'],k=e['cat'].split('|')[1],x=e['cat'].endswith('|x'),d=e['d'],g=e.get('grade'),tgt=e['tgt'],stop=round(e['entry']*(1-CT_STOP),2),entry=None,ret=None,ex=None);rows.append(r)
        if e['s'] not in B: r['st']='nodata';continue
        T=[b for b in B[e['s']] if b[0]>e['first']]
        if not T: r['st']='wait';continue
        en=T[0][1];r['entry']=round(en,2)
        if en>=r['tgt'] or en<=r['stop']: r['st']='skip';continue
        st,px='open',T[-1][4];day=T[-1]
        for k,b in enumerate(T):
            if b[3]<=r['stop']: st,px,day='loss',min(r['stop'],b[1]),b;break
            if b[2]>=r['tgt']: st,px,day='win',max(r['tgt'],b[1]),b;break
            if k>=59: st,px,day='end',b[4],b;break
        r['st']=st;r['ret']=round((px/en-1)*100,1);r['_r']=(px/en-1)*100-0.1
        if st!='open': r['ex']=day[0]
        else: r['cur']=round(px,2)
        a,z=spy.get(T[0][0]),spy.get(day[0]);r['_m']=(z[4]/a[1]-1)*100 if a and z else None
    def su(R):
        R=[r for r in R if '_r' in r];m=[r['_m'] for r in R if r['_m'] is not None];n=lambda k:sum(r['st']==k for r in R)
        return dict(n=len(R),w=n('win'),l=n('loss'),e=n('end'),o=n('open'),avg=round(sum(r['_r'] for r in R)/len(R),2) if R else None,spy=round(sum(m)/len(m),2) if m else None)
    sm=dict(all=su(rows),idx=su([r for r in rows if not r['x']]),ext=su([r for r in rows if r['x']]),skip=sum(r['st']=='skip' for r in rows),wait=sum(r['st'] in ('wait','nodata') for r in rows),since=min(e['first'] for e in L),at=ny_now().strftime('%Y-%m-%d %H:%M'));rec={}
    for k in ('panic','lo52'):
        R=[r for r in rows if r['k']==k and not r['x']];op=[r['ret'] for r in R if r['st']=='open'];u=su(R)
        rec[k]=dict(n=u['n'],w=u['w'],l=u['l'],e=u['e'],open=u['o'],avg=round(sum(op)/len(op),1) if op else None,under=sum(v<0 for v in op),all=u['avg'],spy=u['spy'],since=sm['since'])
    for r in rows: r.pop('_r',None);r.pop('_m',None)
    return rows,sm,rec
def live_prices(M,px):
    # Light refresh: bring every listed suggestion of this market to the latest price and drop the ones whose
    # target was touched (or, for 4-hour false breakouts, whose wick was lost) since the last full run.
    # px: symbol -> (latest price, {session date: [high, low, last]}). New signals still need the full daily run.
    def hi_after(s,day): return max([v[0] for k,v in px[s][1].items() if k>day],default=0)
    def upd(L,ref,tgt,since,extra=None):
        keep=[]
        for x in L:
            if x['s'] in px:
                cur=px[x['s']][0];t=tgt(x)
                if t and max(cur,hi_after(x['s'],since(x)))>=t: continue
                if extra and extra(x,cur): continue
                x['cur']=round(cur,2);x['chg']=round((cur/ref(x)-1)*100,1)
                if 'up' in x and t: x['up']=round((t/cur-1)*100,1)
            keep.append(x)
        L[:]=keep
    upd(M.get('dips',[]),lambda x:x['ref'],lambda x:x['tgt'],lambda x:x['date'])
    upd(M.get('schools',[]),lambda x:x['ref'],lambda x:x['tgt'],lambda x:x['date'])
    upd(M.get('gaps',[]),lambda x:x['ref'],lambda x:x['pc'],lambda x:x['conf'])
    upd(M.get('pb',[]),lambda x:x['ref'],lambda x:x['tgt'],lambda x:x['date'],lambda x,cur:cur<=x['stop'])
    upd(M.get('tl',[]),lambda x:x['ref'],lambda x:x['tgt'],lambda x:x['date'],lambda x,cur:cur<=x['stop'])
    upd(M.get('pt',[]),lambda x:x['ref'],lambda x:x['tgt'],lambda x:x['date'],lambda x,cur:cur<=x['stop'])
    for x in M.get('tl',[])+M.get('pt',[]): x['missed']=x['cur']>x['lim']
    for x in (M.get('ins') or {}).get('list',[]):
        if x['s'] in px: x['cur']=round(px[x['s']][0],2);x['chg']=round((x['cur']/x['ref']-1)*100,1);x['missed']=x['cur']>x['lim'];x['stop']=round(x['cur']*(1-INS['loss']),2)
    upd(M.get('fake',[]),lambda x:x['close'],lambda x:x['T'][0] if x['side']=='دعم' else None,lambda x:(d.date.fromisoformat(x['wk'])+d.timedelta(days=6)).isoformat())
    upd(M.get('fake4',[]),lambda x:x['close'],lambda x:x['T'][0],lambda x:x['wk'][:10],lambda x,cur:cur<x['ext'])
    upd((M.get('dc') or {}).get('list',[]),lambda x:x['sig'],lambda x:x['tgt'],lambda x:x['date'])
    upd((M.get('fb') or {}).get('list',[]),lambda x:x['sig'],lambda x:x['tgt'],lambda x:x['date'])
    for c in (M.get('ct') or {}).get('cand',[]):
        if c['s'] in px:
            cur=px[c['s']][0];c['cur']=round(cur,2);c['chg']=round((cur/c['sig']-1)*100,1);c['mx']=round(max(c.get('mx',0),cur,hi_after(c['s'],c['date'])),2)
    if M.get('ct'): M['ct']['cand']=[c for c in M['ct']['cand'] if not(c.get('tgt') and c['mx']>=c['tgt'])]
MINEF=None
def intraday(out,mid):
    # Light refresh while a market is open: the 1-hour and 4-hour pattern signals of that market are rescanned and
    # every listed suggestion gets its latest price (see live_prices). Models, studies, paper trades and new daily
    # signals stay as the last full run left them.
    global MK
    if mid not in ACTIVE: print('INTRADAY',mid,'market is switched off; nothing to do');return
    MK=MARKETS[mid];D=json.load(open(DATAF,encoding='utf8'));D={k:v for k,v in D.items() if k not in MARKETS or k in ACTIVE}
    if not D.get(mid): sys.exit('ERROR: no full data for this market yet; run the daily update first')
    S=[l.split('\t')[0].strip() for l in open(os.path.join(H,MK['tickers']),encoding='utf8').read().splitlines() if l.strip()]
    with cf.ThreadPoolExecutor(12) as ex: res=list(ex.map(get4h,S))
    okn=sum(1 for r in res if r)
    if okn<MK['minok']: sys.exit(f'ERROR: only {okn} of {len(S)} stocks downloaded; page left unchanged')
    pats=[p for r in res if r for p in r[1]]
    PX={s:(r[0][1],r[2]) for s,r in zip(S,res) if r}
    try:   # contrarian names outside the index: their latest price too, so they do not go stale during the session
        xs=sorted({c['s'] for c in (D[mid].get('ct') or {}).get('cand',[]) if c.get('ext')})
        with cf.ThreadPoolExecutor(8) as ex: got=list(ex.map(lambda s:_ydaily(s,10),xs))
        for s,B in zip(xs,got):
            if B: PX[s]=(B[-1][4],{ny_date(x[0]).isoformat():[x[2],x[3],x[4]] for x in B})
    except Exception: pass
    def _ctok(c): return c.get('act')=='buy_contra' and not(c.get('ext') and c.get('unproven')) and c.get('chg',0)>-8 and c.get('cur',9e9)<=c['sig']*1.02
    _ctb={c['s']:_ctok(c) for c in (D[mid].get('ct') or {}).get('cand',[])}
    live_prices(D[mid],PX);D[mid].pop('gapw',None)
    try:   # contrarian rows: which are inside the entry range now, and what changed since the last price
        _cc=(D[mid].get('ct') or {}).get('cand',[]);_now=[c for c in _cc if _ctok(c)]
        _in=[c['s'] for c in _now if not _ctb.get(c['s'])];_out=[s for s,v in _ctb.items() if v and s not in {c['s'] for c in _now}]
        print('CT_NOW in='+(' '.join(f"{c['s']}({c.get('grade','-')},{c['cur']},{c['chg']:+}%)" for c in _now) or '-')+' | entered='+(' '.join(_in) or '-')+' | left='+(' '.join(_out) or '-'))
    except Exception as e: print('CT_NOW_ERROR',str(e)[:100])
    try:
        _dc=[c for c in (D[mid].get('dc') or {}).get('list',[]) if c['chg']>-8 and c['cur']<=c['sig']*1.02]
        print('DC_NOW in_range='+str(len(_dc))+' of '+str(len((D[mid].get('dc') or {}).get('list',[])))+' | closest='+(' '.join(f"{c['s']}({c['cur']},{c['chg']:+}%)" for c in sorted(_dc,key=lambda c:abs(c['chg']))[:8]) or '-'))
    except Exception as e: print('DC_NOW_ERROR',str(e)[:100])
    try:
        _ds={c['s'] for c in (D[mid].get('dc') or {}).get('list',[])};_fl=[c for c in (D[mid].get('fb') or {}).get('list',[]) if c['s'] not in _ds];_fb=[c for c in _fl if c['chg']>-8 and c['cur']<=c['sig']*1.02]
        print('FB_NOW in_range='+str(len(_fb))+' of '+str(len(_fl))+' | '+(' '.join(f"{c['s']}({c['cur']},{c['chg']:+}%)" for c in _fb[:8]) or '-'))
    except Exception as e: print('FB_NOW_ERROR',str(e)[:100])
    try:   # every logged contrarian signal, replayed with the stop (see ct_follow)
        fo=ct_follow([e for e in json.load(open(LOGF,encoding='utf8')) if e.get('mk','us')==mid])
        if fo: D[mid]['ctall'],D[mid]['cts'],D[mid]['ctrec']=fo
        else: print('CT_ALL_STALE prices missing; the record below is from',(D[mid].get('cts') or {}).get('at','-'))
        c=(D[mid].get('cts') or {}).get('all');r=[x['ret'] for x in D[mid].get('ctall') or [] if x['st']=='open' and x.get('ret') is not None]
        if c: print('CT_ALL signals=%d won=%d lost=%d ended=%d open=%d open_up=%d open_down=%d open_avg=%s | avg=%+.2f%% spy=%+.2f%%'%(c['n'],c['w'],c['l'],c['e'],c['o'],sum(v>0 for v in r),sum(v<=0 for v in r),('%+.1f%%'%(sum(r)/len(r))) if r else '-',c['avg'] or 0,c['spy'] or 0))
    except Exception as e: print('CT_ALL_ERROR',str(e)[:100])
    if MINEF:   # the owner's open trades from the page's journal (saved by the scheduled task): price, sessions held, warning
        try:
            import glob;mine={}
            for f in glob.glob(os.path.join(MINEF,'**','*.json'),recursive=True):
                t=json.load(open(f,encoding='utf8'))
                if t.get('status')!='open' or t.get('mk','us')!=mid or not t.get('s'): continue
                B=_ydaily(t['s'],120)
                if not B: print('MINE',t['s'],'no price');continue
                cur=B[-1][4];e=float(t['entry']);st=float(t.get('stop') or 0);tg=float(t.get('level') or 0)
                days=sum(1 for x in B if ny_date(x[0]).isoformat()>(t.get('opened') or '')[:10]);chg=round((cur/e-1)*100,1)
                aft=[x for x in B if ny_date(x[0]).isoformat()>(t.get('opened') or '')[:10]];hi=max([x[2] for x in aft]+[cur]);lo=min([x[3] for x in aft]+[cur])
                fl=('ضرب الوقف: اخرج حسب خطتك' if st and lo<=st else 'وصل الهدف: بِع' if tg and hi>=tg else 'انتهت 60 جلسة: اخرج' if days>=60
                    else 'قريب من الوقف' if st and cur<=st*1.03 else 'قريب من الهدف' if tg and cur>=tg*0.97 else 'نزل 10%+ تحت دخولك' if chg<=-10 else 'طبيعي')
                mine[t['s']]={'cur':round(cur,2),'chg':chg,'days':days,'flag':fl,'at':ny_now().strftime('%H:%M')}
                print(f"MINE {t['s']} entry={e} cur={cur:.2f} chg={chg:+}% stop={st or '-'} target={tg or '-'} sessions={days} flag={fl}")
            D[mid]['mine']=mine
        except Exception as e: print('MINE_ERROR',str(e)[:100])
    try: log=json.load(open(LOGF,encoding='utf8'))
    except Exception: log=[]
    have={e['id'] for e in log};today=ny_now().date().isoformat();cats=D[mid]['perf']['cats'];new=[]
    for p in pats:
        kd={'h4':'pat4','h1':'pat1'}[p['tf']];p['cat']=kd+'|'+p['typ'];p['lid']=f"{kd}|{p['s']}|{p['date'][:10]}|{p['typ']}|{p['date'][10:]}"
        v=PAT_STATS[mid].get(p['tf'],{}).get(p['typ']);p['adj']=(cats.get(p['cat']) or {}).get('adj') or (round(100*v['far']/max(1,v['far']+v['stopd'])) if v else 50)
        if (cats.get(p['cat']) or {}).get('on') is False or audit_off(p['cat']): continue
        if p['lid'] not in have:
            have.add(p['lid']);new.append(p)
            log.append(dict(id=p['lid'],mk=mid,kind=kd,s=p['s'],d=p['date'][:10],entry=p['close'],tgt=p['tgt'],stop=p['stop'],cat=p['cat'],pr=None,first=today,status='open',res=None,grade=None))
    json.dump(log,open(LOGF,'w',encoding='utf8'),ensure_ascii=False)
    pats=[p for p in pats if (cats.get(p['cat']) or {}).get('on') is not False and not audit_off(p['cat'])]
    pats.sort(key=lambda p:({'h4':1,'h1':2}[p['tf']],p['age'],-p['rew']/max(p['risk'],0.1)))
    validity([],[],[],pats,[],[],[])
    D[mid]['pats']=[p for p in D[mid].get('pats',[]) if p['tf']=='d']+pats;D['built']=d.datetime.now(d.timezone.utc).isoformat(timespec='seconds');D[mid]['intraday_at']=ny_now().strftime('%Y-%m-%d %H:%M')
    D[mid]['trades']=build_trades(D[mid])
    for m in MARKETS:   # study tables of the pullback tab, also for data saved before that tab existed
        if D.get(m): D[m]['pbstats']=PB_STATS[m];D[m]['pbtf']=PB_TF[m];D[m].setdefault('pb',[]);D[m]['audit']=AUDIT[m]
    if mid=='us':
        try: D[mid]['fx']=forex()
        except Exception: pass
    if D[mid].get('mj'): D[mid]['mj']['stats']=MJ_STATS;D[mid]['mj']['tf']=MJ_TF
    render(D,out)
    print('INTRADAY',mid,okn,'stocks',len(pats),'live signals',json.dumps({k:len(D[mid].get(k,[])) for k in ('dips','schools','gaps','fake','fake4')}))
    print('NEW',json.dumps([{k:v for k,v in x.items() if k not in ('chart','geo')} for x in new]))
ACTIVE=('us',)   # the Saudi market was dropped at the owner's request; its code stays but is not run or shown
def main(out):
    base=(MODEL,CMODEL);D={}
    for mid in ACTIVE: D[mid]=run_market(mid,base)
    if not D['us']: sys.exit('ERROR: US market data could not be downloaded; not writing the page')
    D['date']=d.date.today().isoformat();D['built']=d.datetime.now(d.timezone.utc).isoformat(timespec='seconds')
    render(D,out)
if __name__=='__main__':
    MINEF=sys.argv[4] if len(sys.argv)>4 else None
    if len(sys.argv)>3 and sys.argv[2]=='--intraday': intraday(sys.argv[1],sys.argv[3])
    else: main(sys.argv[1])
