"""Centerland grid built from pixel classification of Asset #1 (value map) and Asset #2 (threat map)."""
import csv
COLS=['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V','W','X','Y','Z','AA','AB','AC','AD','AE','AF']
VDOM="""
.........GGGGGG...........Y.....
........WFFFFFGG..IMMM.GffMMG...
.......GWGGGFGGAAMMAAMMMffMMYY..
.......GWFGGGGGGGMMMAMMMfFGGGYFG
......GWWGGGYYGffMMRRRMGIIFFFFFG
.....FWWGYGGGYGGfGGIIIGGGIGFGFFG
.GGFGGWGGGFfGGGYYGGGWGGGGGGMMMf.
GFGGGGWGGGGfGGYYYYGGWWGYYGMMMMM.
GGGIIGWWGIIGGGYYGGGGGWYYYYGMMM..
FFFGGGGWWGGGGGGGGFFGF..YYGGfMM..
GGAAAGGGWGIGGGIIGFFF.....IFfMM..
GGGCCGGWWGIIGGGIIGG.........Y...
GGCCCCWWGGGGGGG.I...............
.GCCCGWGGFFG....................
..GCMMWWGGF.....................
...MMMGWWG......................
""".split()
VMASK="""
.........120281.................
........09999991...441.03684....
.......27999999402799888998982..
.......8999999887999888999887860
......09889995999999598995999997
.....199959998999999599998999992
.110499998999999999989999988885.
0999999999999995999999999998971.
499878889889999899997459599897..
899889999889999999980..0389885..
89959999999999959992......3770..
6988999999599995961.............
499599999989961.................
.49899889960....................
..299899993.....................
...0477520......................
""".split()
CONT="""
.........000000...........0.....
........00110000..0692.119960...
.......01454000405989999899605..
.......4065600069999699999999000
......12357404079990409907000000
.....100053330079990607300599820
.000020003346000053020000499998.
0000003000676005000033000699792.
000340320333300000000300609999..
000000000000000000000..0007996..
00040000000000060000.....02982..
0002100000600000000.........0...
000400330000000.0...............
.20109300000....................
..309900000.....................
...1399110......................
""".split()
TDOM="""
.........111222.................
........W1112222...333.35555....
.......1W111222222333333555555..
.......1411122222233333355555555
......1WW11122222233333355555555
.....4WW111122222233333355555555
.44444W1111122222233W3335555555.
4444444111112222222244444443333.
444444WW1551222222222W44444333..
4444442WW233333333333..4444333..
44444422W25333333333......4333..
4444442WW2553333333.............
444444442233333.1...............
.44444W22233....................
..4444WW223.....................
...4442WW2......................
""".split()
VAL={'capital':3200,'industrial':2400,'bridge':2000,'city':1600,'reservoir':1600,'airport':1200,'rural':200,'forest':100,'mountain':50,'river':0}
THREAT={'1':('Very Low',.10),'2':('Low',.15),'3':('Medium',.25),'4':('High',.40),'5':('Very High',.80)}
BRIDGES={'I4','G8','G13','H13','U8','V8'}
AIRPORT={'C11','D11','E11','P3','Q3'}
# contour-count false positives: icons, bridge wing marks, border/river blends, opaque facility cells
NOT_MTN={'P3','AD3','H4','N5','U5','Z5','J6','U6','P8','D9','E9','J9','K9','Y9','D11','P11','D12','E12','K12','D13','D14','F6','F7','G5','H16','I16'}
NAME={}
for n,cs in {'Capital':'D12 E12 C13 D13 E13 F13 C14 D14 E14 D15','Capital Airport':'C11 D11 E11','Oil Refinery':'D9 E9',
 'Data Centre':'J9 K9','Power Station':'K11 K12 L12','Mine':'O11 P11 P12 Q12','Reservoir':'T5 U5 V5','Dam':'T6 U6 V6',
 'Steel Works':'Y5 Z5 Z6','Border Town':'AC3 AD3 AD4','East City':'X8 Y8 W9 X9 Y9 Z9 X10 Y10','Midtown':'P7 Q7 O8 P8 Q8 R8 O9 P9',
 'University':'M5 N5 N6','Castle':'J6','Northern Airstrip':'P3 Q3','North Bridge':'I4','Central Bridge':'G8','Capital Bridge':'G13 H13','East Bridge':'U8 V8'}.items():
    for c in cs.split(): NAME[c]=n
