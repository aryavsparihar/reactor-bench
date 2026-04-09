"""
DWSIM Installation Diagnostic Script
Run this BEFORE run_screening.py to verify DWSIM is set up correctly.

Author : Aryaveer Singh Parihar
Date   : 2026
"""

import sys
import os

DWSIM_PATH = r"C:\Users\AryaveerSinghParihar\AppData\Local\DWSIM"

print("=" * 72)
print("  DWSIM INSTALLATION DIAGNOSTIC")
print("=" * 72)

# ── 1. Python version ────────────────────────────────────────────────────────
print(f"\n1. Python Version: {sys.version}")
if sys.version_info < (3, 8):
    print("   ✗ Python 3.8+ required")
    sys.exit(1)
print("   ✓ Python version OK")

# ── 2. pythonnet ─────────────────────────────────────────────────────────────
try:
    import clr
    print("   ✓ pythonnet installed")
except ImportError:
    print("   ✗ pythonnet not installed — run: pip install pythonnet")
    sys.exit(1)

# ── 3. DWSIM path ─────────────────────────────────────────────────────────────
print(f"\n2. DWSIM path: {DWSIM_PATH}")
if not os.path.exists(DWSIM_PATH):
    print("   ✗ Path does not exist — check installation")
    sys.exit(1)
print("   ✓ Path found")

# ── 4. DLL check ─────────────────────────────────────────────────────────────
required_dlls = [
    "DWSIM.Automation.dll",
    "DWSIM.Interfaces.dll",
    "DWSIM.Thermodynamics.dll",
    "DWSIM.UnitOperations.dll",
    "DWSIM.SharedClasses.dll",
]
print("\n3. DLL files:")
missing = False
for dll in required_dlls:
    found = os.path.exists(os.path.join(DWSIM_PATH, dll))
    print(f"   {'✓' if found else '✗'} {dll}")
    if not found:
        missing = True
if missing:
    print("   ✗ Some DLLs missing — reinstall DWSIM")
    sys.exit(1)

# ── 5. Load assemblies ───────────────────────────────────────────────────────
sys.path.append(DWSIM_PATH)
print("\n4. Loading DWSIM assemblies:")
try:
    clr.AddReference("System")
    clr.AddReference("DWSIM.Automation")
    clr.AddReference("DWSIM.Interfaces")
    clr.AddReference("DWSIM.Thermodynamics")
    clr.AddReference("DWSIM.UnitOperations")
    clr.AddReference("DWSIM.SharedClasses")
    print("   ✓ All assemblies loaded")
except Exception as e:
    print(f"   ✗ {e}")
    sys.exit(1)

# ── 6. Automation3 ───────────────────────────────────────────────────────────
print("\n5. Automation interface:")
try:
    from DWSIM.Automation import Automation3
    interf = Automation3()
    print(f"   ✓ Automation3 created | DWSIM version: {interf.GetVersion()}")
except Exception as e:
    print(f"   ✗ {e}")
    sys.exit(1)

# ── 7. Flowsheet + property package ─────────────────────────────────────────
print("\n6. Flowsheet creation:")
try:
    from DWSIM.Thermodynamics.PropertyPackages import PengRobinsonPropertyPackage

    fs = interf.CreateFlowsheet()
    print("   ✓ Flowsheet created")

    pp = PengRobinsonPropertyPackage()
    fs.AddPropertyPackage(pp)
    print("   ✓ Peng-Robinson property package added")

    fs.AddCompound("n-Pentane")
    fs.AddCompound("Isopentane")
    print(f"   ✓ Compounds added: {fs.SelectedCompounds.Count}")
    print(f"   ✓ Property packages: {fs.PropertyPackages.Count}")

    try:
        fs.Dispose()
        print("   ✓ Flowsheet disposed")
    except:
        print("   ✓ Dispose not available (OK)")

except Exception as e:
    print(f"   ✗ {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ── 8. Python packages ────────────────────────────────────────────────────────
print("\n7. Python packages:")
for pkg in ['pandas', 'matplotlib', 'numpy']:
    try:
        mod = __import__(pkg)
        print(f"   ✓ {pkg} {mod.__version__}")
    except ImportError:
        print(f"   ✗ {pkg} — pip install {pkg}")

print("\n" + "=" * 72)
print("   ✓  ALL CHECKS PASSED — READY TO RUN")
print("=" * 72)
print(f"\n   DWSIM_PATH = r\"{DWSIM_PATH}\"")
print("   Next step: python run_screening.py")
print("=" * 72 + "\n")