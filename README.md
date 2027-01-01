# obs-TMIA

Personal openSUSE package repository on the Open Build Service (OBS).

Goal: keep in an own project the packages otherwise installed from third-party `home:` projects, rebuilt from verified upstream sources, so as not to depend on other people's maintenance.

The repository also holds small add-on packages for components that Factory leaves out. `oo7-pam` is the first: Factory packages the oo7 keyring daemon, but not the PAM module and the helper that unlock the keyring with the login password. How to enable it in greetd and GDM: [`packages/oo7-pam/README.SUSE`](packages/oo7-pam/README.SUSE).

## Project data

| Item | Value |
|---|---|
| OBS account | `TMIA` (community account, SUSEID login at id.suse.com) |
| OBS project | `home:TMIA:repo` |
| Target | `openSUSE_Tumbleweed`, x86_64 |
| Build dependencies | `openSUSE:Factory` only (`snapshot` repository) |
| Repository URL | https://download.opensuse.org/repositories/home:/TMIA:/repo/openSUSE_Tumbleweed/ |
| Project meta | [`obs/project-meta.xml`](obs/project-meta.xml) |

## Layout

```
obs-TMIA/
├── README.md            this file: project data and general procedure
├── inventory.csv        one package per row: upstream, method, version, hash, status
├── .github/workflows/   scheduled check for new upstream versions
├── scripts/
│   └── check-upstream.sh
├── obs/
│   └── project-meta.xml copy of the home:TMIA:repo meta (restore: osc meta prj -F obs/project-meta.xml home:TMIA:repo)
└── packages/
    └── <package>/       osc checkout of the package, also tracked by git
        ├── <package>.spec
        ├── <package>.changes
        ├── README.SUSE  instructions installed with the package, if any
        └── NOTE.md      package notes: method, sources, update procedure
```

Each `packages/<package>/` directory is both an osc checkout and part of this git repository. git tracks the spec, the changes file, `NOTE.md` and any `README.SUSE`, patch or packaging script; `.gitignore` excludes tarballs and osc metadata.

OBS reads the packages from git: the package meta contains `<scmsync>https://github.com/TM-IA/obs-TMIA?subdir=packages/<package>#main</scmsync>`. OBS takes every file tracked in that directory, including `NOTE.md`, and downloads the archives declared with `#!RemoteAsset` in the spec, checking their sha256. An archive that upstream does not publish, such as the vendored crates of `oo7-pam`, is attached to a release of this repository and declared in the same way.

A new package is sent with `osc commit` until its meta contains `<scmsync>`. Until then `NOTE.md` stays untracked for osc (`?` in `osc status`) and is not sent to OBS.

## Principles

1. Copy packages (`osc copypac`), never link them (`branch`, `linkpac`): a link stays tied to the original package.
2. Copy from the project that holds the real sources, never from a `_link`.
3. Do not trust the tarball of a `home:` project: verify it against upstream.
4. Build against `openSUSE:Factory` only; missing dependencies are copied or avoided, never added as a `path` to someone else's project.
5. When upstream publishes a prebuilt artifact with a hash, consider it before adding build dependencies.
6. Before removing a third-party repository, check with `zypper pa -i -r <alias>` that it no longer provides installed packages.

## Local setup (once)

1. Client: `sudo zypper in osc`.
2. Credentials: on the first `osc` command, enter the API URL (`https://api.opensuse.org`), the user name (not the email, exact case) and the IdP password; osc stores them in `~/.config/osc/oscrc`.
3. Editor: `osc meta ... -e` uses `$EDITOR`.
4. Changelog identity: `osc vc` takes the name and email from `realname` and `email` in the API section of `oscrc`, else from `VC_REALNAME` and `VC_MAILADDR`, else from the OBS account profile. Set one of the first two to the project identity.

The meta template OBS proposes for a new project has publishing disabled (`<publish><disable/>`): it must be enabled, otherwise packages build but the repository is not downloadable.

## New package

### 1. Is it needed?

```
zypper se -s -i <package>             # which repository it is installed from
osc ls openSUSE:Factory <package>     # 404 = not in the official distribution
```

A package already in Factory is not copied.

A third-party repository run or recommended by the developers of the program is already the source: it is kept, and its packages are not rebuilt here.

If Factory leaves out a component of a package, only the missing component is packaged, under its own name and tied to the Factory version (example: `oo7-pam`). Such a package is not copied: create it empty with `osc meta pkg home:TMIA:repo <package> -F <file>`, check it out as in step 4 and write its spec.

### 2. Find the source

```
zypper lr -u | grep -i <repo_alias>   # repository URL -> OBS project name
osc search <package>
osc ls <project> <package>            # if _link is listed, follow the project shown by "# ->"
osc cat <project> <package> <package>.spec | grep -E '^(Version|Source|BuildRequires)'
```

