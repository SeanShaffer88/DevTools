// Original MIT build integration. Only the reviewed owned AppContainer broker invokes this.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const DLLS = { uac:'UAC.dll', execdos:'execDos.dll', w7tbp:'w7tbp.dll', moreinfo:'MoreInfo.dll', newtextreplace:'newtextreplace.dll', registry:'registry.dll', newadvsplash:'newadvsplash.dll' };
const hash = data => crypto.createHash('sha256').update(data).digest('hex');

export function buildPortablePlugins({tools, output, moduleRoot, run, map = value => value}) {
  const manifest = map(JSON.parse(fs.readFileSync(tools.portablePluginManifest, 'utf8')));
  if (manifest.schemaVersion !== 1 || manifest.plugins.length !== 7 || new Set(manifest.plugins.map(p=>p.id)).size !== 7) throw Error('Incomplete plugin source closure');
  for (const plugin of manifest.plugins) if (!DLLS[plugin.id] || plugin.redistributionApproved !== true || !plugin.licenseEvidence?.length) throw Error('Plugin grant is unresolved');
  const licensePath=path.join(moduleRoot,'LICENSE');const licenseStat=fs.lstatSync(licensePath);
  const license=fs.readFileSync(licensePath);const expectedLicense=manifest.originalLicense;
  if(!licenseStat.isFile()||licenseStat.isSymbolicLink()||!license.length||license.length>256*1024||!expectedLicense||license.length!==expectedLicense.sizeBytes||hash(license)!==expectedLicense.sha256||!license.includes(Buffer.from('Permission is hereby granted'))) throw Error('Original plugin license identity/grant is missing');
  const work = path.join(output,'plugin-build'); fs.mkdirSync(work);
  const source = path.join(work,'source'); fs.mkdirSync(source);
  fs.cpSync(moduleRoot,path.join(source,'original'),{recursive:true});
  const sdk=path.join(source,'sdk');fs.mkdirSync(sdk);
  for(const [from,to] of [['Contrib/ExDLL/pluginapi.c','pluginapi.c'],['Contrib/ExDLL/pluginapi.h','pluginapi.h'],['Contrib/ExDLL/nsis_tchar.h','nsis_tchar.h'],['Source/exehead/api.h','api.h'],['Unicode/COPYING','COPYING']]) fs.copyFileSync(path.join(manifest.sdkSourceRoot,from),path.join(sdk,to));
  const patches=[];
  function patch(file, before, after, reason) {
    const bytes=fs.readFileSync(file); const text=bytes.toString('utf8').replace(/\r\n?/g,'\n');
    if(text.split(before).length !== 2) throw Error('Reviewed patch context changed: '+reason);
    const changed=Buffer.from(text.replace(before,after));fs.writeFileSync(file,changed);
    patches.push({file:path.relative(source,file).split(path.sep).join('/'),reason,inputSha256:hash(bytes),outputSha256:hash(changed),before,after});
  }
  const dirs={};
  for(const plugin of manifest.plugins) {
    if(plugin.originalSource) dirs[plugin.id]=path.join(source,'original');
    else { const dir=path.join(source,plugin.id);fs.cpSync(plugin.sourceRoot,dir,{recursive:true});dirs[plugin.id]=path.join(dir,plugin.sourceSubdir || ''); }
  }
  patch(path.join(dirs.uac,'RunAs.cpp'),'max(GNLEN,MAX_COMPUTERNAME_LENGTH)','((GNLEN > MAX_COMPUTERNAME_LENGTH) ? GNLEN : MAX_COMPUTERNAME_LENGTH)','Express the original constant maximum without the removed Windows max macro');
  patch(path.join(dirs.uac,'uac.cpp'),'return GetProcAddress(hLib,Export);','return reinterpret_cast<void*>(GetProcAddress(hLib,Export));','Explicit Windows function-address representation conversion required by modern C++');
  const execfile=path.join(dirs.execdos,'execDos.c');
  const execRaw=fs.readFileSync(execfile);let exec=execRaw.toString('utf8').replace(/\r\n?/g,'\n');
  const count=exec.split('GlobalAlloc(GPTR, string_size)').length-1;
  if(count < 3 || count > 16) throw Error('Reviewed ExecDos allocation context changed');
  exec=exec.replaceAll('GlobalAlloc(GPTR, string_size)','GlobalAlloc(GPTR, (SIZE_T)string_size * sizeof(TCHAR))');
  fs.writeFileSync(execfile,exec);
  patches.push({file:'execdos/'+path.basename(execfile),reason:'Allocate Unicode TCHAR buffers in bytes, preventing capacity overflow',replacements:count,inputSha256:hash(execRaw),outputSha256:hash(Buffer.from(exec)),before:'GlobalAlloc(GPTR, string_size)',after:'GlobalAlloc(GPTR, (SIZE_T)string_size * sizeof(TCHAR))'});
  patch(execfile,'NSISFUNC(exec)\n{','NSISFUNC(exec)\n{\n  // DevTools: bound TCHAR capacity before byte multiplication/allocation.\n  if (string_size < 2 || string_size > 32768 || !stacktop) { if (extra && extra->exec_flags) extra->exec_flags->exec_error = 1; return; }','Validate Unicode capacity before allocating or consuming caller buffers');
  const taskbar=path.join(dirs.w7tbp,'w7tbp.cpp'); let tb=fs.readFileSync(taskbar,'utf8').replace(/\r\n?/g,'\n');
  const declarations=tb.slice(tb.indexOf('enum\tTBPFLAG {'),tb.indexOf('#define NSISCALL __stdcall'));
  if(!declarations.includes('class ITaskbarList3')) throw Error('Reviewed taskbar declaration context changed');
  patch(taskbar,declarations,'// Use the complete ITaskbarList3 declarations from the saved modern Windows headers.\n\n','Remove obsolete local declarations that duplicate current Windows interface types');
  tb=fs.readFileSync(taskbar,'utf8');const extra=tb.slice(tb.indexOf('#define NSISCALL __stdcall'),tb.indexOf('ITaskbarList3*g_pTL'));
  if(!extra.includes('RegisterPluginCallback')) throw Error('Reviewed taskbar callback context changed');
  patch(taskbar,extra,'#include "api.h" // Exact source-qualified NSIS callback ABI.\n\n','Use the actual NSIS SDK extra_parameters and callback prototype instead of an opaque pointer');
  patch(taskbar,'NSISPluginCallback(/*UINT Event*/)','NSISPluginCallback(enum NSPIM Event)','Declare the accurate callback event parameter and cdecl integer return type');
  fs.writeFileSync(path.join(source,'MODIFICATIONS.json'),JSON.stringify(patches,null,2));
  const bins=path.join(work,'bin');fs.mkdirSync(bins);
  const base=['-target','x86-windows-gnu','-shared','-DUNICODE','-D_UNICODE','-Os','-s','-I',sdk,'-I',path.join(source,'original')];
  const recipes={
    moreinfo:['cc',...base,path.join(dirs.moreinfo,'moreinfo.c'),'-lversion'],
    newtextreplace:['cc',...base,path.join(dirs.newtextreplace,'textreplace.c')],
    registry:['cc',...base,path.join(dirs.registry,'registry.c'),'-ladvapi32'],
    newadvsplash:['c++',...base,path.join(dirs.newadvsplash,'splash.cpp'),'-lole32','-lwindowscodecs','-luser32','-lgdi32','-luuid'],
    uac:['c++',...base,...['uac.cpp','RunAs.cpp','util.cpp'].map(n=>path.join(dirs.uac,n)),path.join(dirs.uac,'uac.res'),'-lole32','-luser32','-ladvapi32','-lshell32','-lcomctl32','-luuid'],
    execdos:['cc',...base,path.join(dirs.execdos,'execDos.c'),path.join(sdk,'pluginapi.c'),'-I',path.join(dirs.execdos,'nsis_unicode'),'-luser32','-lcomctl32'],
    // w7tbp never reads NSIS strings; its documented HWND-only ABI is character-agnostic.
    w7tbp:['c++',...base.filter(x=>x!=='-DUNICODE'&&x!=='-D_UNICODE'),taskbar,'-lole32','-luser32','-luuid']
  };
  run('plugin-uac-resources',tools.zig,['rc','--','resource.rc','uac.res'],dirs.uac);
  for(const plugin of manifest.plugins) run('plugin-build-'+plugin.id,tools.zig,[...recipes[plugin.id],'-o',path.join(bins,DLLS[plugin.id])],work);
  const original=path.join(source,'original');const exeFlags=['-target','x86-windows-gnu','-DUNICODE','-D_UNICODE','-Os','-I',sdk,'-I',original];
  run('plugin-version-fixture-resources',tools.zig,['rc','--','version-fixture.rc','fixture.res'],original);
  const fixture=path.join(work,'version-fixture.exe');
  run('plugin-version-fixture-build',tools.zig,['cc',...exeFlags,path.join(original,'version-fixture.c'),path.join(original,'fixture.res'),'-o',fixture],work);
  const harness=path.join(work,'plugin-harness.exe');
  run('plugin-harness-build',tools.zig,['cc',...exeFlags,'-municode',path.join(original,'harness.c'),'-ladvapi32','-lole32','-lwindowscodecs','-luser32','-lgdi32','-luuid','-o',harness],work);
  const hostHarness=path.join(work,'original-host-harness.exe');
  run('plugin-original-host-harness-build',tools.zig,['cc',...exeFlags,'-municode',path.join(original,'host_harness.c'),'-ladvapi32','-lole32','-lwindowscodecs','-luser32','-lgdi32','-luuid','-o',hostHarness],work);
  const bounds=path.join(work,'moreinfo-bounds.exe');
  run('plugin-moreinfo-bounds-build',tools.zig,['cc',...exeFlags,path.join(original,'moreinfo-bounds.c'),'-lversion','-o',bounds],work);
  if(!run('plugin-moreinfo-bounds',bounds,[],work).includes('MOREINFO_BOUNDS_OK cases=4'))throw Error('MoreInfo bounds regression absent');
  const atomic=path.join(work,'textreplace-failures.exe');
  run('plugin-text-atomic-build',tools.zig,['cc',...exeFlags,'-municode',path.join(original,'textreplace-failures.c'),'-o',atomic],work);
  if(!run('plugin-text-atomic',atomic,[path.join(work,'atomic-fixtures')],work).includes('TEXT_ATOMIC_FAILURE_OK cases=3'))throw Error('Text atomic-failure regression absent');
  const codepages=path.join(work,'textreplace-codepages.exe');
  run('plugin-text-codepages-build',tools.zig,['cc',...exeFlags,path.join(original,'textreplace-codepages.c'),'-o',codepages],work);
  if(!run('plugin-text-codepages',codepages,[],work).includes('TEXT_CODEPAGES_OK cases=9'))throw Error('Actual codepage conversion regressions absent');
  const files=manifest.plugins.map(p=>({id:p.id,name:DLLS[p.id],sha256:hash(fs.readFileSync(path.join(bins,DLLS[p.id])))}));
  const sourceFiles=[];
  function collect(directory,relative=''){
    for(const item of fs.readdirSync(directory,{withFileTypes:true})){
      const name=relative?relative+'/'+item.name:item.name;const file=path.join(directory,item.name);
      if(item.isSymbolicLink()||!item.isFile()&&!item.isDirectory())throw Error('Nonregular plugin source');
      if(item.isDirectory()){collect(file,name);continue;}
      const bytes=fs.readFileSync(file);if(bytes.length>16*1024*1024||sourceFiles.length>=4096)throw Error('Plugin source budget exceeded');
      sourceFiles.push({path:name,sizeBytes:bytes.length,sha256:hash(bytes)});
    }
  }
  collect(source);
  return {manifest,work,source,bins,patches,files,sourceFiles,harness,fixture,hostHarness};
}

