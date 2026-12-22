# Strategy robot: looks for buy-the-fear rules like the contrarian signal and tests each one as a whole account,
# the same way the contrarian rule was tested (2026-12-03/04). One run tests the next ideas in IDEAS that are not done.
# usage: python3 -I robot.py <workdir> [done ids, comma separated] [how many ideas this run]
# prints one line "LAB {json}" per result (the first one is the current rule, id "base").
import sys,os,json,csv,io,time,pickle,random,collections,urllib.request,concurrent.futures as cf,datetime as dt
import numpy as np
W=sys.argv[1];DONE=set((sys.argv[2] if len(sys.argv)>2 else '').split(','));HOW=int(sys.argv[3]) if len(sys.argv)>3 else 2
UA={'User-Agent':'Mozilla/5.0'};START='1996-01-01'
def load():
    f=os.path.join(W,'robot_data.pkl')
    if os.path.exists(f) and time.time()-os.path.getmtime(f)<6*86400: return pickle.load(open(f,'rb'))
    raw=urllib.request.urlopen(urllib.request.Request('https://raw.githubusercontent.com/fja05680/sp500/a2430f2af0c79ddf0748e91de11bdeb1616ab5a7/sp500_ticker_start_end.csv',headers=UA),timeout=30).read().decode()
    mem=collections.defaultdict(list)
    for r in csv.DictReader(io.StringIO(raw)): mem[r['ticker']].append((r['start_date'],r['end_date'] or '2100-01-01'))
    def one(s):
        for _ in range(3):
            try:
                j=json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s.replace('.','-')}?period1=0&period2=4000000000&interval=1d",headers=UA),timeout=30))['chart']['result'][0]
                q=j['indicators']['quote'][0];B=[(a,o or c,h,l,c,v or 0) for a,o,h,l,c,v in zip(j['timestamp'],q['open'],q['high'],q['low'],q['close'],q['volume']) if l and h and c]
                return s,B
            except urllib.error.HTTPError as e:
                if e.code==404: return s,None
                time.sleep(2)
            except Exception: time.sleep(2)
        return s,None
    with cf.ThreadPoolExecutor(12) as ex: got=dict(ex.map(one,list(mem)))
    out={}
    for s,B in got.items():
        if not B or len(B)<400: continue
        d=[dt.datetime.fromtimestamp(x[0],dt.timezone(dt.timedelta(hours=-5))).date().isoformat() for x in B]
        sp=[(a,b) for a,b in mem[s] if d[0]<=max(a,START) and d[-1]>=min(b,d[-1])]   # spells the prices cover (a reused ticker fails this)
        if sp: out[s]=(d,np.array([x[1:6] for x in B],float),sp)
    pickle.dump(out,open(f,'wb'));return out
P=load();print('DATA',len(P),'names',flush=True)
# ---- the ideas: each returns a boolean array, True on the close of a signal day ----
def sma(x,n):
    c=np.cumsum(np.insert(x,0,0.0));r=np.full(len(x),np.nan);r[n-1:]=(c[n:]-c[:-n])/n;return r
def rsi(c,n):
    d=np.diff(c,prepend=c[0]);u=np.where(d>0,d,0.0);w=np.where(d<0,-d,0.0);a=np.full(len(c),np.nan);b=a.copy()
    if len(c)<=n: return a
    a[n]=u[1:n+1].mean();b[n]=w[1:n+1].mean()
    for i in range(n+1,len(c)): a[i]=(a[i-1]*(n-1)+u[i])/n;b[i]=(b[i-1]*(n-1)+w[i])/n
    return 100-100/(1+a/np.maximum(b,1e-12))
def roll(x,n,f):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    r=np.full(len(x),np.nan)
    if len(x)>=n: r[n-1:]=f(sw(x,n),axis=1)
    return r
