"""Exercise the same operator as a filename click in the 3D sidebar."""
from pathlib import Path
import os
import bpy
import sys

repo=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(repo))
import silkroad_pk2_bridge as addon

addon.register()
props=bpy.context.scene.silkroad_editor
props.client=os.environ.get('SILKROAD_TEST_CLIENT', 'TRSRO')
window=bpy.context.window
area=next(a for a in window.screen.areas if a.type=='VIEW_3D')


def open_archive(file):
    props.archive=str(Path(file).resolve())
    addon._start_archive_load(props)
    if addon._load_job:
        addon._load_job['thread'].join(300)
        addon._poll_archive_load()
    assert props.scan_state=='READY',props.message


def click(query):
    area.type='VIEW_3D'
    region=next(r for r in area.regions if r.type=='UI')
    with bpy.context.temp_override(window=window,area=area,region=region):
        props.search_query=query
        assert bpy.ops.silkroad_editor.search()=={'FINISHED'}
        i=next(i for i,r in enumerate(props.entries) if r.name.lower()==query)
        path=props.entries[i].path
        assert bpy.ops.silkroad_editor.open_entry(entry_index=i,entry_path=path)=={'FINISHED'},props.message
        assert addon._selected(props).path==path
    print('ROW_OPEN',path,area.type,flush=True)


try:
    textures,*model_archives=sys.argv[sys.argv.index('--')+1:]
    open_archive(textures)
    click('arabia_abshad.ddj')
    assert area.type=='IMAGE_EDITOR' and area.spaces.active.image.has_data
    print('TEXTURE_SIZE',area.spaces.active.image.size[:],flush=True)
    click('arabia_abshad.bmt')
    assert area.type=='TEXT_EDITOR' and 'texture' in area.spaces.active.text.as_string()
    if addon._session.search('arabia_abshad.bsr'):
        count=len(bpy.data.objects)
        click('arabia_abshad.bsr')
        assert len(bpy.data.objects)>count
    if model_archives:
        open_archive(model_archives[0])
    before={o.as_pointer() for o in bpy.data.objects}
    click('archer.bsr' if model_archives else 'arabia_abshad.bsr')
    assert area.type=='VIEW_3D' and any(o.type=='ARMATURE' for o in bpy.data.objects)
    rig=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o.as_pointer() not in before)
    bpy.context.view_layer.objects.active=rig
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    rig.select_set(True)
    action_count=len(bpy.data.actions)
    click('baroi_stand01.ban' if model_archives else 'arabia_abshad_stand01.ban')
    assert len(bpy.data.actions)==action_count+1
finally:
    addon.unregister()
