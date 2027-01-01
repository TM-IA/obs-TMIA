# oo7-pam

PAM module that passes the login password to `oo7-daemon`, so that the oo7 keyring is unlocked at login.

| Item | Value |
|---|---|
| Upstream | https://github.com/linux-credentials/oo7 (directories `pam` and `server`) |
| Version | 0.7.3 |
| License | MIT |
| Method | built from the upstream tag archive, with vendored Rust dependencies |
| Build dependencies | `cargo-packaging`, `rust` >= 1.95, `pam-devel`, `pkgconfig(openssl)` (from Factory) |
| Runtime dependency | `oo7-daemon`, same version (from Factory) |

## Why this package

oo7 is a Secret Service provider that replaces `gnome-keyring`. openSUSE Factory packages its daemon, portal and command line client, but in version 0.7.3 leaves out two files needed to unlock the keyring with the login password:

- `pam_oo7.so`, the PAM module;
- `oo7-daemon-login`, the helper started by the module (option `auto_start`) when the daemon is not running yet: it holds the password until the daemon collects it, for 120 seconds at most.

Without them the login password does not reach the daemon. This package adds only these two files; everything else comes from Factory. If Factory starts to ship them, this package is no longer needed.

## Sources

| File | sha256 |
|---|---|
| `oo7-0.7.3.tar.gz` (tag archive) | `d9b17f6e6d9b546d63c8df8d2179be9e69bcc87f0aba055556c9269944883403` |
| `vendor.tar.zst` (crates listed in the upstream `Cargo.lock`) | `c8126c93dac0b042ebfcb8255d8c796f2d3e67737525d42145c6eda2fc93ee82` |

OBS reads this package from git and downloads both archives, checking the sha256 in the spec: the first from upstream, `vendor.tar.zst` from the release `oo7-pam-<version>` of this repository. Without that file OBS cannot read the package again: the release must be kept while the spec uses it.

## Packaging notes

- `Requires: oo7-daemon = <version>`: module and daemon use a private protocol, which differs between 0.6.0 and 0.7.3. When Factory updates the daemon, the new version cannot be installed together with this package until this package is updated too.
- The path of the helper is compiled into the module through `OO7_DAEMON_LOGIN_PATH`.
- The helper belongs to the upstream `oo7-daemon` crate. If Factory adds it to its `oo7-daemon` package, the two packages conflict on that file and it must be removed here.
- `oo7-pam-no-token-length.patch` is the upstream commit `2e19767` ([pull request 728](https://github.com/linux-credentials/oo7/pull/728)), merged after 0.7.3: without it the module writes the length of the login password to the journal at every login.
- rpmlint reports `pam-file-unauthorized` for `pam_oo7.so`, because the module is not in the openSUSE security whitelist; this does not block the build.

## Enabling the module

See [`README.SUSE`](README.SUSE), which the package installs in `/usr/share/doc/packages/oo7-pam/`.

## Tested

| Environment | Result |
|---|---|
| Tumbleweed 20261222 in a virtual machine, SELinux enforcing, greetd 0.10.3 with a scripted greeter | unlock at login, password change with `passwd`, migration of a `gnome-keyring` login keyring, reboot |
| Tumbleweed on a laptop, greetd 0.10.3 with noctalia-greeter 1.7.3 | unlock at login with the password |
| Tumbleweed on a laptop, GDM 51.2 | unlock at login with the password |

Other login managers and greeters have not been tested.

## Notes

- GDM has a separate fingerprint login, `gdm-fingerprint`, which also leaves the keyring locked. The setting that controls it is `enable-fingerprint-authentication` in the `org.gnome.login-screen` schema; turning it off has not been tested here.
- To check the keyring, rely on the `Locked` property described in `README.SUSE`, not on the journal: `oo7-daemon` 0.7.3 logs `Successfully unlocked collections` even when the password is wrong ([issue 747](https://github.com/linux-credentials/oo7/issues/747)).
- The journal shows `Failed to lock memory pages (secrets may be swapped to disk)`. Unlocking is not affected. It matters only if the swap is on disk and not encrypted: encrypt it, or use only zram without a backing device.
- Flatpak apps without direct access to `org.freedesktop.secrets` can use the `Secret` portal instead. `oo7-portal` from Factory provides it, but declares `UseIn=gnome`: on a desktop whose `portals.conf` names no backend for it, the portal is missing. Umbriel is one: its file has `default=umbriel;gtk`, and neither offers `Secret`. To add it, create `~/.config/xdg-desktop-portal/umbriel-portals.conf` and log in again. The file replaces the one in `/usr/share/xdg-desktop-portal/`, so it repeats its lines:
  ```
  [preferred]
  default=umbriel;gtk
  org.freedesktop.impl.portal.FileChooser=luciole;gtk
  org.freedesktop.impl.portal.Secret=oo7-portal
  ```
  The missing portal was seen on Umbriel; the result of this file has not been tested yet. To check it:
  ```
  busctl --user get-property org.freedesktop.portal.Desktop /org/freedesktop/portal/desktop org.freedesktop.portal.Secret version
  ```

## Updating to a new version

1. Check the version of `oo7-daemon` in Factory (`osc cat openSUSE:Factory oo7 oo7.spec | grep ^Version`): this package follows it. Check also whether Factory now ships the module or the helper.
2. Download the tag archive and generate the vendor archive (needs `obs-service-cargo` and a Rust toolchain):
   ```
   mkdir -p /tmp/upstream && cd /tmp/upstream
   curl -fL -o oo7-<ver>.tar.gz https://github.com/linux-credentials/oo7/archive/refs/tags/<ver>.tar.gz
   /usr/lib/obs/service/cargo_vendor --src "$PWD/oo7-<ver>.tar.gz" --update false --filter true --outdir "$PWD"
   sha256sum oo7-<ver>.tar.gz vendor.tar.zst
   ```
3. Replace the archives, which git ignores and the local build needs:
   ```
   cd packages/oo7-pam
   rm oo7-<old>.tar.gz
   cp /tmp/upstream/oo7-<ver>.tar.gz /tmp/upstream/vendor.tar.zst .
   ```
4. In `oo7-pam.spec`, set `Version:` to the new version, update the sha256 in the two `#!RemoteAsset` lines and check the minimum `rust` version against `rust-version` in the upstream `Cargo.toml`. If the new version contains commit `2e19767`, remove `oo7-pam-no-token-length.patch` (`git rm`, and its lines in the spec).
5. `osc vc`, with an entry that lists the upstream changes to the module and the helper:
   ```
   - Update to version <ver>:
     * <upstream change>
   ```
   then build locally: `osc build openSUSE_Tumbleweed x86_64 oo7-pam.spec`.
6. Attach the vendor archive to a new release of this repository:
   ```
   gh release create oo7-pam-<ver> vendor.tar.zst -R TM-IA/obs-TMIA --title "oo7-pam <ver>: vendored crates" --notes "sha256: <sha256>"
   ```
7. Update the version and the sha256 values in this file and in `inventory.csv` (also the verification date), commit to git and push.
8. `osc service remoterun home:TMIA:repo oo7-pam`, then `osc results home:TMIA:repo oo7-pam`.
