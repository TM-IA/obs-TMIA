#
# spec file for package adw-gtk3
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


Name:           adw-gtk3
Version:        6.5
Release:        0
Summary:        The theme from libadwaita ported to GTK-3
License:        LGPL-2.1
URL:            https://github.com/lassekongo83/adw-gtk3
#!RemoteAsset: sha256:a81780fadfc432be0fc3d89c4ebb41aa28e4f032d42c36f9789c57dd10cfa41c
Source0:        %{url}/releases/download/v%{version}/%{name}v%{version}.tar.xz
#!RemoteAsset: sha256:fc9fc3b3e89d90d9a0e38bae05445ce9e65faf47acea3ac658e5f42566def473
Source1:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  fdupes
BuildArch:      noarch

%description
The default theme from libadwaita ported to GTK-3.
Note that this is not a 100% accurate port.

%package dark
Summary:        The dark theme from libadwaita ported to GTK-3

%description dark
%{summary}.

%prep
%setup -q -c -T
tar xJf %{SOURCE0}
tar xzf %{SOURCE1} --strip-components=1 %{name}-%{version}/LICENSE %{name}-%{version}/README.md

%build
# prebuilt theme from upstream, nothing to compile

%install
install -d %{buildroot}%{_datadir}/themes
cp -a adw-gtk3 adw-gtk3-dark %{buildroot}%{_datadir}/themes/
%fdupes %{buildroot}%{_datadir}

%files
%license LICENSE
%doc README.md
%{_datadir}/themes/adw-gtk3/

%files dark
%{_datadir}/themes/adw-gtk3-dark/

%changelog
