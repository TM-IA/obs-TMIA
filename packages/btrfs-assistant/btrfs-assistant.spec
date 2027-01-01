#
# spec file for package btrfs-assistant
#
# Copyright (c) 2022 SUSE LLC
#
# All modifications and additions to the file contributed by third parties
# remain the property of their copyright owners, unless otherwise agreed
# upon. The license for this file, and modifications and additions to the
# file, is the same license as for the pristine package itself (unless the
# license for the pristine package is not an Open Source License, in which
# case the license is the MIT License). An "Open Source License" is a
# license that conforms to the Open Source Definition (Version 1.9)
# published by the Open Source Initiative.

# Please submit bugfixes or comments via https://bugs.opensuse.org/
#


Name:           btrfs-assistant
Version:        3.1.0
Release:        0
Summary:        GUI management tool for Btrfs filesystems
License:        GPL-3.0-or-later
URL:            https://gitlab.com/btrfs-assistant/btrfs-assistant
#!RemoteAsset: sha256:8723febbebe3910b439ab70ac534ea0bec76f889880f3bd3a03b676354e2ecc9
Source:         %{url}/-/archive/%{version}/%{name}-%{version}.tar.gz
Source1:        check-selinux-policy.sh
# PATCH-FIX-OPENSUSE Over a root that is a Snapper snapshot, Restore leaves the default subvolume and the boot entries behind
Patch0:         btrfs-assistant-refuse-snapper-target.patch
BuildRequires:  cmake
BuildRequires:  dbus-1-daemon
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  libbtrfs-devel
BuildRequires:  libbtrfsutil-devel
BuildRequires:  selinux-policy-targeted
BuildRequires:  selinux-tools
BuildRequires:  setools-console
BuildRequires:  cmake(Qt6Core)
BuildRequires:  cmake(Qt6Test)
BuildRequires:  cmake(Qt6Widgets)
BuildRequires:  cmake(Qt6LinguistTools)
# The helper authorizes its clients through polkit
Requires:       polkit

%description
Btrfs Assistant is a GUI management tool for Btrfs filesystems:

- overview of Btrfs metadata;
- subvolumes, with or without Snapper or Timeshift snapshots;
- scrub and balance operations, with progress;
- removal of subvolumes;
- Snapper front-end: view, create and delete snapshots, restore them
  (also from another distribution, a booted snapshot or a live ISO),
  manage Snapper configurations and systemd units, browse snapshots,
  restore single files, compare a file across snapshots. A root filesystem
  that is itself a Snapper snapshot is not replaced: use snapper rollback;
- Btrfs Maintenance front-end: systemd units and defrag, balance and
  scrub settings.

%lang_package

%prep
%autosetup -p1

%build
%cmake -DBTRFS_ASSISTANT_HELPER_LIBEXEC=ON -DBTRFS_ASSISTANT_TESTS=ON
%cmake_build

%install
%cmake_install

%check
%ctest
bash %{SOURCE1} %{buildroot}%{_unitdir}/btrfs-assistant-helper.service

%find_lang btrfsassistant --with-qt

%pre
%service_add_pre %{name}-helper.service

%post
%service_add_post %{name}-helper.service

%preun
%service_del_preun %{name}-helper.service

%postun
%service_del_postun_without_restart %{name}-helper.service

%files
%license LICENSE
%doc README.md changelog
%{_bindir}/btrfs-assistant
%config(noreplace) %{_sysconfdir}/btrfs-assistant.conf
%{_datadir}/applications/btrfs-assistant.desktop
%{_datadir}/metainfo/btrfs-assistant.metainfo.xml
%{_datadir}/dbus-1/system.d/org.btrfsassistant.Helper1.conf
%{_datadir}/dbus-1/system-services/org.btrfsassistant.Helper1.service
%dir %{_libexecdir}/btrfs-assistant/
%{_libexecdir}/btrfs-assistant/btrfs-assistant-helper
%{_unitdir}/btrfs-assistant-helper.service
%dir %{_datadir}/polkit-1/
%dir %{_datadir}/polkit-1/actions/
%{_datadir}/polkit-1/actions/org.btrfsassistant.policy
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps
%{_datadir}/icons/*/*/*/*.svg

%files lang -f btrfsassistant.lang
%dir %{_datadir}/btrfs-assistant/
%dir %{_datadir}/btrfs-assistant/translations/

%changelog
