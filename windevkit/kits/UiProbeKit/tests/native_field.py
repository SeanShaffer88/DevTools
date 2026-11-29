"""Original MIT independent consumer of an explicitly trusted owned UiProbe DLL.

Inspects/actions only two freshly spawned, identity-checked fixture processes.
Never calls up_list_windows, sends global input, or captures desktop pixels.
"""
import argparse
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

if os.name != 'nt':
    raise SystemExit('This owned Windows UIA field test is unsupported on this host.')
u = c.WinDLL('user32', use_last_error=True)
k = c.WinDLL('kernel32', use_last_error=True)
u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)];u.GetWindowThreadProcessId.restype=w.DWORD
u.GetClassNameW.argtypes=[w.HWND,w.LPWSTR,c.c_int];u.GetClassNameW.restype=c.c_int
u.GetWindowTextW.argtypes=[w.HWND,w.LPWSTR,c.c_int];u.GetWindowTextW.restype=c.c_int
u.IsWindow.argtypes=[w.HWND];u.IsWindow.restype=w.BOOL
u.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM];u.PostMessageW.restype=w.BOOL
u.GetDlgItem.argtypes=[w.HWND,c.c_int];u.GetDlgItem.restype=w.HWND
u.SendMessageTimeoutW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM,w.UINT,w.UINT,c.POINTER(c.c_size_t)];u.SendMessageTimeoutW.restype=c.c_size_t
k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];k.OpenProcess.restype=w.HANDLE
k.CloseHandle.argtypes=[w.HANDLE];k.CloseHandle.restype=w.BOOL
k.GetProcessTimes.argtypes=[w.HANDLE,c.POINTER(w.FILETIME),c.POINTER(w.FILETIME),c.POINTER(w.FILETIME),c.POINTER(w.FILETIME)];k.GetProcessTimes.restype=w.BOOL
k.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)];k.QueryFullProcessImageNameW.restype=w.BOOL
CALLBACK=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
u.EnumWindows.argtypes=[CALLBACK,w.LPARAM];u.EnumWindows.restype=w.BOOL
class GuiThreadInfo(c.Structure):
    _fields_=[('size',w.DWORD),('flags',w.DWORD),('active',w.HWND),('focus',w.HWND),('capture',w.HWND),('menu',w.HWND),('move',w.HWND),('caret',w.HWND),('rect',w.RECT)]
u.GetGUIThreadInfo.argtypes=[w.DWORD,c.POINTER(GuiThreadInfo)];u.GetGUIThreadInfo.restype=w.BOOL

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def text(hwnd):
    value=c.create_unicode_buffer(512);u.GetWindowTextW(hwnd,value,len(value));return value.value

