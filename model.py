"""Centerland defence model: exact year-by-year evaluator + MILP optimiser."""
import itertools, json
import pulp
from grid import build, COLS
CELLS=build()
BY={(c['col'],c['row']):c for c in CELLS.values()}          # col 0-based, row 1-based
YEARS=[2027,2028,2029,2030,2031]
STAKE={'Public':[5,4,3,2,2],'General':[25,20,15,10,10],'Finance':[15,14,13,12,11],'Intelligence':[5,10,25,30,35],'Industry':[60,55,50,45,40]}
WEIGHTS={'Public':.10,'General':.25,'Finance':.20,'Intelligence':.35,'Industry':.10}
def blend(w): return [sum(STAKE[k][i]*w[k] for k in STAKE)/100 for i in range(5)]
P_BASE=blend(WEIGHTS)
P_AVG=blend({k:.2 for k in STAKE})
P_MED=[sorted(STAKE[k][i] for k in STAKE)[2]/100 for i in range(5)]
COST=dict(battery=(400,50),jets=(1500,300),tank=(300,20),radar=(300,50),factory=(600,0),drone=(20,0),harden=(300,0))
EFF=dict(battery=.40,jets=.50,drone=.30,tank=.35,radar=.10)
PASS_COST=3000; DIP_COST=1000; PASS_STEPS=[.05,.10,.15,.15,.15]
def cid(c,r): return f"{COLS[c]}{r}"
def cov_battery(c,r): return [(x,y) for x in range(c-1,c+2) for y in range(r-1,r+2) if (x,y) in BY]
def cov_radar(c,r):   return [(x,y) for x in range(c-3,c+4) for y in range(r-3,r+4) if (x,y) in BY]
def cov_tank(c,r):    return [(x,y) for x in range(c,c+2) for y in range(r,r+2) if (x,y) in BY and not BY[(x,y)]['mtn'] and BY[(x,y)]['type']!='river']
def cov_jets(c0,r0):  return [(x,y) for x in range(c0,c0+10) for y in range(r0,r0+10) if (x,y) in BY]
def w(k): return BY[k]['value']*BY[k]['pdmg']

