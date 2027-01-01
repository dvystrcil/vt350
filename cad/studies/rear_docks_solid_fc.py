# STUDY (rear-docks.md): real-solid check of rear_docks.py's box overlaps: gantry, docks and heads turned 180 deg
# against everything fixed except the dancers. Read-only, never saves. ~30 s:
#   REAR_SOLID_LOG=cad/data/logs/rear_docks_solid.log heavy-run.sh $APP freecadcmd $PWD/cad/studies/rear_docks_solid_fc.py
# "solid-turn: OK" last.
import FreeCAD, json, os, sys, time, traceback
H=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(os.path.dirname(H)); sys.path[:0]=[R+'/platform/freecad',H]
MODEL=os.environ.get('VT350_MODEL',os.path.expanduser('~/Documents/VT350/vt350-lite-92.FCStd'))
import linkgeo, rear_docks as rd
t0=time.time(); out=open(os.environ['REAR_SOLID_LOG'],'w')
def log(*a): out.write(f"[{time.time()-t0:6.1f}s] "+' '.join(map(str,a))+'\n'); out.flush()
try:
    doc=FreeCAD.openDocument(MODEL); log('open')
    info={o.Name for o in doc.Objects if linkgeo.is_leaf(o)}
    idx=json.load(open(MODEL[:-6]+'.parts.json'))['parts']
    P=[p for p in idx if not p['consumed'] and p['name'] in info]
    mov=[p for p in P if (rd.is_head(p) or rd.is_gantry(p)) and not rd.skipped(p)]
    fix=[p for p in P if not rd.is_head(p) and not rd.is_gantry(p) and not rd.skipped(p) and 'belt' not in rd._where(p).lower() and 'ancer' not in p['label']]
    cache={}
    def sh(n,turn):
        if (n,turn) not in cache:
            s=linkgeo.gshape(doc.getObject(n)).copy()
            if turn: s.rotate(FreeCAD.Vector(rd.PIVOT_X,rd.PIVOT_Y,0),FreeCAD.Vector(0,0,1),180)
            cache[(n,turn)]=s
        return cache[(n,turn)]
    k=0
    for m in mov:
        t=rd.turn_box(m['bbox'])
        for f in fix:
            if not rd.overlap(t,f['bbox'],0.0): continue
            k+=1
            a,b=sh(m['name'],True),sh(f['name'],False)
            try: v=a.common(b).Volume
            except Exception as e: log('ERR',m['label'],f['label'],e); continue
            if v>0.05: log(f"CLASH {v:9.1f} mm3 | {rd._where(m)[:40]} | {m['label'][:45]} x {f['label'][:50]}")
    log('pairs',k,'solid-turn: OK')
except Exception: log(traceback.format_exc())
os._exit(0)