def ch(c,k): r=np.full(len(c),np.nan);r[k:]=c[k:]/c[:-k]-1;return r
def ema(x,n):
    r=np.empty(len(x));r[0]=x[0];k=2/(n+1)
    for i in range(1,len(x)): r[i]=r[i-1]+k*(x[i]-r[i-1])
    return r
def cross_dn(a,b): return (a<b)&(np.roll(a,1)>=np.roll(b,1))
def panic(A):
    o,h,l,c,v=A.T;va=np.roll(sma(v,50),1);return (ch(c,1)<=-.07)&(v>=2.5*va)
def lo52(A):
    c=A[:,3];return c<=np.roll(roll(c,252,np.min),1)
# Ideas are contrarian: buy what most traders' own rules tell them to sell or avoid (owner, 2026-12-04:
# a rule traders already follow cannot beat the contrarian one). Common trader buys (RSI dips, Bollinger, reversal days) were removed.
IDEAS=[
 ('donchian20','كسر قاع 20 يوماً','الإغلاق تحت أدنى إغلاق في 20 جلسة: إشارة بيع عند متداولي الترند (Turtle)',lambda A:A[:,3]<np.roll(roll(A[:,3],20,np.min),1)),
 ('death','التقاطع المميت','متوسط 50 يوماً يكسر متوسط 200 يوماً نزولاً: المتداولون يبيعون',lambda A:cross_dn(sma(A[:,3],50),sma(A[:,3],200))),
 ('lose200','كسر متوسط 200 يوم','أول إغلاق تحت متوسط 200 يوم بعد 60 جلسة فوقه: المتداولون يخرجون',lambda A:(A[:,3]<sma(A[:,3],200))&(np.roll(roll((A[:,3]>sma(A[:,3],200)).astype(float),60,np.min),1)==1)),
 ('macd_dn','MACD سلبي','MACD يقطع خط الإشارة نزولاً وهو تحت الصفر: إشارة بيع شائعة',lambda A:(lambda m:cross_dn(m,ema(m,9))&(m<0))(ema(A[:,3],12)-ema(A[:,3],26))),
 ('support60','كسر الدعم','الإغلاق 3%+ تحت أدنى إغلاق في 60 جلسة: كسر دعم وضرب وقوفات المتداولين',lambda A:A[:,3]<=0.97*np.roll(roll(A[:,3],60,np.min),1)),
 ('fail_break','اختراق فاشل','أغلق عند قمة سنة في آخر 15 جلسة ثم نزل 10%+ تحتها: متداولو الاختراق خرجوا بخسارة',lambda A:(np.roll(roll((A[:,3]>=roll(A[:,3],252,np.max)).astype(float),15,np.max),1)==1)&(A[:,3]<=0.9*roll(A[:,3],15,np.max))),
 ('downtrend','ترند هابط كامل','تحت متوسطات 20 و50 و200 وكلها نازلة: المتداولون يتجنبونه',lambda A:(lambda c,a,b,d:(c<a)&(a<b)&(b<d)&(a<np.roll(a,5))&(b<np.roll(b,5))&(d<np.roll(d,5)))(A[:,3],sma(A[:,3],20),sma(A[:,3],50),sma(A[:,3],200))),
 ('panic_x4','هبوط حاد بحجم 4 أضعاف','نزل 7%+ في يوم بحجم تداول 4 أضعاف المعتاد أو أكثر',lambda A:(ch(A[:,3],1)<=-.07)&(A[:,4]>=4*np.roll(sma(A[:,4],50),1))),
 ('panic_close_hi','هبوط حاد وإغلاق قوي','هبوط حاد بحجم عالٍ لكن الإغلاق في النصف الأعلى من مدى اليوم (المشترون دخلوا)',lambda A:panic(A)&((A[:,3]-A[:,2])>=0.5*(A[:,1]-A[:,2]))),
 ('panic_gap','فجوة هبوط حادة','افتتح 7%+ تحت إغلاق أمس بحجم عالٍ',lambda A:(A[:,0]/np.roll(A[:,3],1)-1<=-.07)&(A[:,4]>=2.5*np.roll(sma(A[:,4],50),1))),
 ('drop3','ثلاثة أيام هبوط قوية','ثلاث جلسات هبوط متتالية مجموعها 12%+',lambda A:(ch(A[:,3],3)<=-.12)&(ch(A[:,3],1)<0)&(np.roll(ch(A[:,3],1),1)<0)&(np.roll(ch(A[:,3],1),2)<0)),
 ('drop5_15','نزول 15% في أسبوع','نزل 15%+ في 5 جلسات',lambda A:ch(A[:,3],5)<=-.15),
 ('far50','بعيد 20% تحت متوسط 50 يوم','الإغلاق 20%+ تحت متوسط 50 يوماً',lambda A:A[:,3]<=0.8*sma(A[:,3],50)),
 ('dd40','نازل 40% عن قمة السنة','الإغلاق 40%+ تحت أعلى إغلاق في 252 جلسة',lambda A:A[:,3]<=0.6*roll(A[:,3],252,np.max)),
 ('lo52_vol','قاع 52 أسبوعاً بحجم عالٍ','قاع سنة جديد مع حجم تداول ضعفي المعتاد',lambda A:lo52(A)&(A[:,4]>=2*np.roll(sma(A[:,4],50),1))),
 ('lo52_rsi','قاع 52 أسبوعاً وRSI تحت 25','قاع سنة جديد مع تشبع بيعي',lambda A:lo52(A)&(rsi(A[:,3],14)<25)),
 ('panic_day2','اليوم الثاني بعد الهبوط الحاد','هبوط حاد بحجم عالٍ أمس، واليوم نزل أكثر',lambda A:np.roll(panic(A),1)&(ch(A[:,3],1)<0)),
 ('week4','أربعة أسابيع هبوط','نزل 4 أسابيع متتالية (كل 5 جلسات) ومجموعها 15%+',lambda A:(ch(A[:,3],20)<=-.15)&(ch(A[:,3],5)<0)&(np.roll(ch(A[:,3],5),5)<0)&(np.roll(ch(A[:,3],5),10)<0)&(np.roll(ch(A[:,3],5),15)<0)),
 ('ibs_drop','إغلاق عند قاع اليوم بعد هبوط','نزل 5%+ اليوم وأغلق في أدنى 10% من مداه',lambda A:(ch(A[:,3],1)<=-.05)&((A[:,3]-A[:,2])<=0.1*(A[:,1]-A[:,2]+1e-9))),
 # Second batch (2026-12-10, owner: «تشوف اذا في اشارات تكتشفها»): more sell or avoid rules of trend and swing traders.
 ('donchian55','كسر قاع 55 يوماً','الإغلاق تحت أدنى إغلاق في 55 جلسة: خروج متداولي الترند طويل المدى (Turtle 2)',lambda A:A[:,3]<np.roll(roll(A[:,3],55,np.min),1)),
 ('donch20_vol','كسر قاع 20 يوماً بحجم عالٍ','كسر قاع 20 جلسة مع حجم ضعفي المعتاد: كسر «مؤكد» عند المتداولين',lambda A:(A[:,3]<np.roll(roll(A[:,3],20,np.min),1))&(A[:,4]>=2*np.roll(sma(A[:,4],50),1))),
 ('macd_donch','MACD سلبي مع كسر قاع 20 يوماً','إشارتا البيع معاً خلال 5 جلسات: MACD تحت الصفر وكسر قاع 20 جلسة',lambda A:(lambda m,c:(c<np.roll(roll(c,20,np.min),1))&(roll((cross_dn(m,ema(m,9))&(m<0)).astype(float),5,np.max)==1))(ema(A[:,3],12)-ema(A[:,3],26),A[:,3])),
 ('lose50','كسر متوسط 50 يوماً','أول إغلاق تحت متوسط 50 يوماً بعد 40 جلسة فوقه: متداولو السوينغ يخرجون',lambda A:(A[:,3]<sma(A[:,3],50))&(np.roll(roll((A[:,3]>sma(A[:,3],50)).astype(float),40,np.min),1)==1)),
 ('ema21_50','تقاطع 21 تحت 50','المتوسط الأسي 21 يكسر الأسي 50 نزولاً: إشارة بيع السوينغ',lambda A:cross_dn(ema(A[:,3],21),ema(A[:,3],50))),
 ('chandelier','ضرب الوقف المتحرك','أول إغلاق تحت (أعلى قمة 22 جلسة ناقص 3 أضعاف المدى اليومي): وقف متتبعي الترند',lambda A:(lambda h,l,c:(lambda st:(c<st)&(np.roll(c,1)>=np.roll(st,1)))(roll(h,22,np.max)-3*sma(np.maximum(h-l,np.maximum(abs(h-np.roll(c,1)),abs(l-np.roll(c,1)))),22)))(A[:,1],A[:,2],A[:,3])),
 ('gap_break','فجوة كسر','افتتح تحت أدنى قاع في 20 جلسة وأغلق تحت الافتتاح: فجوة انفصال هابطة',lambda A:(A[:,0]<np.roll(roll(A[:,2],20,np.min),1))&(A[:,3]<A[:,0])),
 ('crows3','ثلاثة غربان سود','ثلاث شموع حمراء متتالية كل منها أغلق في الربع الأدنى من مداه ومجموعها 6%+',lambda A:(lambda r:r&np.roll(r,1)&np.roll(r,2)&(ch(A[:,3],3)<=-.06))((A[:,3]<A[:,0])&((A[:,3]-A[:,2])<=0.25*(A[:,1]-A[:,2]+1e-9)))),
 ('atr_break','انهيار يوم واحد','نزل في يوم أكثر من 3 أضعاف مداه اليومي المعتاد (بلا شرط حجم)',lambda A:(lambda h,l,c:(np.roll(c,1)-c)>=3*np.roll(sma(np.maximum(h-l,np.maximum(abs(h-np.roll(c,1)),abs(l-np.roll(c,1)))),20),1))(A[:,1],A[:,2],A[:,3])),
 ('down7','سبع جلسات حمراء','سبعة إغلاقات هابطة متتالية: «السكين الساقطة» التي يتجنبها المتداولون',lambda A:roll((ch(A[:,3],1)<0).astype(float),7,np.min)==1),
]
def signals(fn,cool=20):
    out=[]
    for s,(d,A,sp) in P.items():
        try: m=fn(A)
        except Exception: continue
        m=np.nan_to_num(m.astype(float))>0;last=-999
        for i in np.flatnonzero(m):
            if i<260 or i-last<cool or d[i]<START or A[i,3]<10 or i+1>=len(d): continue
            if not any(a<=d[i]<=b for a,b in sp): continue
            out.append((s,i));last=i
    return out