def evaluate(plan,p,detail=False):
    """plan keys: batteries[(col,row,year)], tanks[(col,row,year)], radars[(col,row,year)], jets[(c0,r0,year,runway_cost,runway_cells)],
       harden[(col,row,year)], factory(year|None), drones[(col,row,year)], diplomacy{years}, pass_start(year|None), instal(bool for pass)"""
    value={k:BY[k]['value'] for k in BY}
    spend={y:0.0 for y in YEARS}; loss={y:0.0 for y in YEARS}; base={y:0.0 for y in YEARS}
    cash=set(plan.get('cash_kinds',[])) if plan.get('instal') else None
    fees=0.0
    def capital(amount,year,kind):
        nonlocal fees
        if cash is None or kind in cash: spend[year]+=amount
        else:
            n=2031-year+1
            for y in YEARS:
                if y>=year: spend[y]+=amount*1.1/n
            fees+=amount*0.1
    def pay(kind,year,n=1):
        up,op=COST[kind]; capital(up*n,year,kind)
        for y in YEARS:
            if y>=year: spend[y]+=op*n
    for (c,r,y) in plan.get('batteries',[]): pay('battery',y)
    for (c,r,y) in plan.get('tanks',[]): pay('tank',y)
    for (c,r,y) in plan.get('radars',[]): pay('radar',y); assert BY[(c,r)]['mtn'],('radar not on mountain',cid(c,r))
    for (c,r,y) in plan.get('harden',[]): pay('harden',y)
    for j in plan.get('jets',[]):
        pay('jets',j[2]); capital(j[3],j[2],'runway')
        for k in j[4]:
            value[tuple(k)]=1200
    if plan.get('factory'):
        pay('factory',plan['factory'])
        for (c,r,y) in plan.get('drones',[]): assert y>=plan['factory']+2; pay('drone',y)
    for y in plan.get('diplomacy',[]): spend[y]+=DIP_COST
    ps=plan.get('pass_start')
    if ps:
        if plan.get('pass_instal'):
            for y in YEARS:
                if ps<=y<ps+3: spend[y]+=PASS_COST*1.1/3
            fees+=PASS_COST*0.1
        else: spend[ps]+=PASS_COST
    resid_cells={}
    for i,y in enumerate(YEARS):
        py=p[i]*(0.85 if y in plan.get('diplomacy',[]) else 1.0)
        pf=1.0
        if ps and y>=ps: pf=1-PASS_STEPS[y-ps]
        air={}; rad=set(); tank=set(); hard=set()
        for (c,r,yy) in plan.get('batteries',[]):
            if y>=yy:
                for k in cov_battery(c,r): air[k]=max(air.get(k,0),EFF['battery'])
        for j in plan.get('jets',[]):
            if y>=j[2]:
                for k in cov_jets(j[0],j[1]): air[k]=max(air.get(k,0),EFF['jets'])
        if plan.get('factory'):
            for (c,r,yy) in plan.get('drones',[]):
                if y>=yy: air[(c,r)]=max(air.get((c,r),0),EFF['drone'])
        for (c,r,yy) in plan.get('radars',[]):
            if y>=yy: rad|=set(cov_radar(c,r))
        for (c,r,yy) in plan.get('tanks',[]):
            if y>=yy: tank|=set(cov_tank(c,r))
        for (c,r,yy) in plan.get('harden',[]):
            if y>=yy: hard.add((c,r))
        for k in BY:
            d=BY[k]['pdmg']
            base[y]+=p[i]*BY[k]['value']*d
            a=air.get(k,0)
            if a>0 and k in rad: a+=EFF['radar']
            f=(1-a)*(1-EFF['tank'] if k in tank else 1)*(0.5 if k in hard else 1)*pf
            loss[y]+=py*value[k]*d*f
            if detail: resid_cells[(k,y)]=(py*value[k]*d*f, f)
    out=dict(fees=fees,spend=spend,loss=loss,base=base,total_spend=sum(spend.values()),total_loss=sum(loss.values()),total_base=sum(base.values()))
    out['total']=out['total_spend']+out['total_loss']
    if detail: out['cells']=resid_cells
    return out

def runway_options():
    """All 10x10 jet blocks whose central 4x4 can hold a runway. Returns list of dict(c0,r0,cost,cells,kind)."""
    opts={}
    cap=[(2,11),(3,11),(4,11)]; north=[(14,3),(15,3),(16,3)]
    def central(c0,r0,cells): return all(c0+3<=x<=c0+6 and r0+3<=y<=r0+6 for x,y in cells)
    for c0 in range(-6,30):
        for r0 in range(-8,15):
            best=None
            if central(c0,r0,cap): best=(0,[], 'Capital Airport')
            elif central(c0,r0,north): best=(1000,[(14,3)],'Northern Airstrip +1')
            else:
                for x in range(c0+3,c0+7):
                    for y in range(r0+3,r0+7):
                        for cells in ([(x,y),(x+1,y),(x+2,y)],[(x,y),(x,y+1),(x,y+2)]):
                            if not central(c0,r0,cells): continue
                            if not all(k in BY and BY[k]['type'] in('rural','forest','mountain') for k in cells): continue
                            cst=sum(1000*(1.4 if BY[k]['mtn'] else 1) for k in cells)
                            if best is None or cst<best[0]: best=(cst,cells,'new runway')
            if best and cov_jets(c0,r0): opts[(c0,r0)]=dict(c0=c0,r0=r0,cost=best[0],cells=best[1],kind=best[2])
    return list(opts.values())

