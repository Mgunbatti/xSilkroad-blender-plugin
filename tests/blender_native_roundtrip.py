"""Read a client PK2, then exercise edits only on a new small writable fixture.

blender -b -P tests/blender_native_roundtrip.py -- /path/to/sample.pk2 output_folder
The input should include the eight extensions and a matching BSK/BAN pair.
"""
from pathlib import Path
import sys
import json
import shutil
import time
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import silkroad_pk2_bridge as addon
from silkroad_pk2_bridge import native_formats as fmt, native_editor as editor, native_texture as texture
addon._activate_engine()
from pk2api import Pk2Stream

src,out,*profiles=sys.argv[sys.argv.index('--')+1:]
out=Path(out)
out.mkdir(parents=True,exist_ok=True)
archive=out/'Roundtrip.pk2'
if archive.exists():
    raise FileExistsError(archive)
shutil.copyfile(src,archive)
addon.register()
props=bpy.context.scene.silkroad_editor
props.client=profiles[0] if profiles else 'VSRO'
props.archive=str(archive)


def ready():
    if addon._load_job:
        addon._load_job['thread'].join(timeout=30)
        addon._poll_archive_load()
    assert props.scan_state=='READY',props.message


def choose(path):
    props.entries.clear()
    row=props.entries.add()
    row.name=Path(path).name
    row.path=path
    props.selected_index=0


try:
    addon._start_archive_load(props)
    ready()
    stream=addon._session.streams[archive.resolve()]
    paths={}
    for entry in stream.iter_files():
        path=entry.get_full_path().replace('\\','/').lower()
        ext=Path(path).suffix
        if ext in fmt.EDITABLE or ext == '.bin':
            if ext=='.nvm' and entry.size<112000:
                continue
            paths.setdefault(ext,path)
    for ext in ('.bsk','.ban','.bsr','.bmt','.nvm','.dof','.ddj','.txt','.bin'):
        path=paths[ext]
        original=addon._session.get(path)[0]
        choose(path)
        assert bpy.ops.silkroad_editor.edit_native(hex_mode=ext=='.bin')=={'FINISHED'}
        doc=props.native_document
        initial=editor.output_bytes(doc)
        assert initial==original, (ext,'no-op',len(initial),len(original),
                                   next((i for i,(a,b) in enumerate(zip(initial,original)) if a!=b),None))
        if ext=='.bsk':
            rig=doc['rig']
            bpy.ops.object.mode_set(mode='EDIT')
            bone=rig.data.edit_bones[0]
            bone.translate(Vector((0.25,0,0)))
            bpy.ops.object.mode_set(mode='OBJECT')
        elif ext=='.ban':
            from bpy_extras import anim_utils
            action=doc['action']
            curve=anim_utils.action_get_channelbag_for_slot(action,action.slots[0]).fcurves[0]
            curve.keyframe_points[0].co.y+=0.5
            curve.update()
        elif ext in ('.bsr','.bmt'):
            data=json.loads(doc.as_string())
            key='name' if ext=='.bsr' else 'material[0].power'
            data[key]=data[key]+'_edited' if ext=='.bsr' else 2.5
            doc.clear()
            doc.write(json.dumps(data))
        elif ext=='.nvm':
            doc['terrain'].data.vertices[8].co.z+=2
        elif ext=='.dof':
            doc['controls'].objects[0].location.x+=1
        elif ext=='.ddj':
            im=doc['image']
            im.pixels[0:4]=(1.,0.,0.,1.)
            im.update()
        elif ext=='.bin':
            doc.clear()
            doc.write('ab cd ef')
        elif ext=='.txt':
            doc.write('edited')
        dest=out/('edited'+ext)
        assert bpy.ops.silkroad_editor.export_native(filepath=str(dest))=={'FINISHED'}
        result=dest.read_bytes()
        assert result!=original,(ext,'edit did not change bytes')
        assert bpy.ops.silkroad_editor.write_native(approved=True)=={'FINISHED'}
        ready()
        assert addon._session.get(path)[0]==result
        backups=sorted(out.glob('Roundtrip.pk2.*.bak'),key=lambda p:p.stat().st_mtime_ns)
        with Pk2Stream(str(backups[-1]),'169841',read_only=True) as bak:
            assert bak.get_file(path).get_content()==original
        if ext=='.ddj':
            assert texture.image_bytes(result).shape==texture.image_bytes(original).shape
        elif ext=='.bin':
            assert result==bytes.fromhex('ab cd ef')
        else:
            fmt.editable_text(ext,result)
        print('NATIVE_PASS',ext,path,len(result),flush=True)
    # Existing mesh workflow on the same disposable archive.
    path = paths['.bms']
    choose(path)
    assert bpy.ops.silkroad_editor.edit_native()=={'FINISHED'}
    mesh = next(o for o in bpy.context.scene.objects if o.get('silkroad_pk2_entry')==path)
    bpy.context.view_layer.objects.active=mesh
    mesh.data.vertices[0].co.z+=0.375
    old=addon._session.get(path)[0]
    assert bpy.ops.silkroad_editor.save_bms_to_pk2(approved=True)=={'FINISHED'}
    ready()
    result=addon._session.get(path)[0]
    assert result!=old and result.startswith(b'JMXVBMS 0110')
    choose(path)
    assert bpy.ops.silkroad_editor.import_selected()=={'FINISHED'}
    print('NATIVE_PASS .bms',path,len(result),flush=True)
finally:
    addon.unregister()