DATES=sorted({x for d,_,_ in P.values() for x in d if x>=START});DI={x:i for i,x in enumerate(DATES)};IX={s:{x:i for i,x in enumerate(d)} for s,(d,_,_) in P.items()}
def bench():
    R=np.zeros(len(DATES));N=np.zeros(len(DATES))
    for s,(d,A,sp) in P.items():
        c=A[:,3]
        for i in range(1,len(d)):
            j=DI.get(d[i])
            if j is not None and any(a<=d[i]<=b for a,b in sp): R[j]+=c[i]/c[i-1]-1;N[j]+=1
    return np.cumprod(1+R/np.maximum(N,1))
def stats(eq):
    eq=np.asarray(eq);n=len(eq);h=n//2
    def yr(a,b):
        ii=[i for i,x in enumerate(DATES) if a<=x[:4]<=b];return eq[ii[-1]]/eq[max(0,ii[0]-1)]-1
    return dict(cagr=round(((eq[-1]/eq[0])**(252/n)-1)*100,1),dd=round((eq/np.maximum.accumulate(eq)-1).min()*100),h1=round(((eq[h]/eq[0])**(252/h)-1)*100,1),h2=round(((eq[-1]/eq[h])**(252/(n-h))-1)*100,1),c0002=round(yr('2000','2002')*100),c08=round(yr('2008','2008')*100))