### 3. Copy

```
osc copypac <source_project> <package> home:TMIA:repo
osc meta pkg home:TMIA:repo <package>     # must contain only name, project, title, description
```

After the copy, the changes file is replaced by a single entry (`osc vc -m "Initial package, version <ver>"` on an empty file). The only recorded source is upstream: references to the project the package was copied from stay out of the repository and of OBS files (the OBS revision log still records the copy).

### 4. Check out and verify the sources

On `home:` projects OBS does not check that a tarball matches upstream.

```
osc co -o packages/<package> home:TMIA:repo <package>
mkdir -p /tmp/upstream && cd /tmp/upstream
curl -LO <URL from the Source line>
sha256sum /tmp/upstream/<file> <repo>/packages/<package>/<file>
```

- Same hash: the source is identical to upstream.
- Different hash: unpack both and compare with `diff -r` (GitHub may regenerate archives).

Spec review: no unexpected `%pre`/`%post` scripts, no foreign `Requires`, files installed only in the package's own paths, no undeclared prebuilt binaries.

### 5. Build

```
osc results home:TMIA:repo <package>
osc results -v home:TMIA:repo <package>              # details when unresolvable
osc buildlog openSUSE_Tumbleweed x86_64 | tail -40   # from the checkout, when failed
```

- `unknown*` right after creation: the scheduler has not picked the package up yet (if it persists: `osc rebuild`).
- `unresolvable: nothing provides X`: X is not in Factory. Decide whether to copy it, avoid it (for example with an upstream prebuilt artifact) or replace it with an equivalent from Factory.

### 6. Changes and commits

For a new package, not yet read from git:

```
cd packages/<package>
osc add <new_file>       # for each new source file
osc status               # A = added, M = modified, ? = untracked
osc diff
osc vc -m "<description>"
osc commit -m "<description>"
```

Then commit the spec, changes file, `NOTE.md` and any `README.SUSE`, patch or packaging script to git and push. One copy on disk, two parallel histories (OBS and git).

Empty `osc status` and `osc diff` mean the working copy matches the server: check with `osc log home:TMIA:repo <package>`.

To have OBS read it from git, declare its archives with `#!RemoteAsset: sha256:<sha256>` above each `Source` line that is a URL, commit and push, then add the `<scmsync>` line to the meta (`osc meta pkg home:TMIA:repo <package> -e`).

For a package read from git, the changes go through git only, without `osc add` and `osc commit`:

```
cd packages/<package>
osc vc -m "<description>"
osc build openSUSE_Tumbleweed x86_64 <package>.spec     # needs the archives in this directory
git add <files> && git commit && git push origin main
osc service remoterun home:TMIA:repo <package>          # OBS reads the new commit and builds it
osc results home:TMIA:repo <package>
osc cat home:TMIA:repo <package> _scmsync.obsinfo       # commit read by OBS
```

The push alone does not update OBS: no webhook is configured.

### 7. Switch to this repository

```
sudo zypper ar -f https://download.opensuse.org/repositories/home:/TMIA:/repo/openSUSE_Tumbleweed/ TMIA-repo   # once
sudo zypper ref
sudo zypper in --oldpackage --from TMIA-repo <package> [<subpackages>]
zypper se -s -i <package>     # Repository column = TMIA-repo
```

`--oldpackage` is needed when the release number of the own package is lower than the third-party one, even for the same version.

When OBS publishes a new build, the previous rpm is removed from the repository: a `zypper up` that read the metadata earlier fails with "File ... not found on medium". Abort, then `sudo zypper ref -f TMIA-repo` and update again.

### 8. Remove the third-party repository

```
zypper pa -i -r <repo_alias>   # i = installed from that repo; v = a different version installed from another repo
sudo zypper rr <repo_alias>
zypper pa --orphaned           # none of the removed repository's packages may be listed
```

## New upstream versions

`scripts/check-upstream.sh` compares the versions in `inventory.csv` with the latest GitHub release or the highest GitLab version tag of each upstream. `oo7-pam` is compared with the `oo7-daemon` package in Tumbleweed, whose version it must match.

A GitHub Actions workflow runs it every 4 days, starting again on the first of each month, and opens one issue per new version, and one when Tumbleweed reaches the `oo7-daemon` version that `oo7-pam` needs. It only reports: updates follow the procedure in `packages/<package>/NOTE.md`. If a source cannot be read, the run fails.

GitHub disables scheduled workflows after 60 days without repository activity: from 50 days after the last push, the workflow opens an issue with the expected date. Run by hand, the script also shows whether the workflow is active; to turn it on again: `gh workflow enable check-upstream.yml`.

## Packages

See `inventory.csv` and `packages/<package>/NOTE.md`.
