"""Original MIT. Real packed DLL election/ack IPC between two owned processes.

Only a freshly generated GUID local mutex/pipe namespace is used. No existing
application instance is contacted. Run beneath the bounded owned-process helper.
"""
import argparse
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import uuid

def load(path):
    dll=c.WinDLL(str(path.resolve(strict=True)),winmode=0x100|0x800)
    for name in ('in_acquire','in_poll'):
        fn=getattr(dll,name);fn.argtypes=[c.c_char_p];fn.restype=c.c_void_p
    dll.in_release.argtypes=[c.c_char_p];dll.in_release.restype=c.c_int
    dll.in_free_string.argtypes=[c.c_void_p];dll.in_free_string.restype=None
    dll.in_last_error_code.argtypes=[];dll.in_last_error_code.restype=c.c_int
    return dll

def call(dll,name,data):
    ptr=getattr(dll,name)(json.dumps(data,ensure_ascii=False).encode())
    if not ptr:raise RuntimeError(f'{name} code={dll.in_last_error_code()}')
    try:return json.loads(c.string_at(ptr))
    finally:dll.in_free_string(ptr)

def child(args):
    if not args.namespace.startswith('dt-instance-'):raise ValueError('Owned namespace prefix required')
    uuid.UUID(hex=args.namespace[len('dt-instance-'):])
    dll=load(args.dll)
    result=call(dll,'in_acquire',dict(name=args.namespace,scope='local',forward_args={'text':'Owned café 文本','nonce':args.namespace},forward_timeout_ms=1500))
    if result.get('role')=='primary':
        dll.in_release(json.dumps({'token':result['token']}).encode())
        raise RuntimeError('Expected separately owned primary')
    print(json.dumps(result),flush=True)
    commands=queue.Queue();reader=threading.Thread(target=lambda:commands.put(sys.stdin.readline()),daemon=True);reader.start()
    if commands.get(timeout=12).strip()!='exit':raise RuntimeError('Owned child release marker')
    reader.join(timeout=1)
    return 0

def main(args):
    if not args.work_root or not args.work_root.is_absolute() or not args.dll.is_absolute():raise ValueError('Absolute owned root and DLL required')
    for item in (args.work_root,*args.work_root.parents):
        if item.is_symlink() or item.is_junction():raise ValueError('Linked work paths rejected')
    root=args.work_root.resolve();repo=Path(__file__).resolve().parents[4]
    if root.exists() or not root.parent.is_dir() or root==repo or root.is_relative_to(repo) or repo.is_relative_to(root):raise ValueError('New external work root required')
    root.mkdir();namespace='dt-instance-'+uuid.uuid4().hex;checks=[];token=None;secondary=None
    report=dict(valid=False,status='failed',checks=checks,dllSha256=hashlib.sha256(args.dll.read_bytes()).hexdigest(),scope='Two owned processes, GUID local mutex/pipe namespace only')
    dll=load(args.dll)
    def check(value,name):
        checks.append(dict(name=name,passed=bool(value)))
        if not value:raise AssertionError(name)
    try:
        elected=call(dll,'in_acquire',dict(name=namespace,scope='local'));check(elected['role']=='primary','actual local primary election');token=elected['token']
        secondary=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--dll',str(args.dll),'--namespace',namespace,'--child','--trust-owned-code'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
        messages=queue.Queue();reader=threading.Thread(target=lambda:messages.put(secondary.stdout.readline()),daemon=True);reader.start()
        forwarded=json.loads(messages.get(timeout=5));reader.join(timeout=1)
        check(forwarded.get('role')=='secondary' and forwarded.get('forwarded') is True,'separate process received actual ack')
        check(secondary.poll() is None,'secondary remains alive during primary release test')
        received=call(dll,'in_poll',dict(token=token,timeout_ms=1000))
        check(received['args']=={'text':'Owned café 文本','nonce':namespace},'actual pipe payload Unicode roundtrip')
        check(call(dll,'in_poll',dict(token=token,timeout_ms=30))['args'] is None,'message consumed once, bounded empty poll')
        no_args=call(dll,'in_acquire',dict(name=namespace,scope='local',forward_timeout_ms=50))
        check(no_args=={'role':'secondary','forwarded':False},'no-args secondary does not claim forwarding')
        oversized=dll.in_acquire(json.dumps(dict(name=namespace,scope='local',forward_args='x'*(1048576+1),forward_timeout_ms=50)).encode())
        if oversized:dll.in_free_string(oversized)
        check(not oversized and dll.in_last_error_code()==1,'oversized outgoing frame explicitly rejected')
        check(call(dll,'in_poll',dict(token=token,timeout_ms=30))['args'] is None,'oversized frame never enters primary mailbox')
        started=time.monotonic();check(dll.in_release(json.dumps(dict(token=token)).encode())==0,'primary release joins real listener')
        check(time.monotonic()-started<3,'primary release bounded while pipe pending')
        released=token;token=None
        check(dll.in_release(json.dumps(dict(token=released)).encode())==3,'released token cannot be reused')
        check(secondary.poll() is None,'live secondary did not retain mutex ownership')
        elected=call(dll,'in_acquire',dict(name=namespace,scope='local'));token=elected.get('token')
        check(elected['role']=='primary' and token>released,'reacquire primary while old secondary process stays alive')
        check(dll.in_release(json.dumps(dict(token=token)).encode())==0,'reacquired primary closes cleanly');token=None
        secondary.stdin.write('exit\n');secondary.stdin.flush();out,err=secondary.communicate(timeout=5)
        check(secondary.returncode==0,'owned secondary exits normally')
        # A second owned GUID mutex deliberately has no pipe server. Failure
        # to receive an ack must remain false and respect the short deadline.
        kernel=c.WinDLL('kernel32',use_last_error=True)
        kernel.CreateMutexW.argtypes=[c.c_void_p,w.BOOL,w.LPCWSTR];kernel.CreateMutexW.restype=w.HANDLE
        kernel.CloseHandle.argtypes=[w.HANDLE];kernel.CloseHandle.restype=w.BOOL
        missing_server='dt-instance-'+uuid.uuid4().hex
        mutex=kernel.CreateMutexW(None,False,'Local\\'+missing_server)
        if not mutex:raise OSError(c.get_last_error(),'Owned timeout fixture mutex')
        try:
            started=time.monotonic();failed_forward=call(dll,'in_acquire',dict(name=missing_server,scope='local',forward_args='owned timeout control',forward_timeout_ms=100))
            check(failed_forward=={'role':'secondary','forwarded':False},'no ack never reports forwarding success')
            check(time.monotonic()-started<2,'missing owned pipe forwarding timeout bounded')
        finally:kernel.CloseHandle(mutex)
        report.update(valid=True,status='passed')
    except Exception as error:report['error']=str(error)
    finally:
        if token is not None:dll.in_release(json.dumps(dict(token=token)).encode())
        if secondary is not None and secondary.poll() is None:secondary.terminate();secondary.wait(timeout=5)
    with (root/'result.json').open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2)
    print(f"INSTANCE_NATIVE_RESULT checks={len(checks)} valid={report['valid']}")
    return 0 if report['valid'] else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--dll',required=True,type=Path);parser.add_argument('--work-root',type=Path);parser.add_argument('--child',action='store_true');parser.add_argument('--namespace');parser.add_argument('--trust-owned-code',action='store_true');args=parser.parse_args()
    if os.name!='nt':parser.error('Windows field test required')
    if not args.trust_owned_code:parser.error('Explicit --trust-owned-code required')
    raise SystemExit(child(args) if args.child else main(args))