def build():
    cells={}
    for r in range(16):
        for c in range(32):
            if VMASK[r][c]=='.': continue
            cid=f"{COLS[c]}{r+1}"; ch=VDOM[r][c]
            if cid in BRIDGES: typ='bridge'
            elif cid in AIRPORT: typ='airport'
            else: typ={'C':'capital','I':'industrial','Y':'city','R':'reservoir','G':'rural','F':'forest','f':'forest','M':'mountain','A':'mountain','W':'river'}[ch]
            t=TDOM[r][c]
            if t not in THREAT:
                # river-coloured or masked on threat map: take majority of in-country neighbours
                nb=[TDOM[rr][cc] for rr in range(max(0,r-1),min(16,r+2)) for cc in range(max(0,c-1),min(32,c+2)) if TDOM[rr][cc] in THREAT]
                t=max(sorted(set(nb)),key=nb.count) if nb else '1'
            cont=CONT[r][c]
            mtn = (cont not in '.0') and cid not in NOT_MTN and typ not in ('river','bridge')
            if typ in('capital','industrial','city','reservoir','airport'): mtn=False   # opaque facility fills show no contour lines
            if typ=='mountain': mtn=True
            if ch=='f': mtn=True
            cells[cid]=dict(id=cid,col=c,row=r+1,type=typ,value=VAL[typ],zone=THREAT[t][0],pdmg=THREAT[t][1],mtn=mtn,name=NAME.get(cid,''),inside=int(VMASK[r][c]))
    # ---- official values read from the organisers' Centerland Map Simulator (30 Nov 2026)
    Z={10:'Very Low',15:'Low',25:'Medium',40:'High',80:'Very High'}
    def put(cid,typ,p,mtn):
        col=0
        import re
        m=re.match(r'([A-Z]+)(\d+)',cid); c=COLS.index(m.group(1)); r=int(m.group(2))
        cells[cid]=dict(id=cid,col=c,row=r,type=typ,value=VAL[typ],zone=Z[p],pdmg=p/100,mtn=mtn,name=NAME.get(cid,''),inside=0)
    for cid,typ,p,mtn in (('AA1','mountain',80,True),('S2','mountain',25,True),('AC2','mountain',80,True),('Z11','rural',40,False),('AC12','mountain',25,False),('Q13','rural',25,False),('A14','rural',40,False)):
        put(cid,typ,p,mtn)
    for cid in 'R3 X3 R4 X4 S5 W5 AA8 AE8 AC11 E15 F15'.split(): cells[cid].update(type='rural',value=200)
    for cid in 'AD7 AB9 AC10'.split(): cells[cid].update(type='forest',value=100)
    for cid in 'H4 M4 G5 O5 F6 O6 F7 H7 J8'.split(): cells[cid]['mtn']=True
    return cells
if __name__=='__main__':
    cells=build()
    with open('grid.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id','col','row','type','value','zone','pdmg','mtn','name','inside']); w.writeheader()
        for c in cells.values(): w.writerow(c)
    import collections
    print('cells in country:',len(cells))
    by=collections.Counter(c['type'] for c in cells.values()); print(dict(by))
    tot=sum(c['value'] for c in cells.values()); print('total economic value $M:',tot)
    L=sum(c['value']*c['pdmg'] for c in cells.values()); print('expected damage given war $M:',round(L))
    hv=sum(c['value']*c['pdmg'] for c in cells.values() if c['value']>=1200); print('  of which high-value facilities:',round(hv),' low-value land:',round(L-hv))
    byn=collections.defaultdict(lambda:[0,0,0])
    for c in cells.values():
        if c['name']: byn[c['name']][0]+=1; byn[c['name']][1]+=c['value']; byn[c['name']][2]+=c['value']*c['pdmg']
    for n,(k,v,e) in sorted(byn.items(),key=lambda x:-x[1][2]): print(f"  {n:18s} cells={k:2d} value={v:6d} E[dmg|war]={e:7.0f}")
    byz=collections.defaultdict(lambda:[0,0])
    for c in cells.values(): byz[c['zone']][0]+=1; byz[c['zone']][1]+=c['value']*c['pdmg']
    print({k:(v[0],round(v[1])) for k,v in byz.items()})
    print('mountainous cells:',sum(c['mtn'] for c in cells.values()))
    for r in range(1,17):
        print(f"{r:2d} "+''.join((('^' if cells[f'{COLS[c]}{r}']['mtn'] else cells[f'{COLS[c]}{r}']['type'][0]) if f'{COLS[c]}{r}' in cells else ' ') for c in range(32)))
