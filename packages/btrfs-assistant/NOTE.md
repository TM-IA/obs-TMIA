# btrfs-assistant

GUI management tool for Btrfs filesystems, with Snapper and Btrfs Maintenance front-ends. Subpackage: `btrfs-assistant-lang` (translations).

| Item | Value |
|---|---|
| Upstream | https://gitlab.com/btrfs-assistant/btrfs-assistant |
| Version | 3.1.0 |
| License | GPL-3.0-or-later (declared in upstream `src/btrfs-assistant.metainfo.xml`) |
| Method | built from the upstream tag archive |
| Build dependencies | `cmake`, `gcc`, `gcc-c++`, `libbtrfs-devel`, `libbtrfsutil-devel`, Qt 6 Core, Widgets and LinguistTools; for `%check`: `dbus-1-daemon`, Qt 6 Test, `selinux-policy-targeted`, `selinux-tools`, `setools-console` (all from Factory) |

Upstream publishes tags only, with no release artifacts, so the package is built from source.

## Sources

| File | sha256 |
|---|---|
| `btrfs-assistant-3.1.0.tar.gz` (tag archive) | `8723febbebe3910b439ab70ac534ea0bec76f889880f3bd3a03b676354e2ecc9` |

OBS reads this package from git and downloads the archive from upstream, checking the sha256 in the spec.

## Packaging notes

- The spec uses the file layout and the upgrade rule of upstream `docs/packaging.md`: the GUI runs as the user and privileged operations go through `btrfs-assistant-helper`, a root daemon started on demand by the system bus.
- The helper is installed in `/usr/libexec/btrfs-assistant/` (`-DBTRFS_ASSISTANT_HELPER_LIBEXEC=ON`), where it gets the SELinux label `bin_t`. In `/usr/lib` it is labelled `lib_t` and runs as `init_t`, which cannot read the Snapper `info.xml` files, so the Browse/Restore list stays empty.
- `%check` runs the upstream unit tests and `check-selinux-policy.sh`, which queries the openSUSE targeted policy: it fails if the helper, at its installed path, could not read the Snapper metadata. A policy change can therefore break the build. The upstream integration tests need root in a VM and are not run.
- `btrfs-assistant-refuse-snapper-target.patch` makes Restore refuse a target that is itself a Snapper snapshot, as the root in the default openSUSE Btrfs layout, and point to `snapper rollback`. Without it, on a system that boots through `sdbootutil`, the restored copy starts, but the default subvolume stays on the replaced system and the boot entries are not updated. Restoring other subvolumes, such as `@/home`, and single files is not affected. The 4.0 development branch offers Snapper's rollback in the GUI. Before dropping the patch, check that its own replacement of the root also updates the boot entries.
- Package scripts never restart the helper on upgrade (`%service_del_postun_without_restart`): it may be in the middle of a restore, and it exits by itself when idle.
- The polkit actions `org.btrfsassistant.view` and `org.btrfsassistant.manage` are `auth_admin` for the active session and denied otherwise. rpmlint reports them (`polkit-untracked-privilege`) and the D-Bus files (`dbus-file-unauthorized`) because they are not in the openSUSE security whitelist; this does not block the build.
- Upstream notes that the system bus must reload its configuration after the first install: if the GUI reports the helper as unavailable, run `sudo systemctl reload dbus`.

## Updating to a new version

1. Check the new tag at https://gitlab.com/btrfs-assistant/btrfs-assistant/-/tags and read `changelog` and `docs/packaging.md` for packaging changes.
2. Download and hash:
   ```
   mkdir -p /tmp/upstream && cd /tmp/upstream
   curl -fLO https://gitlab.com/btrfs-assistant/btrfs-assistant/-/archive/<ver>/btrfs-assistant-<ver>.tar.gz
   sha256sum btrfs-assistant-<ver>.tar.gz
   ```
3. Replace the archive, which git ignores and the local build needs:
   ```
   cd packages/btrfs-assistant
   rm btrfs-assistant-<old>.tar.gz
   cp /tmp/upstream/btrfs-assistant-<ver>.tar.gz .
   ```
4. In `btrfs-assistant.spec`, set `Version:` to the new version and update the sha256 in the `#!RemoteAsset` line.
5. `osc vc`, with an entry that lists the upstream changes of the new version, taken from `changelog`:
   ```
   - Update to version <ver>:
     * <upstream change>
     * <upstream change>
   ```
6. Build locally: `osc build openSUSE_Tumbleweed x86_64 btrfs-assistant.spec`.
7. Update the version and the sha256 in this file and in `inventory.csv` (also the verification date), commit to git and push.
8. `osc service remoterun home:TMIA:repo btrfs-assistant`, then `osc results home:TMIA:repo btrfs-assistant`.
