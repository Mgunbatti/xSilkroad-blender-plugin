# User guide

## Installation

Download [the 3.0.0 extension ZIP](releases/Silkroad_PK2_Editor_v3_0_0.zip). In Blender, open **Edit → Preferences → Get Extensions → Install from Disk**, select the ZIP and enable the extension. Disable an older installation first to avoid duplicate registrations.

Press **N** in the 3D Viewport and open the **Silkroad** tab. If needed, choose **Install PK2 Engine**. Engine installation requires an internet connection. The interface supports English and Turkish.

## Opening archives

Select `Data.pk2` and wait for the scan to finish. Related files are resolved from `Map.pk2`, `Media.pk2` and `Particles.pk2` in the same directory. Map textures require `Map.pk2`.

Browse folders or search by file name. Click a BSR, BMS, BSK, BAN, NVM or DOF entry to import it. You can also select a row and use the selected-model import button.

## Models and animations

Choose a **BSR** file for a textured model or character. Referenced meshes, materials, textures and skeletons are extracted together. Enable animation extraction to include referenced animations.

**BMS** loads mesh geometry; **BSK** loads a skeleton. Before importing a standalone **BAN**, select a compatible rig. Animation bone names must match the skeleton.

## Maps and dungeons

**NVM** imports terrain. Enable map-object extraction to include referenced trees, rocks and other navigation objects. **DOF** imports dungeon blocks; the same setting includes additional dungeon objects. Large dungeons may take several minutes.

## Saving and exporting

Save the scene as `.blend`, or export **FBX + PNG**. Select the mesh and its skeleton. By default, **All clips (separate FBXs)** writes the model to the chosen filename and each attached Action/NLA clip to `<model>_animations/`, with `Animations.json`. Muted imported clips are included; unrelated actions are excluded. Enable **Include animations** when importing the BSR first. **Active clip only** retains the previous single-animation export. Keep the generated texture directory beside the model FBX. Export destinations may be on any writable drive; the PK2 and Blender file do not need to be on that drive.

BMS files can be written back to PK2. The archive is backed up before writing, and the stored file is verified. Write-back is not supported for the other five formats.

## Client profiles and dependency inspection

Choose vSRO or iSRO before opening the archive. The profiles store the path and key separately in the current Blender scene. Switching back reopens the previous archive. The selected archive takes precedence when the same entry occurs in several archives. Numbered siblings such as Data_2.pk2 and Data10.pk2 are searched in numeric order within each family.

Choose a format beside the search box to browse up to 250 matches without entering text. With all formats selected, enter at least two characters. To inspect a resource before import, select its row and choose **Check dependencies**. Read the **Silkroad dependency check** text block for resolved paths, source archives and optional-file warnings. The animation and map-object switches determine which dependencies are inspected.

Both profiles use the same supported archive and resource formats. A real iSRO build still needs validation.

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