class Owned:
    def __init__(self,image,kind):
        self.process=None;self.handle=None
        try:self.open(image,kind)
        except BaseException:
            if self.process is not None and self.process.poll() is None:self.process.terminate();self.process.wait(timeout=5)
            if self.handle:k.CloseHandle(self.handle);self.handle=None
            raise
    def open(self,image,kind):
        self.image=Path(image).resolve(strict=True);self.kind=kind;self.hwnd=None;self.handle=None;self.closed=False
        startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=4
        self.process=subprocess.Popen([str(self.image)],startupinfo=startup,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        self.handle=k.OpenProcess(0x1000|0x100000,False,self.process.pid)
        if not self.handle:raise OSError(c.get_last_error(),'Owned process handle')
        self.created=self.creation()
        deadline=time.monotonic()+8
        while self.hwnd is None:
            if self.process.poll() is not None:raise RuntimeError('Fixture exited before window')
            candidates=[]
            @CALLBACK
            def visit(hwnd,_):
                pid=w.DWORD();u.GetWindowThreadProcessId(hwnd,c.byref(pid))
                # Filter by owned PID before reading any class name or title.
                if pid.value==self.process.pid:
                    name=c.create_unicode_buffer(256);u.GetClassNameW(hwnd,name,len(name))
                    if name.value==self.kind:candidates.append(hwnd)
                return True
            if not u.EnumWindows(visit,0):raise OSError(c.get_last_error(),'Owned window enumeration')
            if len(candidates)>1:raise RuntimeError('Ambiguous owned fixture windows')
            if candidates:self.hwnd=candidates[0];break
            if time.monotonic()>deadline:raise TimeoutError('Owned window readiness')
            time.sleep(.01)
        self.verify()
    def creation(self):
        fields=[w.FILETIME() for _ in range(4)]
        if not k.GetProcessTimes(self.handle,*map(c.byref,fields)):raise OSError(c.get_last_error(),'Process creation identity')
        return fields[0].dwLowDateTime|(fields[0].dwHighDateTime<<32)
    def verify(self):
        if self.process.poll() is not None or not u.IsWindow(self.hwnd):raise RuntimeError('Owned fixture no longer live')
        pid=w.DWORD();u.GetWindowThreadProcessId(self.hwnd,c.byref(pid))
        buffer=c.create_unicode_buffer(32768);size=w.DWORD(len(buffer))
        if not k.QueryFullProcessImageNameW(self.handle,0,buffer,c.byref(size)):raise OSError(c.get_last_error(),'Owned image identity')
        if pid.value!=self.process.pid or self.creation()!=self.created or os.path.normcase(buffer.value)!=os.path.normcase(str(self.image)):raise RuntimeError('Target identity mismatch')
    def close(self):
        try:
            if self.process.poll() is None:
                self.verify()
                if not u.PostMessageW(self.hwnd,0x10,0,0):raise OSError(c.get_last_error(),'Owned WM_CLOSE')
                self.process.wait(timeout=5)
            if self.process.returncode!=0:raise RuntimeError('Owned fixture did not exit normally')
            self.closed=True
        finally:
            if self.process.poll() is None:self.process.terminate();self.process.wait(timeout=5)
            if self.handle:k.CloseHandle(self.handle);self.handle=None

class Probe:
    def __init__(self,path):
        self.dll=c.WinDLL(str(Path(path).resolve(strict=True)),winmode=0x100|0x800)
        for name in ('up_inspect','up_find'):
            fn=getattr(self.dll,name);fn.argtypes=[c.c_char_p];fn.restype=c.c_void_p
        self.dll.up_action.argtypes=[c.c_char_p];self.dll.up_action.restype=c.c_int
        self.dll.up_free_string.argtypes=[c.c_void_p];self.dll.up_free_string.restype=None
        self.dll.up_last_error_code.argtypes=[];self.dll.up_last_error_code.restype=c.c_int
        self.dll.up_last_error.argtypes=[];self.dll.up_last_error.restype=c.c_char_p
    def call(self,name,spec):
        ptr=getattr(self.dll,name)(json.dumps(spec,ensure_ascii=False).encode())
        if not ptr:raise RuntimeError(f'{name} code={self.dll.up_last_error_code()}: {self.dll.up_last_error().decode()}')
        try:
            data=c.string_at(ptr)
            if len(data)>2*1024*1024:raise RuntimeError('Owned tree output budget')
            return json.loads(data)
        finally:self.dll.up_free_string(ptr)
    def find(self,owned,**criteria):
        owned.verify();matches=self.call('up_find',dict(hwnd=owned.hwnd,**criteria))
        if len(matches)!=1:raise AssertionError(f'Expected one owned match for {criteria}; got {len(matches)}')
        return matches[0]['path']
    def action(self,owned,path,action,value=None):
        owned.verify();spec=dict(hwnd=owned.hwnd,path=path,action=action)
        if value is not None:spec['value']=value
        return self.dll.up_action(json.dumps(spec,ensure_ascii=False).encode())

def main(args):
    result=Path(args.result)
    if result.exists():raise ValueError('New result required')
    checks=[];fixtures=[];report=dict(valid=False,status='failed',dllSha256=digest(args.dll),checks=checks,fixtures=fixtures,pidFilteredTopLevelDiscoveryPerformed=True,unrelatedWindowTitlesRead=False,unscopedUiTreeEnumerationPerformed=False,globalInputPerformed=False,screenshotsPerformed=False)
    def check(ok,name):
        checks.append(dict(name=name,passed=bool(ok)))
        if not ok:raise AssertionError(name)
    probe=Probe(args.dll)
    try:
        for image,kind,extra in ((args.sample,'DevToolsOfflineSample',False),(args.controls,'DevToolsUiProbeOwnedFixture',True)):
            owned=Owned(image,kind);record=dict(imageSha256=digest(image),kind=kind,closed=False);fixtures.append(record)
            try:
                owned.verify();tree=probe.call('up_inspect',dict(hwnd=owned.hwnd,max_depth=12,max_nodes=256))
                check(tree['class_name']==kind and not tree['truncated'],'owned real UIA tree '+kind)
                capped=probe.call('up_inspect',dict(hwnd=owned.hwnd,max_depth=0,max_nodes=1))
                check(capped['truncated'] and not capped['children'],'real tree caps '+kind)
                check(probe.call('up_find',dict(hwnd=owned.hwnd,name='No such owned control'))==[],'missing owned find '+kind)
                check(probe.action(owned,[999999],'invoke')==3,'missing path rejected '+kind)
                if not extra:
                    button=probe.find(owned,name='Increment',control_type=50000)
                    check(probe.action(owned,button,'set_value','unsupported')==2,'button Value pattern explicitly unsupported')
                    check(probe.action(owned,button,'invoke')==0,'canonical sample Invoke pattern')
                    deadline=time.monotonic()+3
                    while not probe.call('up_find',dict(hwnd=owned.hwnd,name='Count: 1')):
                        if time.monotonic()>deadline:raise TimeoutError('Actual sample counter feedback')
                        time.sleep(.01)
                    check(True,'canonical sample count changed to one')
                else:
                    edit=probe.find(owned,automation_id='102',control_type=50004)
                    value='Owned café Ω 🧪'
                    check(probe.action(owned,edit,'set_value',value)==0,'actual Value pattern Unicode BSTR')
                    commit=probe.find(owned,name='Commit',control_type=50000)
                    check(probe.action(owned,commit,'invoke')==0,'owned Commit Invoke pattern')
                    feedback=u.GetDlgItem(owned.hwnd,101);deadline=time.monotonic()+3
                    while text(feedback)!=value:
                        if time.monotonic()>deadline:raise TimeoutError('Actual Value feedback')
                        time.sleep(.01)
                    check(True,'fixture readback matches Unicode Value')
                    option=probe.find(owned,automation_id='104')
                    check(probe.action(owned,option,'toggle')==0,'actual Toggle pattern')
                    state=c.c_size_t();control=u.GetDlgItem(owned.hwnd,104)
                    if not u.SendMessageTimeoutW(control,0xF0,0,0,0x2,1000,c.byref(state)):raise OSError(c.get_last_error(),'Owned checkbox readback')
                    check(state.value==1,'fixture checkbox state changed')
                    edit=probe.find(owned,automation_id='102',control_type=50004)
                    check(probe.action(owned,edit,'focus')==0,'actual Focus action')
                    edit_hwnd=u.GetDlgItem(owned.hwnd,102);pid=w.DWORD();thread=u.GetWindowThreadProcessId(edit_hwnd,c.byref(pid));info=GuiThreadInfo();info.size=c.sizeof(info)
                    deadline=time.monotonic()+3
                    while True:
                        owned.verify()
                        if not u.GetGUIThreadInfo(thread,c.byref(info)):raise OSError(c.get_last_error(),'Owned focus readback')
                        if info.focus==edit_hwnd or time.monotonic()>deadline:break
                        time.sleep(.01)
                    focus_pid=w.DWORD()
                    if info.focus:u.GetWindowThreadProcessId(info.focus,c.byref(focus_pid))
                    report['focusFeedback']=dict(matchesOwnedEdit=info.focus==edit_hwnd,focusPresent=bool(info.focus),focusIsOwned=focus_pid.value==owned.process.pid,activeWindowIsOwned=info.active==owned.hwnd)
                    check(info.focus==edit_hwnd,'owned GUI thread focus matches edit')
            finally:
                stale=owned.hwnd;owned.close();record['closed']=owned.closed
            check(not u.IsWindow(stale),'owned fixture HWND destroyed '+kind)
            ptr=probe.dll.up_inspect(json.dumps(dict(hwnd=stale,max_nodes=1,max_depth=0)).encode())
            if ptr:probe.dll.up_free_string(ptr)
            check(not ptr and probe.dll.up_last_error_code()!=0,'stale owned target rejected '+kind)
        report.update(valid=True,status='passed')
    except Exception as error:report['error']=str(error)
    finally:
        with result.open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2)
    print(f"UIPROBE_NATIVE_RESULT checks={len(checks)} failed={sum(not x['passed'] for x in checks)} valid={report['valid']}")
    return 0 if report['valid'] else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--dll',required=True,type=Path);parser.add_argument('--sample',required=True,type=Path);parser.add_argument('--controls',required=True,type=Path);parser.add_argument('--result',required=True,type=Path);parser.add_argument('--trust-owned-code',action='store_true')
    parsed=parser.parse_args()
    if not parsed.trust_owned_code:parser.error('Explicit --trust-owned-code is required before DLL/fixture execution')
    raise SystemExit(main(parsed))
