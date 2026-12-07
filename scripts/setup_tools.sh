#!/bin/bash
# M13 Linux Port — WSL2 Build Tools Setup
# Run inside Ubuntu-24.04 WSL distribution
set -e

WORKSPACE="/mnt/c/Users/hello/Projects/m13-linux-port"
TOOLS="$WORKSPACE/build/tools"
mkdir -p "$TOOLS"

echo "=== Installing pmbootstrap (official method) ==="
# pmbootstrap official: pip in user scope with --break-system-packages
# OR use pipx which is the recommended Ubuntu 24.04 approach
sudo apt-get install -y -qq pipx 2>&1 | tail -1
pipx install pmbootstrap 2>&1 | tail -3
export PATH="$PATH:$HOME/.local/bin"
echo -n "pmbootstrap: "
pmbootstrap --version 2>/dev/null | head -1 || echo "installed (check PATH)"

echo ""
echo "=== Getting mkbootimg from AOSP ==="
if [ ! -f "$TOOLS/mkbootimg/mkbootimg.py" ]; then
    git clone --depth 1 \
      https://android.googlesource.com/platform/tools/mkbootimg \
      "$TOOLS/mkbootimg" 2>&1 | tail -3
fi
echo -n "mkbootimg: "
python3 "$TOOLS/mkbootimg/mkbootimg.py" --version 2>/dev/null || echo "ready"
echo -n "unpack_bootimg: "
python3 "$TOOLS/mkbootimg/unpack_bootimg.py" --version 2>/dev/null || echo "ready"

echo ""
echo "=== Getting avbtool from AOSP ==="
if [ ! -f "$TOOLS/avb/avbtool.py" ]; then
    git clone --depth 1 \
      https://android.googlesource.com/platform/external/avb \
      "$TOOLS/avb" 2>&1 | tail -3
fi
echo -n "avbtool: "
python3 "$TOOLS/avb/avbtool.py" version 2>/dev/null | head -1 || echo "ready"

echo ""
echo "=== Writing environment setup to ~/.bashrc ==="
MARKER="# M13 Linux Port tools"
if ! grep -q "$MARKER" ~/.bashrc; then
cat >> ~/.bashrc << 'BASHRC'
# M13 Linux Port tools
export WORKSPACE="/mnt/c/Users/hello/Projects/m13-linux-port"
export M13_TOOLS="$WORKSPACE/build/tools"
export PATH="$PATH:$HOME/.local/bin:$M13_TOOLS/mkbootimg"
alias avbtool="python3 $M13_TOOLS/avb/avbtool.py"
alias mkbootimg="python3 $M13_TOOLS/mkbootimg/mkbootimg.py"
alias unpack_bootimg="python3 $M13_TOOLS/mkbootimg/unpack_bootimg.py"
export ARCH=arm64
export SUBARCH=arm64
export CROSS_COMPILE=aarch64-linux-gnu-
BASHRC
fi

echo ""
echo "=== Final tool verification ==="
source ~/.bashrc
echo -n "aarch64-linux-gnu-gcc: "; aarch64-linux-gnu-gcc --version | head -1
echo -n "dtc: "; dtc --version 2>/dev/null | head -1
echo -n "lz4: "; lz4 --version 2>/dev/null | head -1
echo -n "file: "; file --version 2>/dev/null | head -1
echo -n "git: "; git --version
echo -n "python3: "; python3 --version
echo -n "pmbootstrap: "; pmbootstrap --version 2>/dev/null | head -1 || echo "run: source ~/.bashrc"
echo "mkbootimg.py: $(ls $M13_TOOLS/mkbootimg/mkbootimg.py 2>/dev/null && echo OK || echo MISSING)"
echo "avbtool.py:   $(ls $M13_TOOLS/avb/avbtool.py 2>/dev/null && echo OK || echo MISSING)"
echo ""
echo "Setup complete."
