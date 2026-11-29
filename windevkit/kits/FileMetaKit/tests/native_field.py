"""Original MIT: trusted owned DLL consumer; all fixtures/writes stay in a new root."""
import argparse
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
import struct
import zlib

def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
def png():return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',2,1,8,2,0,0,0))+chunk(b'tEXt',b'Title\0Original')+chunk(b'IDAT',zlib.compress(b'\0\xff\0\0\0\xff\0'))+chunk(b'IEND',b'')
def png_chunks(data):
    result=[];at=8
    while at<len(data):
        length=struct.unpack_from('>I',data,at)[0];kind=data[at+4:at+8];body=data[at+8:at+8+length];crc=struct.unpack_from('>I',data,at+8+length)[0]
        if crc!=(zlib.crc32(kind+body)&0xffffffff):raise AssertionError('Written PNG CRC mismatch')
        result.append((kind,body));at+=length+12
    if at!=len(data):raise AssertionError('Written PNG chunk bounds')
    return result

def main(args):
    if not args.work_root.is_absolute() or not args.dll.is_absolute():raise ValueError('Explicit absolute paths required')
    for item in (args.work_root,*args.work_root.parents):
        if item.is_symlink() or item.is_junction():raise ValueError('Linked work paths are not supported')
    root=args.work_root.resolve()
    repo=Path(__file__).resolve().parents[4]
    if root==repo or root.is_relative_to(repo) or repo.is_relative_to(root) or root.exists() or not root.parent.is_dir():raise ValueError('New external work root required')
    root.mkdir();checks=[];report=dict(valid=False,status='failed',checks=checks,dllSha256=hashlib.sha256(args.dll.read_bytes()).hexdigest(),limits=['Only owned metadata fixtures; no media decoder, whole-format or large-file certification'])
    dll=c.WinDLL(str(args.dll.resolve(strict=True)),winmode=0x100|0x800)
    for name,count in (('fm_read',1),('fm_write',2),('fm_compare',2)):
        fn=getattr(dll,name);fn.argtypes=[c.c_char_p]*count;fn.restype=c.c_void_p
    dll.fm_free_string.argtypes=[c.c_void_p];dll.fm_free_string.restype=None
    dll.fm_last_error_code.argtypes=[];dll.fm_last_error_code.restype=c.c_int
    def check(value,name):
        checks.append(dict(name=name,passed=bool(value)))
        if not value:raise AssertionError(name)
    def call(name,*values):
        ptr=getattr(dll,name)(*[str(v).encode('utf-8') for v in values])
        if not ptr:raise RuntimeError(f'{name} failed code={dll.fm_last_error_code()}')
        try:return json.loads(c.string_at(ptr))
        finally:dll.fm_free_string(ptr)
    try:
        image=root/'image café 文本 🧪.png';original=png();image.write_bytes(original)
        meta=call('fm_read',image)
        check(meta['supported'] and meta['fields']['width']==2 and meta['fields']['height']==1,'actual DLL PNG dimensions')
        check(meta['file_name']==image.name,'Unicode and spaces path roundtrip')
        check(meta['fields']['Title']=='Original','original PNG text')
        applied=call('fm_write',image,json.dumps({'Title':'Changed café','Comment':'Owned fixture'}))
        check(applied['format']=='png_text','actual PNG writer format')
        check(Path(str(image)+'.bak').read_bytes()==original,'PNG backup exactly original')
        written=png_chunks(image.read_bytes());before=png_chunks(original)
        check([item for item in written if item[0]!=b'tEXt']==[item for item in before if item[0]!=b'tEXt'],'PNG image chunks preserved and all CRCs valid')
        check(call('fm_read',image)['fields']['Title']=='Changed café','PNG text roundtrip')
        check(not call('fm_compare',image,Path(str(image)+'.bak'))['identical_metadata'],'actual metadata comparison detects edit')
        check(not Path(str(image)+'.tmp-fm').exists(),'PNG staging file removed')

        song=root/'song with spaces.mp3';audio=b'\xff\xfb\x90\x64'+bytes(413);song.write_bytes(audio)
        check(call('fm_read',song)['supported'],'actual MP3 header recognized')
        applied=call('fm_write',song,json.dumps({'title':'Owned title','artist':'DevTools','track':7,'year':'2026'}))
        check(applied['format']=='id3v1','actual ID3v1 writer format')
        check(Path(str(song)+'.bak').read_bytes()==audio,'MP3 backup exactly original')
        check(song.read_bytes()[:len(audio)]==audio,'MP3 frame bytes preserved')
        tags=call('fm_read',song)['fields']
        check(tags['title']=='Owned title' and tags['artist']=='DevTools' and int(tags['track'])==7,'MP3 tag roundtrip')
        check(not Path(str(song)+'.tmp-fm').exists(),'MP3 staging file removed')

        truncated=root/'truncated.png';truncated.write_bytes(b'\x89PNG\r\n\x1a\n\0')
        bad=call('fm_read',truncated)
        check(bad['supported'] and bool(bad.get('parse_error')),'truncated supported format reports parse_error')
        unsupported=root/'owned.unknown';unsupported.write_bytes(b'owned bytes')
        check(not call('fm_read',unsupported)['supported'],'unsupported format JSON is not a crash')
        rejected=dll.fm_write(str(unsupported).encode(),b'{"title":"no"}')
        check(not rejected and dll.fm_last_error_code()==2,'unsupported write explicitly rejected')
        check(unsupported.read_bytes()==b'owned bytes' and not Path(str(unsupported)+'.bak').exists(),'unsupported write leaves bytes and siblings unchanged')
        missing=dll.fm_read(str(root/'missing.png').encode())
        check(not missing and dll.fm_last_error_code()==3,'missing file explicit not found')
        check(not dll.fm_read(None) and dll.fm_last_error_code()==1,'null path explicit invalid argument')

        kernel=c.WinDLL('kernel32',use_last_error=True)
        kernel.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p,w.DWORD,w.DWORD,w.HANDLE];kernel.CreateFileW.restype=w.HANDLE
        kernel.CloseHandle.argtypes=[w.HANDLE];kernel.CloseHandle.restype=w.BOOL
        lock=kernel.CreateFileW(str(image),0x80000000,0,None,3,0,None)
        if lock==c.c_void_p(-1).value:raise OSError(c.get_last_error(),'Owned exclusive fixture lock')
        try:
            unreadable=dll.fm_read(str(image).encode('utf-8'))
            check(not unreadable and dll.fm_last_error_code()!=0,'real Windows sharing-denied read fails explicitly')
        finally:kernel.CloseHandle(lock)
        check(call('fm_read',image)['fields']['Title']=='Changed café','read recovers after owned lock closes')
        report.update(valid=True,status='passed')
    except Exception as error:report['error']=str(error)
    with (root/'result.json').open('x',encoding='utf-8') as stream:json.dump(report,stream,indent=2)
    print(f"FILEMETA_NATIVE_RESULT checks={len(checks)} valid={report['valid']}")
    return 0 if report['valid'] else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--dll',required=True,type=Path);parser.add_argument('--work-root',required=True,type=Path);parser.add_argument('--trust-owned-code',action='store_true');args=parser.parse_args()
    if os.name!='nt':parser.error('Windows field test required')
    if not args.trust_owned_code:parser.error('Explicit --trust-owned-code required')
    raise SystemExit(main(args))
