#
# spec file for package oo7-pam
#
# Copyright (c) 2026 SUSE LLC and contributors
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


Name:           oo7-pam
Version:        0.7.3
Release:        0
Summary:        PAM module that unlocks the oo7 keyring at login
License:        MIT
URL:            https://github.com/linux-credentials/oo7
#!RemoteAsset: sha256:d9b17f6e6d9b546d63c8df8d2179be9e69bcc87f0aba055556c9269944883403
Source0:        %{url}/archive/refs/tags/%{version}.tar.gz#/oo7-%{version}.tar.gz
#!RemoteAsset: sha256:c8126c93dac0b042ebfcb8255d8c796f2d3e67737525d42145c6eda2fc93ee82
Source1:        https://github.com/TM-IA/obs-TMIA/releases/download/%{name}-%{version}/vendor.tar.zst
Source2:        README.SUSE
# PATCH-FIX-UPSTREAM oo7-pam-no-token-length.patch gh#linux-credentials/oo7#728 -- do not log the length of the login password
Patch0:         oo7-pam-no-token-length.patch
BuildRequires:  cargo-packaging
BuildRequires:  pam-devel
BuildRequires:  pkgconfig
BuildRequires:  rust >= 1.95
BuildRequires:  pkgconfig(openssl)
# The module and the daemon share a private protocol that can change between versions.
Requires:       oo7-daemon = %{version}

%description
PAM module for the oo7 Secret Service daemon. It passes the login password
to oo7-daemon to unlock the keyring, and updates the keyring password when
the user password changes.

The package also contains oo7-daemon-login, the helper that holds the
password until the daemon has started. The PAM configuration is not changed
on installation: README.SUSE explains how to enable the module.

%prep
%autosetup -p1 -a1 -n oo7-%{version}
cp %{SOURCE2} .

%build
# Compiled into the module as the path of the helper.
export OO7_DAEMON_LOGIN_PATH=%{_libexecdir}/oo7-daemon-login
%{cargo_build} -p oo7-pam
%{cargo_build} -p oo7-daemon --bin oo7-daemon-login --no-default-features --features openssl_crypto

%install
install -Dm755 target/release/libpam_oo7.so %{buildroot}%{_pam_moduledir}/pam_oo7.so
install -Dm755 target/release/oo7-daemon-login %{buildroot}%{_libexecdir}/oo7-daemon-login

%check
%{cargo_test} -p oo7-pam

%files
%license LICENSE
%doc pam/README.md README.SUSE
%{_pam_moduledir}/pam_oo7.so
%{_libexecdir}/oo7-daemon-login

%changelog
