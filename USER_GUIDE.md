# User guide

## Installation

Use the supplied 3.2.1 extension ZIP. In Blender, open **Edit → Preferences → Get Extensions → Install from Disk**, select the ZIP and enable the extension. Disable an older installation first to avoid duplicate registrations.

Press **N** in the 3D Viewport and open the **Silkroad** tab. If needed, choose **Install PK2 Engine**. Engine installation requires an internet connection. The interface supports English and Turkish.

## Opening archives

Select `Data.pk2` and wait for the scan to finish. Related files are resolved from `Map.pk2`, `Media.pk2` and `Particles.pk2` in the same directory. Map textures require `Map.pk2`.

Click the filename to open it. Models import into the 3D Viewport, BAN clips load on the selected armature, textures open in the Image Editor and materials open in the Text Editor. Use Shift + F5 to return to the 3D Viewport.

## Models and animations

Choose a **BSR** file for a textured model or character. Referenced meshes, materials, textures and skeletons are extracted together. Enable animation extraction to include referenced animations.

**BMS** loads mesh geometry; **BSK** loads a skeleton. Before importing a standalone **BAN**, select a compatible rig. Animation bone names must match the skeleton.

## Maps and dungeons

**NVM** imports terrain. Enable map-object extraction to include referenced trees, rocks and other navigation objects. **DOF** imports dungeon blocks; the same setting includes additional dungeon objects. Large dungeons may take several minutes.

## Saving and exporting

Save the scene as `.blend`, or export **FBX + PNG**. Select the mesh and its skeleton. By default, **All clips (separate FBXs)** writes the model to the chosen filename and each attached Action/NLA clip to `<model>_animations/`, with `Animations.json`. Muted imported clips are included; unrelated actions are excluded. Enable **Include animations** when importing the BSR first. **Active clip only** retains the previous single-animation export. Keep the generated texture directory beside the model FBX. Export destinations may be on any writable drive; the PK2 and Blender file do not need to be on that drive.

Select an entry and choose **Edit native file**. Select the character's armature before opening a BAN for timeline editing. **Export edited game file** writes a loose game file. **Write edited file to PK2** verifies the replacement and creates a backup. The Text and Image Editors also have a **Silkroad** sidebar.

| File | Editable content |
|---|---|
| BMS | Mesh geometry and UVs. Use **Save Selected Mesh to PK2** for the active source mesh. |
| BAN | Bone location and quaternion keys in the Action Editor. The field editor also exposes duration, FPS, loop and track records. |
| BSK | Rest pose in Edit Mode, parent and bind records. Keep the existing names and hierarchy in the scene editor. |
| BSR / BMT | Model references, bounds, material colors, power and texture paths in the Text Editor. |
| NVM | Original 97 × 97 grid heights, tile_id face attribute and existing placement controls. |
| DOF | Move and rotate existing block and object controls, scale objects or edit fields. String edits keep their original encoded length. |
| DDJ / DDS | Paint 2D DXT1, DXT3 and DXT5 textures in the Image Editor. Save retains the dimensions, compression family and mip count. |
| Text and tables | Edit TXT, INI, CSV, XML, LUA, JSON and CFG in the Text Editor. |
| Other entries | Edit raw hexadecimal bytes for unknown formats up to 2 MiB. |

**Advanced → Edit native fields** opens supported structured records directly. Reference and placement edits use the existing record counts. Terrain edits preserve the navigation graph. Rebuilding navigation and adding new dungeon blocks require separate tools.

## Client profiles and dependency inspection

Choose TRSRO, iSRO or vSRO before opening the archive. The profiles store the path and key separately in the current Blender scene. Switching back reopens the previous archive. The selected archive takes precedence when the same entry occurs in several archives. Numbered siblings such as Data_2.pk2 and Data10.pk2 are searched in numeric order within each family.

Choose a format beside the search box to browse up to 250 matches without entering text. With all formats selected, enter at least two characters. To inspect a resource before import, select its row and choose **Check dependencies**. Read the **Silkroad dependency check** text block for resolved paths, source archives and optional-file warnings. The animation and map-object switches determine which dependencies are inspected.

The profiles use the same supported archive and resource formats. On Windows the first file dialog suggests Silkroad/Data.pk2 for iSRO and SilkroadTR/Data.pk2 for TRSRO when present. See TEST_REPORT.md for the tested client resources.

## Error logs

Check the panel status after an operation. Blender's Text Editor contains per-format logs such as `Silkroad import .NVM`. `Silkroad dependency log` lists missing dependencies, and `Silkroad PK2 errors` records archive and import failures.

Missing optional textures or skeletons are recorded while available geometry can remain in the scene. Missing required meshes stop the import. A failed import may leave partial objects.

## Running tests

```text
python -m unittest discover -s tests -v
python -m pip install pk2api==1.5.0 --target engine
python tests/scan_assets.py "GAME_DIRECTORY"
blender --background --factory-startup --python tests/blender_failure_checks.py
blender --background --factory-startup --python tests/blender_e2e.py -- "GAME_DIRECTORY"
blender --background --factory-startup --python tests/blender_bms_winding.py -- "SOURCE_BMS" "OUTPUT_DIRECTORY"
```

