#!/usr/bin/env python3
"""Rank atom assignments for the Claisen endpoints.

Each candidate is one linear assignment per element. The positions are
centred before the distances are compared, and each candidate is then
superposed by a proper rotation. The rank is the energy of the Cartesian
midpoint relative to the reactant, from the ASE calculator named in the
configuration.

The assignment solver is the modified Jonker-Volgenant algorithm in
scipy.optimize.linear_sum_assignment (Crouse, IEEE Trans. Aerosp.
Electron. Syst. 52, 1679 (2016), doi:10.1109/TAES.2016.140952; Jonker
and Volgenant, Computing 38, 325 (1987), doi:10.1007/BF02278710).
The superposition is rgpycrumbs.geom.api.alignment.align_structure_robust.
That routine minimises the root mean square distance by a proper rotation
(Kabsch, Acta Cryst. A 32, 922 (1976), doi:10.1107/S0567739476001873;
Acta Cryst. A 34, 827 (1978), doi:10.1107/S0567739478001680).
Orientations are drawn from the Haar measure on the proper rotations.
The sampling follows Mezzadri, arXiv:math-ph/0609050,
doi:10.48550/arXiv.math-ph/0609050.
"""

import argparse
import importlib
import os
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

# A parallel reduction changes the last digits of one geometry. One thread
# keeps one seed on one byte string. The variables are read when the
# calculator library loads, so they are set before that import.
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import numpy as np
import yaml
from ase import Atoms
from ase.io import read, write
from rgpycrumbs.geom.api.alignment import IRAConfig, align_structure_robust
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from scipy.stats import special_ortho_group


@dataclass
class Candidate:
    """One assignment, after the proper superposition."""

    kind: str
    perm: np.ndarray
    rmsd: float
    aligned: Atoms
    midpoint_energy: float | None = None
    relative_energy: float | None = None


@dataclass
class Ranking:
    """Candidates ordered by midpoint energy relative to the reactant."""

    seed: int
    rotations: int
    reactant_energy: float
    versions: list
    candidates: list


def read_con(path) -> Atoms:
    """Read one eOn .con image.

    The finished examples read this format with ASE. espresso-in is a
    different file and ASE rejects it here.
    """
    atoms = read(path, format="eon")
    if isinstance(atoms, list):
        if len(atoms) != 1:
            raise ValueError("The .con file holds more than one image.")
        return atoms[0]
    return atoms


def write_con(atoms: Atoms, path) -> None:
    """Write one eOn .con image."""
    write(path, atoms, format="eon")


def _same_composition(reference: Atoms, mobile: Atoms) -> None:
    same_shape = reference.numbers.shape == mobile.numbers.shape
    same_numbers = np.array_equal(np.sort(reference.numbers), np.sort(mobile.numbers))
    if not (same_shape and same_numbers):
        raise ValueError("The two structures have different elements.")


def _assignment(cost: np.ndarray) -> np.ndarray:
    """Column indices of one linear sum assignment."""
    _rows, columns = linear_sum_assignment(cost)
    return columns


def assign_by_element(reference: Atoms, mobile: Atoms) -> np.ndarray:
    """Match each element separately on centred Cartesian distances.

    A translation of either structure changes a cost built from the raw
    coordinates, so the nearest atom need not be the corresponding one.
    A single assignment of every atom also pairs different elements when
    that pair happens to lie closer together.
    """
    _same_composition(reference, mobile)
    reference_positions = reference.positions - reference.positions.mean(axis=0)
    mobile_positions = mobile.positions - mobile.positions.mean(axis=0)
    permutation = np.full(len(reference), -1, dtype=int)
    for atomic_number in np.unique(reference.numbers):
        reference_index = np.flatnonzero(reference.numbers == atomic_number)
        mobile_index = np.flatnonzero(mobile.numbers == atomic_number)
        difference = (
            reference_positions[reference_index, None, :]
            - mobile_positions[None, mobile_index, :]
        )
        cost = np.sum(difference * difference, axis=2)
        permutation[reference_index] = mobile_index[_assignment(cost)]
    if np.any(permutation < 0):
        raise ValueError("The assignment missed an atom.")
    return permutation


