import sys, os, time; sys.path.insert(0, os.path.expanduser("~/exp_runs/ballet-ub-20261119/scripts"))
from ballet_sat import *
for n,R,mats in [(128,4,0),(128,5,0),(128,6,0),(128,6,1),(256,5,0)]:
    t=time.time(); M=Model(n,R,matsui=bool(mats),kmax=40); r=M.minimize(lo=0); print(n,R,mats,r["k"],r["optimal"],check_states(n,r["states"]), round(time.time()-t,1), flush=True)