def account(sig,tmul=1.5,stop=.20,slots=10,perday=3,maxage=20,hold=60,seeds=3):
    # target = tmul x this signal's own average 60-session gain; late entry while within -8%..+2% of the signal price
    g=[P[s][1][min(i+60,len(P[s][1])-1),3]/P[s][1][i,3]-1 for s,i in sig];T=tmul*float(np.mean(g)) if g else .1
    act=collections.defaultdict(list)
    for s,i in sig:
        d=P[s][0]
        for a in range(1,maxage+1):
            if i+a<len(d) and d[i+a] in DI: act[d[i+a]].append((s,i,a))
    res=[];trs=[]
    for seed in range(seeds):
        rnd=random.Random(seed);cash=1.0;pos={};last={};used=set();eq=[];tr=[]
        for x in DATES:
            C=[]
            for s,i,a in act.get(x,()):
                if (s,i) in used or s in pos: continue
                A=P[s][1];p=A[i,3];j=i+a
                if a>1 and (not(-.08<=A[j-1,3]/p-1<=.02) or A[i+1:j,1].max()>=p*(1+T)): continue
                C.append((s,i,j,p))
            rnd.shuffle(C);new=0
            val=cash+sum(sh*last.get(s,e) for s,(sh,e,*_) in pos.items())
            for s,i,j,p in C:
                if len(pos)>=slots or new>=perday: break
                if s in pos: continue
                o=P[s][1][j,0];amt=min(val/slots,cash)
                if amt<=0 or o<=0: break
                cash-=amt;pos[s]=(amt/o*(1-.0005),o,p*(1-stop) if stop else 0,p*(1+T),j);used.add((s,i));new+=1
            for s in list(pos):
                sh,e,st,tg,j0=pos[s];j=IX[s].get(x)
                if j is None: continue
                o,h,l,c,_=P[s][1][j];q=None
                if st and l<=st: q=min(o,st)
                elif h>=tg: q=max(o,tg)
                elif j-j0>=hold-1: q=c
                last[s]=c
                if q is not None: cash+=sh*q*(1-.0005);tr.append(q/e-1);del pos[s]
            eq.append(cash+sum(sh*last.get(s,e) for s,(sh,e,*_) in pos.items()))
        res.append(stats(eq));trs+=tr
    m={k:round(float(np.mean([r[k] for r in res])),1) for k in res[0]}
    m.update(n=len(sig),trades=len(trs)//seeds,win=round(100*float(np.mean(np.array(trs)>0))) if trs else 0,avg=round(100*float(np.mean(trs)),2) if trs else 0,tgt=round(T*100,1));return m
def emit(x): print('LAB '+json.dumps(x,ensure_ascii=False),flush=True)
b=stats(bench());base=account(signals(panic)+signals(lo52,60))
emit(dict(id='base',name='القاعدة الحالية: هبوط حاد + قاع 52 أسبوعاً',hold=b,**base))
todo=[x for x in IDEAS if x[0] not in DONE][:HOW]
for k,nm,desc,fn in todo:
    r=account(signals(fn));better=r['cagr']>base['cagr'] and r['h1']>base['h1'] and r['h2']>base['h2']
    emit(dict(id=k,name=nm,desc=desc,vd='أفضل' if better else 'قريبة' if r['cagr']>=base['cagr']-1 else 'أضعف',**r))
print('LEFT',len([x for x in IDEAS if x[0] not in DONE])-len(todo))
