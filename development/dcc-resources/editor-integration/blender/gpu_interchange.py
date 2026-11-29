"""Original MIT: Blender5.3 selected CUDA and original glTF roundtrip gate.
Installed RNA/builtinCycles/io_scene_gltf2 are checked because online docs returned402.
"""
import bpy, sys, json, math, hashlib, importlib.util, struct, os
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:];root=Path(args[0]);repo=Path(args[1]);reload='--reload' in args
report={'valid':False,'nonce':os.environ['DEVTOOLS_GPU_NONCE'],'checks':[],'engine':bpy.app.version_string,'onlineAccess':bpy.app.online_access}
def check(ok,label):
    if not ok: raise RuntimeError(label)
    report['checks'].append(label)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mesh_summary(scene):
    objects=[o for o in scene.objects if o.type=='MESH'];check(len(objects)==1,'one owned imported mesh')
    obj=objects[0];obj.data.calc_loop_triangles()
    points=[obj.matrix_world@v.co for v in obj.data.vertices]
    check(all(math.isfinite(c) for v in points for c in v),'finite imported positions')
    colors=[]
    for mat in obj.data.materials:
        if mat and mat.use_nodes:
            principled=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            colors.append(list(principled.inputs['Base Color'].default_value))
    check(len(colors)==1,'one original PBR material')
    return {'bounds':[[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]],'triangles':len(obj.data.loop_triangles),'colors':colors}
def import_owned(filepath):
    scene=bpy.data.scenes.new('OwnedInterchange');bpy.context.window.scene=scene
    check(hasattr(bpy.ops.import_scene,'gltf'),'builtin glTF importer available')
    bpy.ops.import_scene.gltf(filepath=str(filepath))
    return scene
try:
    check(not bpy.app.online_access,'Blender offline mode')
    if reload:
        before=json.loads((root/'interchange.json').read_text())
        scene=import_owned(root/'cube.glb');after=mesh_summary(scene)
        check(after['triangles']==before['triangles']==12,'GLB triangle count preserved')
        check(all(abs(a-b)<=1e-5 for va,vb in zip(before['bounds'],after['bounds']) for a,b in zip(va,vb)),'GLB world bounds preserved within 1e-5')
        check(all(abs(a-b)<=1e-5 for va,vb in zip(before['colors'],after['colors']) for a,b in zip(va,vb)),'GLB PBR base color preserved')
        report.update(valid=True,interchange=after,glbSha256=digest(root/'cube.glb'))
        (root/'reload.json').write_text(json.dumps(report,indent=2));sys.exit(0)
    template=repo/'development/dcc-resources/original/blender/scene_template.py'
    spec=importlib.util.spec_from_file_location('owned_scene_template',template);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    scene=module.build_scene(bpy);bpy.context.window.scene=scene
    asset=repo/'development/starter-assets/assets/models/unit-cube.gltf';bpy.ops.import_scene.gltf(filepath=str(asset));before=mesh_summary(scene)
    check(before['triangles']==12 and all(abs(abs(v)-.5)<1e-5 for row in before['bounds'] for v in row),'original unit cube shape imported')
    report['assetSha256']=digest(asset);report['sceneTemplateSha256']=digest(template)
    bpy.ops.object.select_all(action='DESELECT');meshes=[o for o in scene.objects if o.type=='MESH'];meshes[0].select_set(True);bpy.context.view_layer.objects.active=meshes[0]
    bpy.ops.export_scene.gltf(filepath=str(root/'cube.glb'),export_format='GLB',use_selection=True,use_active_scene=True)
    data=(root/'cube.glb').read_bytes();check(len(data)<1024*1024 and data[:4]==b'glTF','bounded GLB exported')
    length,kind=struct.unpack_from('<II',data,12);metadata=json.loads(data[20:20+length].decode())
    check(kind==0x4e4f534a and all('uri' not in item for item in metadata.get('buffers',[])+metadata.get('images',[])),'GLB has no external dependencies')
    (root/'interchange.json').write_text(json.dumps(before,indent=2))
    prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='CUDA';prefs.refresh_devices()
    devices=[]
    for device in prefs.devices:
        device.use=device.type=='CUDA' and 'RTX 5050' in device.name
        devices.append({'name':device.name,'type':device.type,'enabled':bool(device.use)})
    check(sum(d['enabled'] for d in devices)==1 and any(d['enabled'] and d['type']=='CUDA' for d in devices),'only selected RTX5050 CUDA enabled; CPU disabled')
    scene.render.engine='CYCLES';scene.cycles.device='GPU';scene.cycles.samples=4;scene.render.resolution_x=32;scene.render.resolution_y=32;scene.render.resolution_percentage=100
    world=bpy.data.worlds.new('OwnedWorld');world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.03,.03,.03,1);scene.world=world
    light_data=bpy.data.lights.new('OwnedLight','AREA');light_data.energy=800;light=bpy.data.objects.new('OwnedLight',light_data);scene.collection.objects.link(light);light.location=(2,-2,4)
    camera_data=bpy.data.cameras.new('OwnedCamera');camera=bpy.data.objects.new('OwnedCamera',camera_data);scene.collection.objects.link(camera);camera.location=(2.4,-3.2,2);camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler();scene.camera=camera
    scene.render.filepath=str(root/'cuda.png');bpy.ops.render.render(write_still=True)
    image=bpy.data.images.load(str(root/'cuda.png'),check_existing=False);pixels=list(image.pixels);check(tuple(image.size)==(32,32),'CUDA rendered 32x32 image');check(all(math.isfinite(v) for v in pixels),'CUDA finite pixels')
    luminance=[sum(pixels[i:i+3]) for i in range(0,len(pixels),4)];check(max(luminance)-min(luminance)>.1,'CUDA spatial image variation')
    check(sum(1 for i in range(0,len(pixels),4) if pixels[i+2]>pixels[i]*1.2 and pixels[i+2]>.1)>10,'original blue material foreground rendered')
    report.update(valid=True,devices=devices,sceneDevice=scene.cycles.device,backend=prefs.compute_device_type,renderSha256=digest(root/'cuda.png'),glbSha256=digest(root/'cube.glb'),interchange=before)
    (root/'result.json').write_text(json.dumps(report,indent=2))
except Exception as error:
    report['error']=str(error);(root/('reload.json' if reload else 'result.json')).write_text(json.dumps(report,indent=2));raise
