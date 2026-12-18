# MoltenVK patches

`git apply`-format patches for MoltenVK, applied in name order by
`.github/workflows/moltenvk.yml` before it builds libMoltenVK.dylib for iOS.

The pinned MeloNX source bundles stock MoltenVK 1.4.0. This branch builds MoltenVK main at
`5189f8de86ec365860f63bf1da736815cfaea5cd` (the workflow's default ref; 1.4.3 in development), so patches are written against that commit.

There are currently no patches:
- 0001-accept-host-allocation-buffers was dropped with v1.4.2, which accepts host-allocation buffers
  itself (MVKBuffer::initExternalMemory checks the physical device's external buffer properties).
- 0002-metal-shader-archive was dropped: it never recorded an archive hit, its 116 MB archive took
  longer to load than the shader cache, and on 1.4.2 iOS closed MeloNX while it loaded.

Each patch should keep stock behaviour unless an `MVK_CONFIG_*` setting turns it on.
