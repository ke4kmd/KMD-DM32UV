#!/usr/bin/env bash
# Build outside the KMD checkout. Requires the RadioFoundry C-SKY compiler on PATH.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$(mktemp -d)
echo "Build directory $out"
cd "$out"
base=0cfa10583f1c4d5e44633226294352b1d3872bc9
curl -fsSL "https://codeload.github.com/RadioFoundry/RadioFoundry/zip/$base" -o rf.zip
echo '0303136725e4f0f86d7dfe1986ae1d880aab64b8ee12f7eb8674825aebaeeafc  rf.zip' | sha256sum -c -
unzip -q rf.zip
cd "RadioFoundry-$base"
git apply "$here/kmd.patch"
while read -r folder url commit; do
  curl -fsSL "https://codeload.github.com/$url/tar.gz/$commit" | tar xz -C "third_party/$folder" --strip-components=1
done <<'MODULES'
FreeRTOS-Kernel FreeRTOS/FreeRTOS-Kernel 3a22924e0a9ddbbc8b0758881c33b3422a5cc20d
cmsis-core STMicroelectronics/cmsis-core b7487de1303e2eb77c402432e368691e9dcfb5f0
cmsis-device-f4 STMicroelectronics/cmsis-device-f4 0fa0e489e053fa1ca7790bb40b4d76458f64c55d
stm32f4xx-hal-driver STMicroelectronics/stm32f4xx-hal-driver b6f0ed3829f3829eb358a2e7417d80bba1a42db7
tinyusb hathach/tinyusb 1a0e4020ecbf439b75b6b6fd7e8f4127c873d070
MODULES
make -j4 BOARD=dm32 RFOUNDRY_VERSION=0cfa1058-K040
sha256sum build/dm32/rfoundry_dm32.bin