def _distance_rows(atoms: Atoms) -> np.ndarray:
    """Sorted distances from each atom to each element.

    The rows do not change under rotation or translation, so the
    assignment of a rigidly moved copy is fixed before the superposition.
    """
    distances = cdist(atoms.positions, atoms.positions)
    blocks = []
    for atomic_number in np.unique(atoms.numbers):
        block = distances[:, atoms.numbers == atomic_number]
        blocks.append(np.sort(block, axis=1))
    return np.concatenate(blocks, axis=1)


def assign_by_distance(reference: Atoms, mobile: Atoms) -> np.ndarray:
    """Match each element on rotation-invariant distance rows."""
    _same_composition(reference, mobile)
    reference_rows = _distance_rows(reference)
    mobile_rows = _distance_rows(mobile)
    permutation = np.full(len(reference), -1, dtype=int)
    for atomic_number in np.unique(reference.numbers):
        reference_index = np.flatnonzero(reference.numbers == atomic_number)
        mobile_index = np.flatnonzero(mobile.numbers == atomic_number)
        difference = (
            reference_rows[reference_index, None, :]
            - mobile_rows[None, mobile_index, :]
        )
        cost = np.sum(difference * difference, axis=2)
        permutation[reference_index] = mobile_index[_assignment(cost)]
    if np.any(permutation < 0):
        raise ValueError("The assignment missed an atom.")
    return permutation


def proper_rotations(seed: int, count: int) -> np.ndarray:
    """Draw `count` matrices from the Haar measure on SO(3).

    ortho_group also draws reflections. The seed is the caller's, so the
    same seed repeats the same orientations.
    """
    if count < 0:
        raise ValueError("The rotation count is negative.")
    if count == 0:
        return np.zeros((0, 3, 3))
    drawn = np.asarray(
        special_ortho_group.rvs(3, size=count, random_state=seed),
        dtype=float,
    )
    if count == 1:
        drawn = drawn.reshape(1, 3, 3)
    return drawn


def rmsd(reference: Atoms, mobile: Atoms) -> float:
    """Root mean square distance, in the same form as the workflow."""
    difference = reference.positions - mobile.positions
    return float(np.sqrt(np.mean(np.sum(difference * difference, axis=1))))


def superpose(reference: Atoms, mobile: Atoms) -> Atoms:
    """Return a copy of mobile moved onto reference by a proper rotation.

    align_structure_robust translates a periodic pair instead of rotating
    it. The eOn cell is a box around a free molecule, so the working copy
    is not periodic. The released routine is called and is not copied.
    """
    target = reference.copy()
    aligned = mobile.copy()
    target.set_pbc(False)
    aligned.set_pbc(False)
    align_structure_robust(target, aligned, IRAConfig(enabled=False))
    aligned.set_pbc(mobile.pbc)
    return aligned


def _permute(atoms: Atoms, permutation: np.ndarray) -> Atoms:
    """Reorder atoms, including masses and constraints."""
    return atoms[permutation]


def search(reference: Atoms, mobile: Atoms, seed: int, rotations: int) -> list:
    """Build one superposed candidate for each distinct assignment."""
    proposals = [
        ("distances", assign_by_distance(reference, mobile)),
        ("unrotated", assign_by_element(reference, mobile)),
    ]
    for index, rotation in enumerate(proper_rotations(seed, rotations)):
        spun = mobile.copy()
        centre = spun.positions.mean(axis=0)
        spun.positions[:] = (spun.positions - centre) @ rotation.T + centre
        proposals.append((f"rotation-{index:03d}", assign_by_element(reference, spun)))

    found = []
    seen = set()
    for kind, permutation in proposals:
        key = tuple(int(index) for index in permutation)
        if key in seen:
            continue
        seen.add(key)
        ordered = _permute(mobile, permutation)
        aligned = superpose(reference, ordered)
        found.append(
            Candidate(kind, permutation.copy(), rmsd(reference, aligned), aligned)
        )
    return found


def potential_energy(atoms: Atoms, calculator) -> float:
    """Single-point energy of a copy, so the caller's atoms stay unchanged."""
    image = atoms.copy()
    image.calc = calculator
    return float(image.get_potential_energy())


