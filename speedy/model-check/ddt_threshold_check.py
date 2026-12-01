"""SPEEDY-192 model checks: S-box clauses vs DDT on all 4096 points, and the weight threshold rule vs the exact
value 72+10*log2(4/3) over all weight classes with <=25 active S-boxes. Usage: ddt_threshold_check.py SRC_DIR"""
import sys, pickle, math, collections, json
import os
S=os.path.expanduser(sys.argv[1]) if len(sys.argv)>1 else "src"
sys.path.insert(0,S)
import speedy
DDT=speedy.DDT
vals=collections.Counter(DDT[a][b] for a in range(1,64) for b in range(64))
print("DDT value histogram (a!=0):",sorted(vals.items()))
print("row0:",DDT[0][0], sum(1 for b in range(1,64) if DDT[0][b]))
print("nonzero->zero possible:", any(DDT[a][0] for a in range(1,64)))
cubes,wcls=pickle.load(open(S+"/ddt_cubes.pkl","rb"))
print("main cubes",len(cubes), {v:len(c) for v,c in wcls.items()})
def covered(cs):
    cov=set()
    for cube in cs:
        free=[b for b in range(12) if b not in cube]; base=sum(v<<b for b,v in cube.items())
        for m in range(1<<len(free)):
            p=base
            for k,b in enumerate(free):
                if (m>>k)&1: p|=1<<b
            cov.add(p)
    return cov
forb={a|(b<<6) for a in range(64) for b in range(64) if DDT[a][b]==0}
print("main clauses forbid exactly DDT==0 points:", covered(cubes)==forb, len(forb))
for val in (2,4,6):
    pts={a|(b<<6) for a in range(1,64) for b in range(64) if DDT[a][b]==val}
    print("class",val,"cubes cover exactly DDT==val:",covered(wcls[val])==pts,len(pts))
# weight threshold exactness
w6=math.log2(64/6)-3
wlt=76.1503749
print("w6",repr(w6),"72+10*w6",repr(72+10*w6))
# all achievable weights with n<=25 actives: 3n+2k2+k4+w6*k6, k2+k4+k6<=n ; list those in [76.0,76.3]
near=set()
for n in range(1,26):
    for k2 in range(n+1):
        for k4 in range(n+1-k2):
            for k6 in range(n+1-k2-k4):
                w=3*n+2*k2+k4+w6*k6
                if 76.1<=w<=76.2: near.add((round(w,10),n,k2,k4,k6))
ws=sorted(set(x[0] for x in near)); print("achievable weights in [76.1,76.2]:",ws)
# does the encoded constraint (as coded, with 1e-9) allow exactly weights < wlt ?
def allowed(n,k2,k4,k6,nmax=25):
    if n>nmax: return False
    for nn in range(1,n+1):
        for a in range(0,k2+1):
            for b in range(0,k4+1):
                base=3*nn+2*a+b
                if base>=wlt-1e-9: return False
                k6max=int(math.floor((wlt-base-1e-9)/w6))
                if k6max<nmax and k6>k6max: return False
    return True
bad=0;tot=0
for n in range(1,26):
    for k2 in range(n+1):
        for k4 in range(n+1-k2):
            for k6 in range(n+1-k2-k4):
                tot+=1
                w=3*n+2*k2+k4+w6*k6
                if allowed(n,k2,k4,k6)!=(w<72+10*w6-1e-12): bad+=1; print("MISMATCH",n,k2,k4,k6,w,allowed(n,k2,k4,k6))
print("combos",tot,"mismatch between encoded rule and 'w < 72+10*log2(4/3)':",bad)
# paper trails
T=json.load(open(S+"/paper_speedy_trails.json"))
print(type(T), list(T)[:12] if isinstance(T,dict) else len(T))
