# Spécification RPM de Motivy Studio. Le contenu est préparé par fabriquer-rpm.sh dans %{arbre}.
%global debug_package %{nil}
%global _build_id_links none
%global __os_install_post %{nil}
%global __strip /bin/true
AutoReqProv: no

Name:           motivy-studio
Version:        %{version_app}
Release:        1
Summary:        Montage vidéo et création de visuels sur le poste de travail
License:        Apache-2.0
URL:            https://github.com/rogerfarolix/motivy-studio
ExclusiveArch:  x86_64 aarch64
Requires:       python3 >= 3.12
Requires:       /usr/bin/ffmpeg
Requires:       /usr/bin/ffprobe
Requires:       ca-certificates
Requires:       gtk3
Requires:       nss
Requires:       alsa-lib
Requires:       cups-libs
Requires:       libdrm
Requires:       mesa-libgbm
Requires:       libxkbcommon
Requires:       at-spi2-core
Requires:       libXScrnSaver
Requires:       libgomp
Requires:       liberation-fonts

%description
Application graphique de montage vertical, de génération de visuels et de
carrousels, avec transcription locale et serveur MCP.

%install
mkdir -p %{buildroot}
cp -a %{arbre}/. %{buildroot}/
chmod 4755 %{buildroot}/usr/lib/motivy-studio/electron/chrome-sandbox

%files
/usr/lib/motivy-studio
/usr/bin/motivy-studio
/usr/share/applications/org.motivy.Studio.desktop
/usr/share/icons/hicolor/*/apps/motivy-studio.png
/usr/share/metainfo/org.motivy.Studio.metainfo.xml
%license /usr/share/licenses/motivy-studio/LICENSE
%license /usr/share/licenses/motivy-studio/NOTICE
