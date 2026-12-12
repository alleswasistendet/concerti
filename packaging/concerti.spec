%global debug_package %{nil}
%global __requires_exclude ^(libgfortran-83c28eba-468e71e5.so.5.0.0|libjpeg-6dc8d115.so.62.4.0|liblzma-de26b416.so.5.8.4|libquadmath-2284e583-a9307bba.so.0.0.0|libtiff-20b7e810.so.6.3.0)([()]|$)

Name:           concerti
Version:        1.1.0
Release:        1%{?dist}
Summary:        Archivio personale dei concerti
License:        GPL-3.0-or-later
BuildArch:      x86_64
Source0:        %{name}-%{version}.tar.gz

%description
Applicazione desktop per archiviare e consultare concerti.

%prep
%setup -q -n Concerti-%{version}

%build
# Applicazione già compilata con Nuitka.

%install
rm -rf %{buildroot}

install -d %{buildroot}/opt/concerti
cp -a dist/Concerti.dist/. %{buildroot}/opt/concerti/
rm -f %{buildroot}/opt/concerti/PySide6/qt-plugins/egldeviceintegrations/libqeglfs-kms-integration.so

install -D -m 0644 packaging/concerti.desktop \
    %{buildroot}%{_datadir}/applications/concerti.desktop

install -D -m 0644 app/icons/concerti.png \
    %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/concerti.png

%files
%license LICENSE
/opt/concerti
%{_datadir}/applications/concerti.desktop
%{_datadir}/icons/hicolor/512x512/apps/concerti.png

%changelog
* Sat Dec 05 2026 Concerti <samuele.gatti@gmail.com> - 1.0.0-1
- Prima versione
* Sat Dec 12 2026 Concerti <samuele.gatti@gmail.com> - 1.1.0-1
- Aggiunta la gestione degli eventi futuri
