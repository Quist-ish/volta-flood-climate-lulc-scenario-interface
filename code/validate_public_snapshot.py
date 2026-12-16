from pathlib import Path
import csv, hashlib, gzip, json
ROOT=Path(__file__).resolve().parents[1]
def check():
    rows=list(csv.DictReader((ROOT/'FILE_MANIFEST.csv').open(encoding='utf-8',newline='')))
    seen=set()
    for r in rows:
        p=ROOT/r['relative_path']
        assert r['relative_path'] not in seen, r['relative_path']
        seen.add(r['relative_path'])
        b=p.read_bytes()
        assert len(b)==int(r['size_bytes']) and hashlib.sha256(b).hexdigest()==r['sha256'],str(p)
        if p.suffix=='.py': compile(b,str(p),'exec')
        elif p.suffix=='.ipynb': assert isinstance(json.loads(b)['cells'],list)
    lines=(ROOT/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines()
    checks=dict(line.split('  ',1)[::-1] for line in lines)
    assert set(checks)==seen|{'FILE_MANIFEST.csv'}
    for p,h in checks.items(): assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h,p
    with gzip.open(ROOT/'data/analysis_ready/CAP500_FACTORIAL_PREDICTIONS.csv.gz','rt',encoding='utf-8',newline='') as f:
        d={}
        for r in csv.DictReader(f):
            key=tuple(r[k] for k in ['cell_id','climate_model','scenario','period'])
            s=d.setdefault(key,{})
            assert r['state'] not in s
            s[r['state']]=float(r['prob_cap500'])
    assert len(d)==619*7*2*3 and all(set(s)=={'C0L0','C1L0','C0L1','C1L1'} for s in d.values())
    print('PASS:',len(rows),'manifest files;',len(d)*4,'CAP500 rows. Partial snapshot only; no full RAW/Direct-Hou reproduction.')
if __name__=='__main__': check()