def rank(reference, mobile, seed: int, rotations: int, calculator) -> Ranking:
    """Attach midpoint energies and sort. The reactant energy is taken once."""
    found = search(reference, mobile, seed, rotations)
    reactant_energy = potential_energy(reference, calculator)
    for candidate in found:
        midpoint = reference.copy()
        midpoint.positions = 0.5 * (reference.positions + candidate.aligned.positions)
        candidate.midpoint_energy = potential_energy(midpoint, calculator)
        candidate.relative_energy = candidate.midpoint_energy - reactant_energy
    found.sort(
        key=lambda item: (
            item.relative_energy,
            item.rmsd,
            tuple(int(index) for index in item.perm),
        )
    )
    return Ranking(seed, rotations, reactant_energy, [], found)


def package_versions(calculator) -> list:
    """Versions of the packages that decide the reported numbers."""
    import platform

    module_name = type(calculator).__module__.split(".")[0]
    names = ["numpy", "scipy", "ase", "rgpycrumbs", module_name]
    found = [("python", platform.python_version())]
    for name in names:
        found.append((name, version(name)))
    return found


def format_float(value: float) -> str:
    """Fixed scientific format, so one seed repeats the same bytes."""
    return format(float(value), ".16e")


def format_kwargs(kwargs: dict) -> str:
    parts = []
    for key in sorted(kwargs):
        value = kwargs[key]
        text = value if isinstance(value, str) else repr(value)
        parts.append(f"{key}={text}")
    return " ".join(parts)


def render(ranking: Ranking, reactant: str, product: str, calculator_spec: dict) -> str:
    """Text of the report. It does not evaluate any energy."""
    lines = [
        f"seed: {ranking.seed}",
        f"rotations: {ranking.rotations}",
        "ranking: midpoint energy relative to the reactant",
        f"reactant: {reactant}",
        f"product: {product}",
        f"calculator: {calculator_spec['module']}.{calculator_spec['class']}",
        f"calculator_kwargs: {format_kwargs(calculator_spec.get('kwargs') or {})}",
    ]
    for name, value in ranking.versions:
        lines.append(f"{name}: {value}")
    lines.append(f"reactant_energy_eV: {format_float(ranking.reactant_energy)}")
    lines.append(f"candidates: {len(ranking.candidates)}")
    lines.append("rank kind assignment rmsd_A midpoint_eV relative_eV")
    for index, candidate in enumerate(ranking.candidates, start=1):
        assignment = ",".join(str(int(item)) for item in candidate.perm)
        lines.append(
            f"{index} {candidate.kind} {assignment} "
            f"{format_float(candidate.rmsd)} "
            f"{format_float(candidate.midpoint_energy)} "
            f"{format_float(candidate.relative_energy)}"
        )
    return "\n".join(lines) + "\n"


def build_calculator(spec: dict):
    """Build the ASE calculator named by module and class."""
    module = importlib.import_module(spec["module"])
    calculator_class = getattr(module, spec["class"])
    return calculator_class(**(spec.get("kwargs") or {}))


def load_config(path):
    with open(path, encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    systems = config["systems"]
    if len(systems) != 1:
        raise ValueError("The screening config names one system.")
    _name, system = next(iter(systems.items()))
    return config, system


def main(argv=None) -> None:
    """Write the ranking and the superposed product of the best candidate."""
    parser = argparse.ArgumentParser(description="Rank Claisen atom assignments")
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--rotations", type=int)
    args = parser.parse_args(argv)

    config, system = load_config(args.config)
    screening = config["screening"]
    seed = screening["seed"] if args.seed is None else args.seed
    rotations = screening["rotations"] if args.rotations is None else args.rotations
    calculator_spec = screening["calculator"]
    reference = read_con(system["reactant"])
    product = read_con(system["product"])
    calculator = build_calculator(calculator_spec)
    ranking = rank(reference, product, int(seed), int(rotations), calculator)
    ranking.versions = package_versions(calculator)
    report = Path(args.output)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        render(ranking, system["reactant"], system["product"], calculator_spec),
        encoding="utf-8",
    )
    write_con(
        ranking.candidates[0].aligned, report.with_name(report.stem + "_best.con")
    )


if __name__ == "__main__":
    main()
