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
- `oo7-daemon-login`, the helper started by the module (option `auto_start`) when the daemon is not running yet: it holds the password until the daemon collects it.

Without them the login password does not reach the daemon. This package adds only these two files; everything else comes from Factory. If Factory starts to ship them, this package is no longer needed.

## Sources

| File | sha256 |
|---|---|
| `oo7-0.7.3.tar.gz` (tag archive) | `d9b17f6e6d9b546d63c8df8d2179be9e69bcc87f0aba055556c9269944883403` |
| `vendor.tar.zst` (crates listed in the upstream `Cargo.lock`) | `c8126c93dac0b042ebfcb8255d8c796f2d3e67737525d42145c6eda2fc93ee82` |

## Packaging notes

- `Requires: oo7-daemon = <version>`: module and daemon use a private protocol, which differs between 0.6.0 and 0.7.3. When Factory updates the daemon, the new version cannot be installed together with this package until this package is updated too.
- The path of the helper is compiled into the module through `OO7_DAEMON_LOGIN_PATH`.
- The helper belongs to the upstream `oo7-daemon` crate. If Factory adds it to its `oo7-daemon` package, the two packages conflict on that file and it must be removed here.
- rpmlint reports `pam-file-unauthorized` for `pam_oo7.so`, because the module is not in the openSUSE security whitelist; this does not block the build.

## Enabling the module at login

Installing the package changes no PAM file. An error in a PAM file can lock you out: keep a root shell open on another console until a new login has worked, and always use `optional` for this module.

Tested with greetd 0.10.3 and a scripted greeter on Tumbleweed 20261222 in a virtual machine, SELinux enforcing: unlock at login, password change with `passwd`, migration of a `gnome-keyring` login keyring, reboot. Graphical greeters, fingerprint login and the other login managers have not been tested; their steps come from the sources and the packaged PAM files.

### How it works

| Line | Effect |
|---|---|
| `auth optional pam_oo7.so` | after the password has been checked, keeps a copy of it for the session step |
| `session optional pam_oo7.so auto_start` | sends it to `oo7-daemon`, or starts `oo7-daemon-login` if the daemon is not running yet |
| `password optional pam_oo7.so` | on a password change, updates the keyring password too |

- The `auth` line goes after `common-auth`, where the password is asked. The `session` line goes after `common-session`, where `pam_systemd` creates `/run/user/<uid>`, which the helper needs.
- The keyring password must be the same as the login password.
- Without a password there is nothing to unlock the keyring with: this is the case of fingerprint login and, in general, of autologin.

### 1. Prepare the system

1. Install: `sudo zypper in oo7-pam`. `oo7-daemon` conflicts with `gnome-keyring`: zypper asks to remove it. At the first unlock `oo7-daemon` migrates the `gnome-keyring` login keyring to `~/.local/share/keyrings/v1/` and leaves the old files in place. Back them up first, and check the secrets before deleting them.
2. If `pam_gnome_keyring.so` is still in the common PAM files, remove it: `sudo pam-config -d --gnome_keyring`.
3. Enable the daemon, which then starts from the next login: `systemctl --user enable oo7-daemon.service`. The 0.7.3 package has no D-Bus activation file, so the daemon does not start on demand. The helper waits for it for 120 seconds.

### 2. Edit the PAM file of the login manager

openSUSE keeps the packaged files in `/usr/lib/pam.d`; a file with the same name in `/etc/pam.d` replaces the packaged one. Copy the file, then edit only the copy:

```
sudo cp -n /usr/lib/pam.d/<service> /etc/pam.d/<service>    # -n: keep an existing copy
```

To go back, delete the copy (if it did not exist before). Later changes to the packaged file do not reach the copy. Do not edit `common-*-pc`: `pam-config` rewrites them.

| Login manager | `<service>` | Notes |
|---|---|---|
| greetd, with any greeter | `greetd` | see below |
| GDM | `gdm-password` | a copy in `/etc/pam.d` may already exist: remove its `pam_gnome_keyring.so` line. `gdm-fingerprint` has no password to pass on; `gdm-autologin` can receive the disk encryption password through `pam_gdm.so`, a setup not covered here |
| SDDM | `sddm` | `sddm-autologin` has no password to pass on |
| LightDM | `lightdm` | the packaged file only includes `xdm`: add the lines after the `auth` and `session` includes |
| Text console | `login` | |

In each file add the `auth` line after the last `auth` line, and the `session` line after the last `session` line.

