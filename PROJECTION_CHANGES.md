# Auxiliary atomic projection completion

This derivative is a fork of [pipidog/ONCVPSP](https://github.com/pipidog/ONCVPSP),
pinned to commit `15e29810cb80ae5b814413f73376b379f26d6a3f`. The upstream
collection, input conversion and original README remain credited to pipidog.
The generator and optimized norm-conserving method are due to D. R. Hamann,
Phys. Rev. B **88**, 085117 (2013),
[DOI:10.1103/PhysRevB.88.085117](https://doi.org/10.1103/PhysRevB.88.085117).
Original copyright and GPL notices in the UPFs are retained. `COPYING` supplies
the GPL text; added verification code is GPL-3.0-or-later. This fork makes no
additional licensing claim over upstream files without an explicit notice.

## What changed

| Collection | Scalar / fully relativistic UPFs | Modified | Unchanged |
| --- | --- | --- | --- |
| abinit | 70 / 70 | 60 | 80 |
| sg15 | 63 / 69 | 37 | 95 |
| Total | 133 / 139 | 97 | 175 |

Every existing nonlocal beta channel was compared with the atomic analysis
wavefunctions, by angular momentum `l` and, for spin-orbit files, total angular
momentum `j`. Where a beta channel already existed but its analysis orbital was
absent, zero-occupation `PP_CHI` entries were appended. Fully relativistic files
also receive matching `PP_RELWFC` entries. Only these additions and the header's
wavefunction count change. The local/nonlocal operators, old atomic orbitals,
mesh, density, ionic charge, exchange-correlation metadata and trailing markers
remain byte-identical. `projection_audit.json` records all 272 file hashes and
the added channels individually. The upstream set of available scalar/full
variants is retained; no missing upstream species is synthesized.

This completes a defined **analysis basis**, not missing scattering physics.
An unoccupied beta channel does not imply a bound occupied atomic state of the
same angular momentum. Beta projectors are not used as substitutes for orbitals.

## Radial convention and provenance

Each missing channel uses the first optimized pseudo partial wave generated
from that file's own embedded `PP_INPUTFILE` with ONCVPSP 3.3.1. No orbitals are
borrowed across collections. Full-precision diagnostic export is documented by
`oncvpsp_projection_export.patch`; the other edits in this patch correct legacy
Fortran output syntax. It does not change the generator algorithm. The source
archive SHA-256 is
`49cc0e5930b18037eb5af53e6ca627034ec3bd0e8a2fa106d746202766094298`.
The exported function is interpolated onto the original UPF radial mesh by a
cubic spline with value zero at the origin. The radial convention is `u(r)`,
normalized by Simpson integration of `u(r)^2 dr`.

If the raw norm differs from one by more than `1e-5`, or its last value exceeds
`1e-5` in magnitude, the outer 20 percent of the original radial mesh is given a
compact C2 window. With `t=(r-0.8*rmax)/(0.2*rmax)` clipped to `[0,1]`, the window
is `1-10*t^3+15*t^4-6*t^5`; the final endpoint is set to zero and the function
is normalized. The onset must be beyond every nonlocal-projector cutoff by more
than five maximum mesh steps. Already localized functions are normalized without
windowing. This is an explicit localization convention for an auxiliary basis,
not a reconstruction of a unique bound atomic eigenstate. Scalar abinit Be
retains its previously defined, independently checked radial reference.

The old UPFs were produced with earlier generator versions. Some regenerated
donor arrays differ from the upstream files, including scalar SG15 and fully
relativistic cases. Their mismatching array names are disclosed in the audit.
**No regenerated operator, density or old orbital is installed.** Only the new
auxiliary analysis functions are taken from those references. These differences
do not justify replacing an upstream Hamiltonian.

## Validation and limitations

`verify_projections.py` checks the complete UPF inventory, release checksums,
scalar/SOC channel coverage and the native qualification record. Removing every
new orbital/label and restoring the original wavefunction count reconstructs
the exact upstream byte stream, verified against its SHA-256. The optional
`--upstream PATH` also compares those bytes with a clean pinned upstream clone.

Native checks use Quantum ESPRESSO 7.5. Each changed UPF has paired original and
derived one-atom SCFs at identical geometry and settings: cubic lattice parameter
8 bohr, 100/400 Ry cutoffs, a 2x2x2 electronic mesh, Gaussian smearing 0.03 Ry,
SCF threshold `1e-11` Ry, mixing 0.2 and random initial wavefunctions. Spin-orbit
files use noncollinear SOC. The band count is `max(8, ceil(Zval/2)+8)` for scalar
files and `max(8, ceil(Zval)+8)` for SOC, with up to 300 SCF iterations and two
MPI ranks. Energy and all saved eigenvalues are compared with
tolerance `1e-7` Ha. Projection is then performed from an independent copy of
the original checkpoint using the derived UPF, checking all new scalar/SOC
channels and finite PDOS values. `projection_qualification.json` records the
checks without system paths, scheduler records or material calculations.
The SG15 fully relativistic Sr original fixture encountered a Davidson
`S matrix not positive definite` error before any auxiliary orbitals were
added. Its original and derived pair is checked with CG diagonalization at
the same physical settings and threshold; the per-file record identifies
this numerical algorithm. Other completed pairs retain their Davidson results.
Its original fixture also has an extreme eigenvalue near **-132824.677 eV**,
far below the other tested files. The unrestricted native PDOS range overflows
the formatted energy field. Sr's compatibility PDOS therefore uses `EF +/- 10 eV`
and `DeltaE=0.05 eV`; all saved eigenvalues, including this deep state, remain in
the paired comparison. **This source file requires independent ghost-state and
physical validation before production use.** Completing its projection basis
does not repair or endorse the original scattering potential. The warning is
also retained in the machine-readable qualification and audit records.

These are software and operator-preservation checks, not material benchmarks,
cutoff convergence, ghost-state searches or a validation of every empty-state
orbital population. Adding functions changes the full Lowdin orthogonalization
and can redistribute existing orbital weights. The numbers depend on the
specified auxiliary basis and need not match PAW or other projection schemes.
See the [QE projwfc documentation](https://www.quantum-espresso.org/Doc/INPUT_PROJWFC.html)
for the atomic projection convention. `.gitattributes` prevents checkout-time
UPF newline conversion so the recorded scientific byte streams stay intact.
The unchanged upstream generation script does not apply these auxiliary
additions when rerun. Regenerated files must be independently verified rather
than assumed to match the published derived release.
