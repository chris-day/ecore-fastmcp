#!/usr/bin/env ksh
set -eu

root=$(cd "$(dirname "$0")/.." && pwd)
archive_dir=$(mktemp -d)
trap 'rm -rf "$archive_dir"' EXIT

metamodel_url=https://www.iso20022.org/sites/default/files/documents/D7/ISO20022_2013_ecore_metamodel.zip
repository_url=https://www.iso20022.org/sites/default/files/media/file/20260904_ISO20022_2013_eRepository.zip

curl -fL --retry 3 -o "$archive_dir/metamodel.zip" "$metamodel_url"
curl -fL --retry 3 -o "$archive_dir/repository.zip" "$repository_url"
mkdir -p "$root/models"
unzip -p "$archive_dir/metamodel.zip" ISO20022.ecore > "$root/models/ISO20022.ecore"
unzip -p "$archive_dir/repository.zip" 20260904_ISO20022_2013_eRepository.iso20022 > "$root/models/20260904_ISO20022_2013_eRepository.iso20022"
print 'Downloaded the ISO 20022 metamodel and 2026-09-04 e-Repository into models/.'
