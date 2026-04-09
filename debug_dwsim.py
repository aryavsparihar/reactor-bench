"""
DWSIM API Explorer / Debug Script

This script systematically tests every known method for creating
flowsheet objects in DWSIM via Python automation.

Use this to identify which API calls work with your DWSIM version.

Author : Aryaveer Singh Parihar
Date   : 2026
"""

import clr
import sys
import os

DWSIM_PATH = r"C:\Users\AryaveerSinghParihar\AppData\Local\DWSIM"

print("=" * 72)
print("  DWSIM API EXPLORER / DEBUG SCRIPT")
print("=" * 72)

# ── Setup ─────────────────────────────────────────────────────────────────────
sys.path.append(DWSIM_PATH)

try:
    clr.AddReference("DWSIM.Automation")
    clr.AddReference("DWSIM.Interfaces")
    clr.AddReference("DWSIM.Thermodynamics")
    clr.AddReference("DWSIM.UnitOperations")
    clr.AddReference("DWSIM.Drawing.SkiaSharp")
    clr.AddReference("DWSIM.SharedClasses")
    print("✓ Assemblies loaded\n")
except Exception as e:
    print(f"✗ Assembly load error: {e}")
    sys.exit(1)

from DWSIM.Automation import Automation3
from DWSIM.Thermodynamics.PropertyPackages import PengRobinsonPropertyPackage

interf   = Automation3()
flowsheet = interf.CreateFlowsheet()

pp = PengRobinsonPropertyPackage()
flowsheet.AddPropertyPackage(pp)
flowsheet.AddCompound("n-Pentane")
flowsheet.AddCompound("Isopentane")

print("✓ Base flowsheet ready (Peng-Robinson, n-Pentane, Isopentane)\n")

# ============================================================================
# SECTION 1: Enumerate ALL flowsheet methods
# ============================================================================
print("=" * 72)
print("  SECTION 1: Flowsheet methods containing 'Add' or 'Create'")
print("=" * 72)
add_methods = [m for m in dir(flowsheet) if 'add' in m.lower() or 'create' in m.lower()]
for m in sorted(add_methods):
    print(f"  {m}")

# ============================================================================
# SECTION 2: Enumerate ALL Automation3 methods
# ============================================================================
print("\n" + "=" * 72)
print("  SECTION 2: Automation3 methods")
print("=" * 72)
for m in sorted(m for m in dir(interf) if not m.startswith('_')):
    print(f"  {m}")

# ============================================================================
# SECTION 3: Test object creation methods
# ============================================================================
print("\n" + "=" * 72)
print("  SECTION 3: Testing object creation methods")
print("=" * 72)

# Test A: AddObject with ObjectType enum
print("\n[A] AddObject(ObjectType.MaterialStream, name, x, y)")
try:
    from DWSIM.Interfaces.Enums.GraphicObjects import ObjectType
    print(f"    ObjectType.MaterialStream = {ObjectType.MaterialStream}")
    r = flowsheet.AddObject(ObjectType.MaterialStream, "StreamA", 100, 100)
    print(f"    Return value: {r}  type={type(r)}")
    obj = flowsheet.GetFlowsheetSimulationObject("StreamA")
    print(f"    GetFlowsheetSimulationObject: {obj}")
    print(f"    SimulationObjects count: {flowsheet.SimulationObjects.Count}")
    print("    ✓ METHOD A WORKS" if obj else "    ✗ METHOD A: returns None")
except Exception as e:
    print(f"    ✗ Failed: {e}")

# Test B: AddObject with string
print("\n[B] AddObject(string_type, name)")
try:
    r = flowsheet.AddObject("MaterialStream", "StreamB")
    print(f"    Return: {r}")
    obj = flowsheet.GetFlowsheetSimulationObject("StreamB")
    print(f"    Retrieved: {obj}")
    print("    ✓ METHOD B WORKS" if obj else "    ✗ METHOD B: returns None")
except Exception as e:
    print(f"    ✗ Failed: {e}")

# Test C: AddFlowsheetObject
print("\n[C] AddFlowsheetObject(string_type, name)")
try:
    r = flowsheet.AddFlowsheetObject("MaterialStream", "StreamC")
    print(f"    Return: {r}")
    obj = flowsheet.GetFlowsheetSimulationObject("StreamC")
    print(f"    Retrieved: {obj}")
    print("    ✓ METHOD C WORKS" if obj else "    ✗ METHOD C: returns None")
except Exception as e:
    print(f"    ✗ Failed: {e}")