export function verifyPackedPlugins(build,packedInstaller,packedLauncher,run) {
  const selected=path.join(build.work,'packed-consumer-dlls');fs.mkdirSync(selected);
  const seen=new Set(),locations=[];
  for(const root of [packedInstaller,packedLauncher]){
    const directory=path.join(root,'$PLUGINSDIR');
    if(!fs.existsSync(directory))throw Error('Actual NSIS plugin payload is absent');
    for(const item of fs.readdirSync(directory,{withFileTypes:true})){
      if(!item.isFile()||!item.name.toLowerCase().endsWith('.dll'))continue;
      const expected=build.files.find(p=>p.name.toLowerCase()===item.name.toLowerCase());
      if(!expected){if(!['system.dll','nsexec.dll','nsdialogs.dll'].includes(item.name.toLowerCase()))throw Error('Unreviewed embedded plugin: '+item.name);continue;}
      const file=path.join(directory,item.name);if(hash(fs.readFileSync(file))!==expected.sha256)throw Error('Packed plugin differs from actual source build: '+item.name);
      locations.push({id:expected.id,container:root===packedInstaller?'installer':'launcher',sha256:expected.sha256});
      if(!seen.has(expected.id)){fs.copyFileSync(file,path.join(selected,expected.name));seen.add(expected.id);}
    }
  }
  if(seen.size!==build.files.length)throw Error('Not all seven source-built plugins were found in the actual packed artifact');
  const stdout=run('plugin-packed-independent-consumer',build.harness,[selected,build.fixture,path.join(build.work,'packed-fixtures')],build.work);
  const match=/PLUGIN_HARNESS_OK assertions=(\d+) failures=0 registryLive=(\d) splashLive=(\d) legacyParity=0/.exec(stdout);
  if(!match)throw Error('Actual independent packed-plugin assertions absent');
  const receipt={schemaVersion:1,valid:true,target:'Windows x86 Unicode PAL 2.2.9 and Installer 3.9.24 selected API contract',plugins:build.files,sourceFiles:build.sourceFiles,patches:build.patches,embeddedPlugins:locations,independentAssertions:Number(match[1]),registryLive:match[2]==='1',splashLive:match[3]==='1',elevation:'NotRun',installerExecution:'NotRun',limitations:['Core NSIS plugins retain source/provenance; their rebuild is not claimed.','Registry live proof is separate if the AppContainer denies access.','Original replacements implement the PAL-consumed surface, not every historical plugin API.']};
  const receiptPath=path.join(build.work,'verification.json');fs.writeFileSync(receiptPath,JSON.stringify(receipt,null,2));return receiptPath;
}

export function installPortablePlugins(build,pal,installer) {
  for(const item of build.files) {
    const destinations = item.id==='w7tbp' ? [path.join(installer,'App/nsis/Plugins/x86-unicode',item.name)] : [path.join(pal,'App/NSIS/Plugins',item.name)];
    if(item.id==='uac'||item.id==='newtextreplace') destinations.push(path.join(pal,'Other/Source/Plugins',item.name));
    if(item.id==='moreinfo') destinations.push(path.join(installer,'App/nsis/Plugins/x86-unicode',item.name));
    for(const dest of destinations){fs.mkdirSync(path.dirname(dest),{recursive:true});fs.copyFileSync(path.join(build.bins,item.name),dest);}
  }
  fs.copyFileSync(path.join(build.manifest.plugins.find(p=>p.id==='uac').sourceRoot,'UAC.nsh'),path.join(pal,'Other/Source/UAC.nsh'));
  for(const name of ['Registry.nsh','NewTextReplace.nsh']) {
    fs.copyFileSync(path.join(build.source,'original',name),path.join(pal,'Other/Source',name));
    fs.copyFileSync(path.join(build.source,'original',name),path.join(pal,'App/NSIS/Include',name));
  }
}
