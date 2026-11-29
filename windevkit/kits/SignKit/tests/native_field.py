"""Original MIT: read-only consumer of the cache-only trusted-owned SignKit build."""
import argparse, ctypes as c, hashlib, json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for n in ('dll','work-root','signed','unsigned'):p.add_argument('--'+n,required=True,type=Path)
p.add_argument('--trust-owned-code',required=True,action='store_true');a=p.parse_args()
repo=Path(__file__).resolve().parents[4];root=a.work_root
if not all(x.is_absolute() for x in (root,a.dll,a.signed,a.unsigned)) or root.exists() or not root.parent.is_dir() or root==repo or root.is_relative_to(repo) or repo.is_relative_to(root):raise ValueError('Absolute inputs and new external output root required')
for x in (root,*root.parents):
 if x.is_symlink() or x.is_junction():raise ValueError('Linked output rejected')
root.mkdir();rows=[];r=dict(valid=False,checks=rows,dllSha256=hashlib.sha256(a.dll.read_bytes()).hexdigest(),policy='cache-only URL retrieval; UI none; revocation off')
d=c.WinDLL(str(a.dll.resolve(strict=True)),winmode=0x100|0x800)
for n in ('sg_inspect','sg_verify'):
 f=getattr(d,n);f.argtypes=[c.c_char_p];f.restype=c.c_void_p
d.sg_free_string.argtypes=[c.c_void_p];d.sg_free_string.restype=None;d.sg_last_error_code.restype=c.c_int;d.sg_last_error.restype=c.c_char_p
def call(n,path):
 ptr=getattr(d,n)(str(path).encode())
 if not ptr:raise RuntimeError(f'{n}: {d.sg_last_error_code()} {d.sg_last_error().decode()}')
 try:return json.loads(c.string_at(ptr))
 finally:d.sg_free_string(ptr)
def check(v,n):
 rows.append(dict(name=n,passed=bool(v)))
 if not v:raise AssertionError(n)
try:
 before=hashlib.sha256(a.signed.read_bytes()).hexdigest();i=call('sg_inspect',a.signed)
 check(i['has_signature'] and i['cert_table']['size']>0,'OS fixture embedded certificate table confirmed before verify')
 v=call('sg_verify',a.signed);r['signed']=dict(sha256=before,sizeBytes=a.signed.stat().st_size,inspection=i,verdict=v)
 check(v['status']=='trusted' and v['code_hex']=='0x00000000','actual cache-only OS signature trusted')
 check(not call('sg_inspect',a.unsigned)['has_signature'],'owned fixture unsigned')
 v=call('sg_verify',a.unsigned);r['unsigned']=v
 check(v['status']=='unsigned' and v['code_hex']=='0x800B0100','actual unsigned negative raw status')
 check(hashlib.sha256(a.signed.read_bytes()).hexdigest()==before,'OS fixture unchanged');r['valid']=True
except Exception as e:r['error']=str(e)
r['limits']=['One embedded-signed OS file and owned unsigned executable; no current revocation certification or online retry']
(root/'result.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print(f'SIGN_NATIVE_RESULT checks={len(rows)} valid={r["valid"]}');raise SystemExit(0 if r['valid'] else 1)