# Test D: AddSimulationObject with MaterialStream class
print("\n[D] AddSimulationObject(MaterialStream instance)")
try:
    from DWSIM.UnitOperations.UnitOperations import MaterialStream
    s = MaterialStream()
    s.GraphicObject.Tag = "StreamD"
    flowsheet.AddSimulationObject(s)
    obj = flowsheet.GetFlowsheetSimulationObject("StreamD")
    print(f"    Retrieved: {obj}")
    print("    ✓ METHOD D WORKS" if obj else "    ✗ METHOD D: returns None")
except Exception as e:
    print(f"    ✗ Failed: {e}")

# Test E: Try DWSIM.Thermodynamics.Streams namespace
print("\n[E] DWSIM.Thermodynamics.Streams.MaterialStream")
try:
    from DWSIM.Thermodynamics.Streams import MaterialStream as MS2
    s = MS2()
    s.GraphicObject.Tag = "StreamE"
    flowsheet.AddSimulationObject(s)
    obj = flowsheet.GetFlowsheetSimulationObject("StreamE")
    print(f"    Retrieved: {obj}")
    print("    ✓ METHOD E WORKS" if obj else "    ✗ METHOD E: returns None")
except Exception as e:
    print(f"    ✗ Failed: {e}")

# Test F: CreateAndAddPropertyPackage (if exists)
print("\n[F] CreateAndAddPropertyPackage")
try:
    r = flowsheet.CreateAndAddPropertyPackage("Peng-Robinson")
    print(f"    Return: {r}  type={type(r)}")
    print("    ✓ METHOD F WORKS")
except Exception as e:
    print(f"    ✗ Failed: {e}")

# ============================================================================
# SECTION 4: Inspect UnitOperations namespace
# ============================================================================
print("\n" + "=" * 72)
print("  SECTION 4: DWSIM.UnitOperations namespace contents")
print("=" * 72)
try:
    import DWSIM.UnitOperations as UO
    for item in sorted(dir(UO)):
        if not item.startswith('_'):
            print(f"  {item}")
except Exception as e:
    print(f"  ✗ {e}")

# ============================================================================
# SECTION 5: Inspect UnitOperations.UnitOperations namespace
# ============================================================================
print("\n" + "=" * 72)
print("  SECTION 5: DWSIM.UnitOperations.UnitOperations namespace contents")
print("=" * 72)
try:
    import DWSIM.UnitOperations.UnitOperations as UOO
    items = [i for i in dir(UOO) if not i.startswith('_')]
    print(f"  Total items: {len(items)}")
    for item in sorted(items)[:40]:   # show first 40
        print(f"  {item}")
    if len(items) > 40:
        print(f"  ... and {len(items)-40} more")
except Exception as e:
    print(f"  ✗ {e}")

# ============================================================================
# SECTION 6: Load sample flowsheet test
# ============================================================================
print("\n" + "=" * 72)
print("  SECTION 6: Sample flowsheet load test")
print("=" * 72)
samples_path = os.path.join(DWSIM_PATH, "samples")
if os.path.exists(samples_path):
    files = [f for f in os.listdir(samples_path) if f.endswith('.dwxmz') or f.endswith('.dwxml')]
    print(f"  XML-compatible samples found: {len(files)}")
    for f in files[:3]:
        print(f"  → {f}")
        try:
            fs2 = interf.LoadFlowsheet(os.path.join(samples_path, f))
            print(f"    ✓ Loaded | Objects: {fs2.SimulationObjects.Count}")
            for obj in list(fs2.SimulationObjects.Values)[:3]:
                print(f"      - {obj.GraphicObject.Tag}: {type(obj).__name__}")
            break
        except Exception as e:
            print(f"    ✗ {str(e)[:80]}")
else:
    print(f"  Samples folder not found at: {samples_path}")

# ============================================================================
# SECTION 7: Current SimulationObjects state
# ============================================================================
print("\n" + "=" * 72)
print("  SECTION 7: Current flowsheet SimulationObjects")
print("=" * 72)
count = flowsheet.SimulationObjects.Count
print(f"  Count: {count}")
if count > 0:
    for obj in flowsheet.SimulationObjects.Values:
        try:
            print(f"  - {obj.GraphicObject.Tag}: {type(obj).__name__}")
        except:
            print(f"  - (unknown object)")
else:
    print("  → Empty (no objects were successfully created)")

print("\n" + "=" * 72)
print("  DEBUG COMPLETE")
print("=" * 72)
print("""
  Summary of what to look for:
  ─────────────────────────────────────────────────────────────
  • Any METHOD marked ✓ in Section 3 = use that in main script
  • If all methods fail → DWSIM version incompatible with API
  • Check Section 4/5 for correct import paths for unit ops
  • Check Section 6 to see if sample loading works
  ─────────────────────────────────────────────────────────────
""")