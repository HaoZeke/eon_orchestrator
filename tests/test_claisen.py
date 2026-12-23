"""The Claisen screening reads the shipped structures and ranks assignments."""

import importlib.util

import numpy as np
import pytest
from ase import Atoms
from ase.calculators.calculator import Calculator, all_changes
from ase.constraints import FixAtoms
from helpers import ROOT

EXAMPLE = ROOT / "examples" / "claisen"
REACTANT = EXAMPLE / "reactant.con"
PRODUCT = EXAMPLE / "product.con"
CHIRAL = np.array(
    [
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [0.2, 1.0, 0.0],
        [0.3, 0.2, 0.9],
    ]
)


def load_screen():
    """Load the example script as a module."""
    path = EXAMPLE / "screen_permutations.py"
    spec = importlib.util.spec_from_file_location("claisen_screen", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def screen():
    return load_screen()


def fixed_indices(atoms):
    """Indices held by FixAtoms constraints."""
    found = set()
    for constraint in atoms.constraints:
        if isinstance(constraint, FixAtoms):
            found.update(int(index) for index in np.asarray(constraint.index))
    return found


def test_con_round_trip_keeps_cell_masses_constraints_and_order(screen, tmp_path):
    for name in ("reactant.con", "product.con"):
        original = screen.read_con(EXAMPLE / name)
        path = tmp_path / name
        screen.write_con(original, path)
        restored = screen.read_con(path)
        assert restored.get_chemical_symbols() == original.get_chemical_symbols()
        assert np.array_equal(restored.positions, original.positions)
        assert np.array_equal(restored.get_masses(), original.get_masses())
        assert np.array_equal(restored.cell.array, original.cell.array)
        assert fixed_indices(restored) == fixed_indices(original)

    pinned = screen.read_con(REACTANT)
    pinned.set_constraint(FixAtoms(indices=[3, 7]))
    pinned_path = tmp_path / "pinned.con"
    screen.write_con(pinned, pinned_path)
    assert fixed_indices(screen.read_con(pinned_path)) == {3, 7}


def test_assignment_does_not_mix_elements(screen):
    reference = Atoms("CH", positions=[[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]])
    mobile = Atoms("HC", positions=[[0.1, 0.0, 0.0], [2.1, 0.0, 0.0]])
    permutation = screen.assign_by_element(reference, mobile)
    assert list(mobile[permutation].symbols) == ["C", "H"]


def test_assignment_ignores_a_common_translation(screen):
    reference = screen.read_con(REACTANT)
    product = screen.read_con(PRODUCT)
    moved = product.copy()
    moved.positions += np.array([30.0, -20.0, 10.0])
    assert np.array_equal(
        screen.assign_by_element(reference, product),
        screen.assign_by_element(reference, moved),
    )


def test_rotations_are_proper_and_repeatable(screen):
    first = screen.proper_rotations(9, 20)
    second = screen.proper_rotations(9, 20)
    assert first.shape == (20, 3, 3)
    assert np.array_equal(first, second)
    assert np.allclose(np.linalg.det(first), 1.0)


def test_rigid_motion_and_permutation_are_undone(screen):
    reference = screen.read_con(REACTANT)
    order = np.arange(len(reference))
    generator = np.random.default_rng(4)
    for atomic_number in np.unique(reference.numbers):
        indices = np.flatnonzero(reference.numbers == atomic_number)
        order[indices] = generator.permutation(indices)
    mobile = reference[order]
    rotation = screen.proper_rotations(5, 1)[0]
    centre = mobile.positions.mean(axis=0)
    mobile.positions[:] = (mobile.positions - centre) @ rotation + centre
    mobile.positions += np.array([4.0, -2.5, 0.7])
    mobile.set_pbc(True)
    found = screen.search(reference, mobile, seed=1, rotations=0)
    assert min(item.rmsd for item in found) < 1e-6


def test_a_reflection_is_not_a_match(screen):
    reference = Atoms("CHON", positions=CHIRAL)
    mirror = reference.copy()
    mirror.positions[:, 0] *= -1.0
    reflected = screen.search(reference, mirror, seed=1, rotations=4)
    assert min(item.rmsd for item in reflected) > 1e-6

    spun = reference.copy()
    rotation = screen.proper_rotations(3, 1)[0]
    spun.positions[:] = reference.positions @ rotation
    spun.positions += np.array([1.0, 2.0, -0.5])
    recovered = screen.search(reference, spun, seed=3, rotations=0)
    assert min(item.rmsd for item in recovered) < 1e-6


class SumOfPositions(Calculator):
    """Energy is the sum of coordinates, so each geometry has its own value."""

    implemented_properties = ["energy"]

    def __init__(self):
        super().__init__()
        self.positions = []

    def calculate(self, atoms=None, properties=("energy",), system_changes=all_changes):
        super().calculate(atoms, properties, system_changes)
        self.positions.append(np.array(self.atoms.positions))
        self.results = {"energy": float(np.sum(self.atoms.positions))}


def test_reactant_energy_is_evaluated_once(screen):
    reference = screen.read_con(REACTANT)
    product = screen.read_con(PRODUCT)
    calculator = SumOfPositions()
    ranking = screen.rank(
        reference, product, seed=1, rotations=3, calculator=calculator
    )
    reactant_hits = sum(
        np.array_equal(positions, reference.positions)
        for positions in calculator.positions
    )
    assert reactant_hits == 1
    assert len(calculator.positions) == 1 + len(ranking.candidates)


def parsed_rows(text):
    """Rows of the candidate table, after the header that names them."""
    lines = text.splitlines()
    header = "rank kind assignment rmsd_A midpoint_eV relative_eV"
    start = lines.index(header) + 1
    rows = []
    for line in lines[start:]:
        if not line.strip():
            continue
        rank, kind, assignment, rmsd, midpoint, relative = line.split()
        rows.append(
            {
                "rank": int(rank),
                "kind": kind,
                "assignment": tuple(int(index) for index in assignment.split(",")),
                "rmsd": float(rmsd),
                "midpoint": float(midpoint),
                "relative": float(relative),
            }
        )
    return rows


def test_same_seed_writes_the_same_bytes(screen, tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"
    screen.main(["--config", "examples/claisen/config.yaml", "--output", str(first)])
    screen.main(["--config", "examples/claisen/config.yaml", "--output", str(second)])
    assert first.read_bytes() == second.read_bytes()
    assert (tmp_path / "first_best.con").read_bytes() == (
        tmp_path / "second_best.con"
    ).read_bytes()


def test_shipped_structures_are_ranked_by_the_default_calculator(
    screen, tmp_path, monkeypatch
):
    monkeypatch.chdir(ROOT)
    report = tmp_path / "candidates.txt"
    screen.main(["--config", "examples/claisen/config.yaml", "--output", str(report)])
    text = report.read_text()
    lines = text.splitlines()
    assert "seed: 1" in lines
    assert "ranking: midpoint energy relative to the reactant" in lines
    assert "calculator: tblite.ase.TBLite" in lines
    assert "calculator_kwargs: method=GFN2-xTB verbosity=0" in lines
    for name in ("python:", "numpy:", "scipy:", "ase:", "rgpycrumbs:", "tblite:"):
        assert any(line.startswith(name) for line in lines)
    rows = parsed_rows(text)
    assert rows
    assert [row["rank"] for row in rows] == list(range(1, len(rows) + 1))
    assert [row["relative"] for row in rows] == sorted(row["relative"] for row in rows)
    reference = screen.read_con(REACTANT)
    product = screen.read_con(PRODUCT)
    for row in rows:
        permutation = np.array(row["assignment"])
        assert list(product[permutation].symbols) == list(reference.symbols)
        assert len(set(permutation.tolist())) == len(reference)
