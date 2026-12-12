# compiles the changed copies with the loader's own compiler and flags, to object files in the scratch folder (nothing is linked)
import sys, os, subprocess
T = 'nx2-flow/loader/tools'
sys.path.insert(0, T)
import build, build_loader
ROOT = 'nx2-flow/loader'
cflags, ldflags = build.target_flags('switch2')
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
bad = 0
for n in sys.argv[3:]:
    cmd = [build.GCC, '-c', '-O2', '-g', '-Wall', '-Wextra', '-Wno-unused-parameter', '-ffunction-sections', '-fdata-sections', *build.ARCH, *cflags, *build_loader.FOUND,
           '-DNX2_VERSION="check"', f'-I{ROOT}/runtime', f'-I{ROOT}/third_party/zstd', f'{src}/{n}', '-o', f'{out}/{n}.o']
    r = subprocess.run(cmd, capture_output=True, text=True)
    said = (r.stdout + r.stderr).strip()
    print('%s: %s%s' % (n, 'compiled' if r.returncode == 0 else 'FAILED (%d)' % r.returncode, (', the compiler said:\n' + said[:3000]) if said else ', nothing said'))
    bad |= r.returncode
sys.exit(1 if bad else 0)
