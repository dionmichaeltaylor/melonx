# MoltenVK patches

`git apply`-format patches for MoltenVK, applied in name order by
`.github/workflows/moltenvk.yml` before it builds libMoltenVK.dylib for iOS.

The pinned MeloNX source bundles stock MoltenVK 1.4.0, so `v1.4.0` with no patches is the
baseline. Each patch should keep stock behaviour unless an `MVK_CONFIG_*` setting turns it on.