def optimise(p,diplomacy=(),pass_start=None,allow_new_runway=True,allow=('battery','jets','tank','radar','drone','harden'),msg=False,timelimit=600,gap=1e-4,cap=None,hurdle=1.0,fee=0.0):
    q=[]
    for i,y in enumerate(YEARS):
        f=p[i]*(0.85 if y in diplomacy else 1)
        if pass_start and y>=pass_start: f*=1-PASS_STEPS[y-pass_start]
        q.append(f)
    Q={'e':q[0]+q[1],'l':q[2]+q[3]+q[4]}; S=sum(q)
    m=pulp.LpProblem('centerland',pulp.LpMinimize)
    keys=[k for k in BY if w(k)>0]
    B={k:pulp.LpVariable(f"B_{k[0]}_{k[1]}",cat='Binary') for k in BY} if 'battery' in allow else {}
    anchors=[(c,r) for c in range(-1,32) for r in range(0,17) if any(w(k)>0 for k in cov_tank(c,r))]
    T={a:pulp.LpVariable(f"T_{a[0]+1}_{a[1]}",cat='Binary') for a in anchors} if 'tank' in allow else {}
    R={k:pulp.LpVariable(f"R_{k[0]}_{k[1]}",cat='Binary') for k in BY if BY[k]['mtn']} if 'radar' in allow else {}
    jopts=[o for o in runway_options() if allow_new_runway or o['kind']!='new runway'] if 'jets' in allow else []
    J=[pulp.LpVariable(f"J_{i}",cat='Binary') for i,o in enumerate(jopts)]
    hc=[k for k in keys if 0.5*w(k)*S>300] if 'harden' in allow else []
    H={k:pulp.LpVariable(f"H_{k[0]}_{k[1]}",cat='Binary') for k in hc}
    dc=[k for k in keys if 0.4*w(k)*Q['l']>20] if 'drone' in allow else []
    D={k:pulp.LpVariable(f"D_{k[0]}_{k[1]}",cat='Binary') for k in dc}
    F=pulp.LpVariable('F',cat='Binary')
    bcov={k:[] for k in BY}; tcov={k:[] for k in BY}; rcov={k:[] for k in BY}; jcov={k:[] for k in BY}
    for k in B:
        for x in cov_battery(*k): bcov[x].append(B[k])
    for a in T:
        for x in cov_tank(*a): tcov[x].append(T[a])
    for k in R:
        for x in cov_radar(*k): rcov[x].append(R[k])
    for i,o in enumerate(jopts):
        for x in cov_jets(o['c0'],o['r0']): jcov[x].append(J[i])
    obj=[]; cst=[]
    c5=lambda kind:COST[kind][0]*(1+fee)+5*COST[kind][1]
    cst+= [c5('battery')*v for v in B.values()]+[c5('tank')*v for v in T.values()]+[c5('radar')*v for v in R.values()]
    for i,o in enumerate(jopts):
        expo=sum((1200-BY[k]['value'])*BY[k]['pdmg'] for k in o['cells'])*S*0.5
        cst.append((c5('jets')+o['cost']*(1+fee))*J[i]); obj.append(expo*J[i])
    cst+= [300*(1+fee)*v for v in H.values()]+[20*(1+fee)*v for v in D.values()]+[600*(1+fee)*F]
    if cap is not None: m+= pulp.lpSum(cst)<=cap
    obj+= [hurdle*t for t in cst]
    for v in D.values(): m+= v<=F
    # at most one squadron per existing airport
    for kind in ('Capital Airport','Northern Airstrip +1'):
        vs=[J[i] for i,o in enumerate(jopts) if o['kind']==kind]
        if vs: m+= pulp.lpSum(vs)<=1
    AIR={'N':0,'D':.3,'B':.4,'DR':.4,'J':.5,'BR':.5,'JR':.6}
    for k in keys:
        for g in ('e','l'):
            states=['N']
            if bcov[k]: states.append('B')
            if jcov[k]: states.append('J')
            if rcov[k]:
                if bcov[k]: states.append('BR')
                if jcov[k]: states.append('JR')
            if g=='l' and k in D:
                states.append('D')
                if rcov[k]: states.append('DR')
            ts=[0,1] if tcov[k] else [0]; hs=[0,1] if k in H else [0]
            u={}
            for s in states:
                for t in ts:
                    for h in hs:
                        u[(s,t,h)]=pulp.LpVariable(f"u_{k[0]}_{k[1]}_{g}_{s}_{t}_{h}",lowBound=0,upBound=1)
                        obj.append(w(k)*Q[g]*(1-AIR[s])*(0.65 if t else 1)*(0.5 if h else 1)*u[(s,t,h)])
            m+= pulp.lpSum(u.values())==1
            def tot(pred): return pulp.lpSum(v for kk,v in u.items() if pred(kk))
            if 'B' in states: m+= tot(lambda kk:kk[0] in('B','BR'))<=pulp.lpSum(bcov[k])
            if 'J' in states: m+= tot(lambda kk:kk[0] in('J','JR'))<=pulp.lpSum(jcov[k])
            if 'D' in states: m+= tot(lambda kk:kk[0] in('D','DR'))<=D[k]
            if rcov[k] and any(s in states for s in('BR','JR','DR')): m+= tot(lambda kk:kk[0] in('BR','JR','DR'))<=pulp.lpSum(rcov[k])
            if len(ts)>1: m+= tot(lambda kk:kk[1]==1)<=pulp.lpSum(tcov[k])
            if len(hs)>1: m+= tot(lambda kk:kk[2]==1)<=H[k]
    m+= pulp.lpSum(obj)
    m.solve(pulp.HiGHS(msg=msg,timeLimit=timelimit,gapRel=gap))
    on=lambda v:(v.value() or 0)>0.5
    plan=dict(batteries=[(k[0],k[1],2027) for k,v in B.items() if on(v)],tanks=[(a[0],a[1],2027) for a,v in T.items() if on(v)],
              radars=[(k[0],k[1],2027) for k,v in R.items() if on(v)],harden=[(k[0],k[1],2027) for k,v in H.items() if on(v)],
              jets=[(o['c0'],o['r0'],2027,o['cost'],o['cells'],o['kind']) for i,o in enumerate(jopts) if on(J[i])],
              factory=2027 if on(F) else None,drones=[(k[0],k[1],2029) for k,v in D.items() if on(v)],
              diplomacy=list(diplomacy),pass_start=pass_start)
    return plan,pulp.value(m.objective),pulp.LpStatus[m.status]

