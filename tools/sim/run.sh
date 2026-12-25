#!/usr/bin/env bash
# Builds the firmware logic for the host (C sources compiled as C++ against
# mock AVR headers) and runs the scenarios in sim.cpp.
#   tools/sim/run.sh [attiny13a|attiny85]     (no argument: both versions)
#   SIM_TARGET=calib ...                      the calibration program
#   SCENARIO=countdown ...                    a single scenario
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ $# -eq 0 ]; then
  log=$(mktemp)
  tools/sim/run.sh attiny85 > "$log" 2>&1 & pid=$!
  rc=0
  echo "##### attiny13a"; tools/sim/run.sh attiny13a || rc=1
  wait $pid || rc=1
  echo "##### attiny85"; cat "$log"; rm -f "$log"
  exit $rc
fi
MCU=$1
case $MCU in
  attiny13a) CHIP="-DF_CPU=9600000UL" ;;
  attiny85)  CHIP="-DF_CPU=8000000UL -DTIM0_COMPA_vect=TIMER0_COMPA_vect -DSIM_85=1" ;;
  *) echo "unknown version: $MCU (attiny13a or attiny85)" >&2; exit 2 ;;
esac
SRC=firmware/$MCU/src
TARGET=${SIM_TARGET:-main}
OUT=${TMPDIR:-/tmp}/tinytimer-sim/$MCU-$TARGET
mkdir -p "$OUT"
CXX=${CXX:-c++}
# Some macOS updates install an SDK newer than the linker can read: use the default one then.
SDK=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk
if [ -z "${SDKROOT:-}" ] && [ -d "$SDK" ] &&
   ! echo 'int main(){}' | $CXX -x c++ - -o "$OUT/probe" 2>/dev/null; then
  export SDKROOT=$SDK
fi
FLAGS="-std=c++11 -fpermissive -w -g $CHIP -Itools/sim/include -I$SRC ${SIM_FLAGS:-}"
# TARGET=calib simulates the calibration program instead of the timer
[ "$TARGET" = calib ] && FLAGS="$FLAGS -DSIM_CALIB -DCAL_MIN=1"
rm -f "$OUT"/*.o
pids=""
$CXX $FLAGS -c tools/sim/sim.cpp -o "$OUT/sim.o" & pids="$pids $!"
for f in $TARGET oled render; do
  extra=""; [ "$f" = "$TARGET" ] && extra="-Dmain=firmware_main"
  $CXX $FLAGS $extra -x c++ -c "$SRC/$f.c" -o "$OUT/$f.o" & pids="$pids $!"
done
for p in $pids; do wait $p; done
$CXX "$OUT"/*.o -o "$OUT/sim"
"$OUT/sim" ${SCENARIO:-}
