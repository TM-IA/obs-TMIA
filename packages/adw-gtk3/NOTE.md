# adw-gtk3

The libadwaita theme ported to GTK3. Subpackage: `adw-gtk3-dark` (same source).

| Item | Value |
|---|---|
| Upstream | https://github.com/lassekongo83/adw-gtk3 |
| Version | 6.5 |
| License | LGPL-2.1 (from the spec) |
| Method | prebuilt archive published by upstream, nothing compiled |
| Build dependencies | `fdupes` (from Factory) |

Building from source needs `dart-sass`, which is not in Factory: the upstream prebuilt archive avoids it. License and README come from the source tarball.

## Sources

| File | sha256 |
|---|---|
| `adw-gtk3v6.5.tar.xz` (prebuilt, from the release page) | `a81780fadfc432be0fc3d89c4ebb41aa28e4f032d42c36f9789c57dd10cfa41c` |
| `adw-gtk3-6.5.tar.gz` (source tarball, from the tag) | `fc9fc3b3e89d90d9a0e38bae05445ce9e65faf47acea3ac658e5f42566def473` |

The prebuilt archive contains `adw-gtk3/` and `adw-gtk3-dark/` at top level, with no license file or README.

OBS reads this package from git and downloads both archives from upstream, checking the sha256 in the spec.

## Updating to a new version

1. Check the new release at https://github.com/lassekongo83/adw-gtk3/releases and note the sha256 published for `adw-gtk3v<ver>.tar.xz`.
2. Download and verify:
   ```
   mkdir -p /tmp/upstream && cd /tmp/upstream
   curl -LO https://github.com/lassekongo83/adw-gtk3/releases/download/v<ver>/adw-gtk3v<ver>.tar.xz
   echo "<published_sha256>  adw-gtk3v<ver>.tar.xz" | sha256sum -c
   curl -L -o adw-gtk3-<ver>.tar.gz https://github.com/lassekongo83/adw-gtk3/archive/refs/tags/v<ver>.tar.gz
   tar tJf adw-gtk3v<ver>.tar.xz | cut -d/ -f1 | sort -u     # must still be adw-gtk3 and adw-gtk3-dark
   ```
3. Replace the archives, which git ignores and the local build needs:
   ```
   cd packages/adw-gtk3
   rm adw-gtk3v<old>.tar.xz adw-gtk3-<old>.tar.gz
   cp /tmp/upstream/adw-gtk3v<ver>.tar.xz /tmp/upstream/adw-gtk3-<ver>.tar.gz .
   ```
4. In `adw-gtk3.spec`, set `Version:` to the new version and update the sha256 in the two `#!RemoteAsset` lines, one for each source.
5. `osc vc`, with an entry that lists the upstream changes of the new version:
   ```
   - Update to version <ver>:
     * <upstream change>
   ```
   then build locally: `osc build openSUSE_Tumbleweed x86_64 adw-gtk3.spec`.
6. Update the version and the sha256 values in this file and in `inventory.csv` (also the verification date), commit to git and push.
7. `osc service remoterun home:TMIA:repo adw-gtk3`, then `osc results home:TMIA:repo adw-gtk3`.