def describe(plan):
    L=[]
    for (c,r,y) in plan['batteries']: L.append(f"battery centre {cid(c,r)} ({y})")
    for (c,r,y) in plan['radars']: L.append(f"radar at {cid(c,r)} ({y})")
    for j in plan['jets']: L.append(f"jets block cols {j[0]}..{j[0]+9} rows {j[1]}..{j[1]+9} via {j[5]} runway {[cid(*k) for k in j[4]]} ({j[2]})")
    for (c,r,y) in plan['tanks']: L.append(f"tank {cid(c,r) if c>=0 and r>=1 else (c,r)}:{'+1,+1'} protects {[cid(*k) for k in cov_tank(c,r)]} ({y})")
    L.append("harden: "+' '.join(cid(c,r) for c,r,y in plan['harden']))
    L.append(f"factory {plan['factory']}; drones({len(plan['drones'])}): "+' '.join(cid(c,r) for c,r,y in plan['drones']))
    L.append(f"diplomacy {sorted(plan['diplomacy'])}; pass {plan['pass_start']}")
    return '\n'.join(L)
if __name__=='__main__':
    # Reproduces the figures in the appendix. Money is in $ million.
    print('Our war probabilities', [round(x,4) for x in P_BASE], 'sum', round(sum(P_BASE),4))
    print('No defence: expected damage 2027-31 =', round(evaluate({},P_BASE)['total_loss']))
    for label,hurdle in (('Recommended plan ($1.50 rule)',1.5),('Maximum expected value ($1.00 rule)',1.0)):
        plan,obj,status=optimise(P_BASE,hurdle=hurdle,fee=0.10); plan['instal']=True   # every purchase in instalments, 10% fee
        e=evaluate(plan,P_BASE)
        print(); print(label, '-', status)
        print('spending', round(e['total_spend']), ' expected damage', round(e['total_loss']), ' total', round(e['total']))
        print(describe(plan))
