#!/usr/bin/env bash
set -euo pipefail

usage() {
    cat <<'EOF'
Uso:
  bash scripts/install_cdp_trial.sh --check
  bash scripts/install_cdp_trial.sh --install /ruta/cloudera-manager-installer.bin [--local-repo]

Para instalar, usa el binario oficial de la trial y verifica primero que
Cloudera ofrece el instalador y los parcels para tu versión, SO y arquitectura.
Usa --local-repo si ya configuraste un repositorio local de Cloudera Manager.

https://www.cloudera.com/downloads/cdp-private-cloud-trial/cdp-private-cloud-base-trial.html

wget https://archive.cloudera.com/cm7/7.4.4/cloudera-manager-installer.bin
chmod u+x cloudera-manager-installer.bin
sudo ./cloudera-manager-installer.bin

EOF
}

fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

installer_args=()
case "${1:-}" in
    -h|--help) usage; exit 0 ;;
    --check) [[ $# -eq 1 ]] || fail 'Usa --check sin argumentos.' ;;
    --install)
        if [[ $# -eq 3 && $3 == --local-repo ]]; then
            installer_args=(--skip_repo_package=1)
        elif [[ $# -ne 2 ]]; then
            fail 'Indica la ruta al instalador oficial y, opcionalmente, --local-repo.'
        fi
        ;;
    *) usage >&2; exit 2 ;;
esac

[[ $(uname -s) == Linux && -r /etc/os-release ]] || fail 'Ejecuta el script en el Linux donde se instalará CDP.'
# shellcheck source=/etc/os-release
source /etc/os-release
architecture=$(uname -m)
printf 'SO: %s\nArquitectura: %s\n' "${PRETTY_NAME:-desconocido}" "$architecture"
case "$architecture" in
    x86_64) ;;
    aarch64)
        printf '%s\n' 'ARM64: confirma en el portal el instalador y los parcels ARM64 para este SO y versión.'
        ;;
    *) fail "Arquitectura fuera del alcance de esta guía: $architecture." ;;
esac

command -v systemd-detect-virt >/dev/null || fail 'Se requiere systemd.'
if systemd-detect-virt --container --quiet; then
    fail 'Cloudera no soporta el Runtime en contenedores. Usa una VM o un servidor Linux.'
fi
[[ $(cat /proc/1/comm) == systemd ]] || fail 'Se requiere systemd como PID 1.'
if command -v getenforce >/dev/null && [[ $(getenforce) == Enforcing ]]; then
    fail 'El instalador trial requiere SELinux en modo Permissive o Disabled.'
fi

fqdn=$(hostname -f) || fail 'Configura un nombre de host resoluble.'
[[ $fqdn == *.* && $fqdn != localhost.* ]] || fail "Configura un FQDN válido (actual: $fqdn)."
getent ahosts "$fqdn" >/dev/null || fail "El FQDN $fqdn no se resuelve."
systemctl is-active --quiet sshd || systemctl is-active --quiet ssh ||
    fail 'Instala y activa OpenSSH Server antes de continuar.'

printf '\nHost: %s\n' "$fqdn"
awk '/^MemTotal:/ {printf "RAM total: %.1f GiB\n", $2 / 1048576}' /proc/meminfo
df -h / /opt /var
if [[ $1 == --check ]]; then
    printf '\nVerifica la matriz de Cloudera, el acceso SSH y el acceso a los repositorios desde cada nodo.\n'
    printf '%s\n' 'Si hay proxy, configúralo en el gestor de paquetes de cada nodo (ver docs/cdp-trial-dgx.md).'
    exit 0
fi

installer=$(realpath -e -- "$2") || fail 'No se encontró el instalador.'
[[ -f $installer && -s $installer && -r $installer ]] || fail 'El instalador debe ser un archivo legible y no vacío.'
if command -v file >/dev/null; then
    installer_format=$(LC_ALL=C file -b -- "$installer")
    case "$architecture:$installer_format" in
        aarch64:ELF*x86-64*)
            fail 'El instalador es x86-64 y este host es ARM64. Consigue el instalador ARM64 para este SO o usa un host x86-64.'
            ;;
        x86_64:ELF*aarch64*|x86_64:ELF*AArch64*)
            fail 'El instalador es ARM64 y este host es x86-64. Descarga el instalador x86-64.'
            ;;
        *:HTML*)
            fail 'El archivo es HTML. Descarga el instalador desde el portal de Cloudera.'
            ;;
    esac
fi
[[ -t 0 && -t 1 ]] || fail 'El instalador requiere una terminal interactiva (ssh -t si te conectas por SSH).'
systemctl cat cloudera-scm-server.service >/dev/null 2>&1 &&
    fail 'Cloudera Manager ya está instalado o la instalación quedó incompleta. Revisa su estado y los logs.'

privileged=()
if (( EUID != 0 )); then
    command -v sudo >/dev/null || fail 'Ejecuta como root o desde una cuenta con sudo.'
    privileged=(sudo --)
fi

chmod u+x -- "$installer"
"${privileged[@]}" "$installer" "${installer_args[@]}"

printf '\nContinúa en http://%s:7180 cuando Cloudera Manager esté listo.\n' "$fqdn"
printf '%s\n' 'Log de arranque: /var/log/cloudera-scm-server/cloudera-scm-server.log'
