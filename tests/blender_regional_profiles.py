"""Run with blender -b --factory-startup --python-exit-code 1 -P tests/blender_regional_profiles.py."""
from pathlib import Path
import sys
import tempfile
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import silkroad_pk2_bridge as addon
addon.register()
assert addon._activate_engine()
from pk2api import Pk2Stream

def check_ready(props, name, archive, key):
    if addon._load_job:
        addon._load_job['thread'].join(30)
        addon._poll_archive_load()
    assert (props.client,props.archive,props.key)==(name,str(archive),key)
    assert addon._session.get('name.txt')[0]==name.encode()

try:
    with tempfile.TemporaryDirectory() as scratch:
        root=Path(scratch)
        archives={}
        for name,key in [('VSRO','vn-test'),('ISRO','int-test'),('TRSRO','tr-test')]:
            folder=root/name
            folder.mkdir()
            archive=folder/'Data.pk2'
            with Pk2Stream(str(archive),key) as pk2:
                pk2.add_file('name.txt',name.encode())
            archives[name]=(archive,key)
        props=bpy.context.scene.silkroad_editor
        # Populate the two fields used by pre-3.2 scenes.
        props.archive,props.key=str(archives['VSRO'][0]),archives['VSRO'][1]
        props.other_archive,props.other_key=str(archives['ISRO'][0]),archives['ISRO'][1]
        props.client='TRSRO'
        assert props.archive=='' and props.key=='169841'
        props.key=archives['TRSRO'][1]
        assert bpy.ops.silkroad_editor.open_archive(filepath=str(archives['TRSRO'][0]))=={'FINISHED'}
        for name in ('TRSRO','ISRO','VSRO','TRSRO'):
            props.client=name
            check_ready(props,name,*archives[name])
        blend=str(root/'profiles.blend')
        bpy.ops.wm.save_as_mainfile(filepath=blend)
        addon._close_session()
        bpy.ops.wm.open_mainfile(filepath=blend)
        props=bpy.context.scene.silkroad_editor
        assert props.client=='TRSRO'
        for name in ('VSRO','ISRO','TRSRO'):
            props.client=name
            check_ready(props,name,*archives[name])
        addon._close_session()
        print('REGIONAL_PROFILES_OK')
finally:
    addon.unregister()