### greetd

greetd runs PAM itself; the greeter (agreety, tuigreet, gtkgreet, ReGreet, noctalia-greeter and others) only shows the prompts. The file is therefore the same for all of them, and neither the greeter nor `/etc/greetd/config.toml` needs changes.

`/etc/pam.d/greetd`, with the two added lines marked:

```
#%PAM-1.0
auth     requisite      pam_nologin.so
auth     include        common-auth
auth     optional       pam_oo7.so                 # added
account  include        common-account
password include        common-password
session  required       pam_loginuid.so
session  optional       pam_keyinit.so force revoke
session  include        common-session
session  optional       pam_oo7.so auto_start      # added
```

- If `config.toml` sets `service` in `[general]`, edit the file with that name instead of `greetd`.
- The greeter's own session uses the service `greetd-greeter`, unless `[default_session]` sets another `service`; when that file does not exist, it uses the one above. In that case the added lines have no effect on it, because it has no password.
- `[initial_session]` (autologin) skips the `auth` step: the keyring stays locked until it is unlocked by hand.
- With `auth sufficient pam_fprintd.so` in `common-auth`, a fingerprint login ends the `auth` step before `pam_oo7.so`: type the password to unlock the keyring.
- Restarting greetd ends the running graphical session: log out first, then `sudo systemctl restart greetd` from a text console, or reboot.

### 3. Password changes

Copy `/usr/lib/pam.d/passwd` to `/etc/pam.d/passwd` as above, and add after the `password include common-password` line:

```
password optional       pam_oo7.so
```

This covers the `passwd` command only. The keyring password is updated only if `oo7-daemon` is running and the old password was typed: a reset by root does not update it.

### 4. Check

After a new login with the password:

```
journalctl -b | grep -iE 'oo7'
busctl --user get-property org.freedesktop.secrets /org/freedesktop/secrets/collection/login org.freedesktop.Secret.Collection Locked
```

`b false` means that the keyring is unlocked. Rely on this property, not on the journal: `oo7-daemon` 0.7.3 logs `Successfully unlocked collections` even when the password is wrong. In the journal, the lines that prove it are `Unlocked keyring 'login'`, when the daemon started with the login, and `Unlocked collection: <path>`, when it was already running.

The journal also shows `Failed to lock memory pages (secrets may be swapped to disk)`. With the default limit on locked memory (8 MiB) the daemon cannot keep its memory out of the swap, so the secrets and the login password may be written there. Unlocking is not affected. This matters only if the swap is on disk and not encrypted, which can happen even when the other partitions are: encrypt it, or use only zram without a backing device.

References: upstream `pam/README.md`, [Arch Linux wiki: oo7](https://wiki.archlinux.org/title/Oo7), [greetd](https://wiki.archlinux.org/title/Greetd). The Arch examples include `system-local-login`, which openSUSE does not have: here the shared files are `common-*`.

## Updating to a new version

1. Check the version of `oo7-daemon` in Factory (`osc cat openSUSE:Factory oo7 oo7.spec | grep ^Version`): this package follows it. Check also whether Factory now ships the module or the helper.
2. Download the tag archive and generate the vendor archive (needs `obs-service-cargo` and a Rust toolchain):
   ```
   mkdir -p /tmp/upstream && cd /tmp/upstream
   curl -fL -o oo7-<ver>.tar.gz https://github.com/linux-credentials/oo7/archive/refs/tags/<ver>.tar.gz
   /usr/lib/obs/service/cargo_vendor --src "$PWD/oo7-<ver>.tar.gz" --update false --filter true --outdir "$PWD"
   sha256sum oo7-<ver>.tar.gz vendor.tar.zst
   ```
3. Update the checkout:
   ```
   cd packages/oo7-pam
   osc up
   osc rm oo7-<old>.tar.gz
   cp /tmp/upstream/oo7-<ver>.tar.gz /tmp/upstream/vendor.tar.zst .
   osc add oo7-<ver>.tar.gz
   ```
4. In `oo7-pam.spec`, set `Version:` to the new version and check the minimum `rust` version against `rust-version` in the upstream `Cargo.toml`.
5. `osc vc`, with an entry that lists the upstream changes to the module and the helper:
   ```
   - Update to version <ver>:
     * <upstream change>
   ```
   then `osc diff`, `osc commit -m "Update to version <ver>"`, `osc results home:TMIA:repo oo7-pam`.
6. Update `inventory.csv` (version, hash, verification date) and commit to git.
