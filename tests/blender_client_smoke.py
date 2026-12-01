"""blender -b --factory-startup --python-exit-code 1 -P tests/blender_client_smoke.py -- VSRO /path/to/Data.pk2"""
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import silkroad_pk2_bridge as addon

client, archive = sys.argv[sys.argv.index('--') + 1:]
addon.register()
props = bpy.context.scene.silkroad_editor


def wait_for_scan():
    deadline = time.monotonic() + 240
    while addon._load_job and not addon._load_job['done']:
        if time.monotonic() >= deadline:
            raise TimeoutError('PK2 scan timed out')
        time.sleep(0.1)
    addon._poll_archive_load()
    assert props.scan_state == 'READY', props.message


try:
    props.client = client
    assert bpy.ops.silkroad_editor.open_archive(filepath=archive) == {'FINISHED'}
    wait_for_scan()
    props.search_format = 'BSR'
    props.search_query = 'res/mob/'
    assert bpy.ops.silkroad_editor.search() == {'FINISHED'}
    assert props.entries and all(row.path.lower().endswith('.bsr') for row in props.entries)
    props.load_animations = True
    before = len(bpy.data.objects)
    assert bpy.ops.silkroad_editor.inspect_asset() == {'FINISHED'}, props.message
    assert len(bpy.data.objects) == before
    report = bpy.data.texts['Silkroad dependency check'].as_string()
    assert props.entries[0].path in report and '.bms' in report.lower()
    assert bpy.ops.silkroad_editor.import_selected() == {'FINISHED'}, props.message
    assert any(obj.type == 'ARMATURE' for obj in bpy.data.objects) and bpy.data.actions
    print('CLIENT_SMOKE', props.entries[0].path, len(bpy.data.objects) - before, 'objects,',
          len(bpy.data.actions), 'actions,', len(report.splitlines()) - 2, 'dependency rows')
    props.client = 'ISRO' if client == 'VSRO' else 'VSRO'
    assert not props.archive and not props.entries and addon._session is None
    props.key = 'alternate'
    props.client = client
    wait_for_scan()
    assert Path(props.archive) == Path(archive) and props.key == '169841'
finally:
    addon.unregister()
