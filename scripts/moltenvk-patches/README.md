# MoltenVK patches

`git apply`-format patches for MoltenVK, applied in name order by
`.github/workflows/moltenvk.yml` before it builds libMoltenVK.dylib for iOS.

The pinned MeloNX source bundles stock MoltenVK 1.4.0. This branch builds `v1.4.2` (the
workflow's default ref), so the patches are written against v1.4.2. The old
0001-accept-host-allocation-buffers patch was dropped: v1.4.2 accepts host-allocation buffers itself
(MVKBuffer::initExternalMemory checks the physical device's external buffer properties). Each patch should keep stock behaviour unless an `MVK_CONFIG_*` setting turns it on.
