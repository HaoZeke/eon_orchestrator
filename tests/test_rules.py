"""The rules around the potential: what they keep, remove and refuse."""

import re

import numpy as np
import pytest
from ase import Atoms
from ase.io import read, write
from helpers import (
    PATHS,
    ROOT,
    needs_eonclient,
    run_lj7,
    run_snakemake,
    snakemake,
    write_module,
)
from matplotlib.image import imread
from rgpycrumbs.geom.api.alignment import ira_mod

PLOTS = {
    "plot_neb_1d_path": "1D_path.png",
    "plot_neb_1d_index": "1D_index.png",
    "plot_neb_2d_rmsd": "2D_rmsd.png",
}

CLEANED = {
    "clean": set(PATHS),
    "clean_models": {"models"},
    "clean_neb": {"neb", "idpp", "plots", "cache"},
}

# Job of eOn -> file of the rule that runs it, and what the workflow has to say
# when the job stops at its limit.
UNCONVERGED = {
    "minimization": (
        "results/endpoints/hcn_isom/reactant_minimized.con",
        "The minimization of the reactant of hcn_isom did not converge: "
        "FAIL_MAX_ITERATIONS, reached config neb.minimization.max_iterations = 2000",
    ),
    "nudged_elastic_band": (
        "results/neb/hcn_isom/results.dat",
        "The band of hcn_isom did not converge: "
        "BAD_MAX_ITERATIONS, reached config neb.optimization.max_iterations = 1000",
    ),
}


def write_results(directory):
    for name in PATHS:
        path = directory / name / "hcn_isom.pt"
        path.parent.mkdir(parents=True)
        path.write_text("")


def results_left(directory):
    return {path.parent.name for path in directory.glob("*/*.pt")}


def write_band(directory, images=7):
    """
    Files of run_neb for a band between the end points of the LJ7 example.

    The images are on a straight line, and their energies on a parabola with a
    barrier of 1.
    """
    start, end = (
        read(ROOT / "examples" / "lj7_cluster" / f"{name}.xyz")
        for name in ("reactant", "product")
    )
    for atoms in (start, end):
        atoms.set_cell([25, 25, 25])
        atoms.center()
    step = end.positions - start.positions
    length = np.linalg.norm(step)
    band = []
    rows = ["img    rxn_coord       energy       f_para"]
    for i, x in enumerate(np.linspace(0, 1, images)):
        image = start.copy()
        image.positions += x * step
        band.append(image)
        energy = 4 * x * (1 - x)
        slope = 4 * (1 - 2 * x) / length
        rows.append(f"{i:3d} {x * length:12.6f} {energy:12.6f} {-slope:12.6f}")
    directory.mkdir(parents=True)
    write(directory / "neb.con", band, format="eon")
    write(directory / "neb_path_000.con", band, format="eon")
    (directory / "neb_000.dat").write_text("\n".join(rows) + "\n")


def draw_plots(project):
    """Run the plot rules on the band in results/neb/lj7_cluster."""
    plots = [f"results/plots/lj7_cluster/{name}" for name in PLOTS.values()]
    return run_lj7(project, *plots, options=["--allowed-rules", *PLOTS])


@pytest.mark.skipif(ira_mod is not None, reason="the IRA library is installed")
@pytest.mark.parametrize("use_ira", [True, False])
def test_missing_ira_library_is_reported(use_ira, project):
    # The LJ7 example turns the alignment off.
    options = ["--config", "systems={lj7_cluster: {use_ira: true}}"] if use_ira else []
    target = "results/endpoints/lj7_cluster/product_pre_aligned.con"
    run = run_lj7(project, target, options=options)
    assert run.returncode == 0, run.stdout
    assert ("WARNING: use_ira is true" in run.stdout) == use_ira


@pytest.mark.parametrize("job", UNCONVERGED)
def test_job_at_its_iteration_limit_stops_the_workflow(job, project, recording_client):
    target, message = UNCONVERGED[job]
    run = snakemake(
        project,
        {"type": "lj"},
        target,
        env={**recording_client, "EON_UNCONVERGED": job},
    )
    assert run.returncode != 0
    assert message in run.stdout
    assert not (project / target).exists()


@needs_eonclient
@pytest.mark.parametrize("job", UNCONVERGED)
def test_eonclient_stops_the_workflow_at_its_iteration_limit(job, project):
    """eonclient names its limit in results.dat as the stand-in does."""
    target, message = UNCONVERGED[job]
    limit = re.search(r"config neb\.(\w+)\.max_iterations = \d+", message)
    run = snakemake(
        project,
        {"type": "lj"},
        target,
        "--config", f"neb={{{limit.group(1)}: {{max_iterations: 1}}}}",
    )
    assert run.returncode != 0
    assert re.sub(r"\d+$", "1", message) in run.stdout
    assert not (project / target).exists()


def test_new_band_replaces_all_iterations_of_the_old_one(project, recording_client):
    directory = project / "results" / "neb" / "hcn_isom"
    directory.mkdir(parents=True)
    for name in ("neb_099.dat", "neb_path_099.con"):
        (directory / name).write_text("iteration of a longer run")
    run = snakemake(
        project,
        {"type": "lj"},
        "results/neb/hcn_isom/results.dat",
        env=recording_client,
    )
    assert run.returncode == 0, run.stdout
    assert not list(directory.glob("neb_*099*"))


@pytest.mark.parametrize(
    "target",
    [
        "results/endpoints/lj7_cluster/product.con",
        "results/neb/lj7_cluster/results.dat",
        "results/plots/lj7_cluster/.neb_plots.done",
        "results/cache/lj7_cluster/.validation_done",
        "results/cache/lj7_cluster/collision_report.txt",
    ],
)
def test_one_stage_of_a_system_is_a_target(target, project):
    """The targets that README.org names, for the system lj7_cluster."""
    run = run_lj7(project, target, options=["--dry-run"])
    assert run.returncode == 0, run.stdout


def test_every_image_of_the_idpp_path_is_checked(project, recording_client):
    results = project / "results"
    run = run_lj7(
        project,
        "results/cache/lj7_cluster/collision_report.txt",
        "results/cache/lj7_cluster/.validation_done",
        env=recording_client,
    )
    assert run.returncode == 0, run.stdout
    names = [f"{i:02d}" for i in range(12)]
    written = (results / "idpp/lj7_cluster/path").glob("*.con")
    assert sorted(path.stem for path in written) == names
    readable = (results / "cache/lj7_cluster/validation").glob("*.xyz")
    assert sorted(path.stem for path in readable) == names
    report = (results / "cache/lj7_cluster/collision_report.txt").read_text()
    assert "Images checked: 12" in report


def test_collision_report_names_the_pairs_that_are_too_close(project):
    path = project / "results" / "idpp" / "lj7_cluster" / "path"
    path.mkdir(parents=True)
    # Pairs of atoms at a distance along one axis, 5 apart from each other.
    pairs = {
        "HH": (0.49, 0.51),
        "CO": (0.79, 0.81),
        "HC": (0.39, 0.41),
        "NN": (0.30, 1.10),
    }
    for i in range(12):
        image = Atoms(cell=[25, 25, 25])
        for row, (symbols, distances) in enumerate(pairs.items()):
            distance = distances[0] if i == 5 else distances[1]
            image += Atoms(symbols, [[5, 5 * row, 0], [5 + distance, 5 * row, 0]])
        write(path / f"{i:02d}.con", image, format="eon")

    report = "results/cache/lj7_cluster/collision_report.txt"
    run = run_lj7(project, report, options=["--allowed-rules", "check_path_collisions"])
    assert run.returncode == 0, run.stdout
    text = (project / report).read_text()
    assert {line.strip() for line in text.splitlines() if ".con - " in line} == {
        "WARNING: results/idpp/lj7_cluster/path/05.con - H-H at 0.490 Å",
        "WARNING: results/idpp/lj7_cluster/path/05.con - C-O at 0.790 Å",
        "SEVERE: results/idpp/lj7_cluster/path/05.con - H-C at 0.390 Å",
        "SEVERE: results/idpp/lj7_cluster/path/05.con - N-N at 0.300 Å",
    }


def test_plots_of_a_band_are_drawn(project):
    write_band(project / "results" / "neb" / "lj7_cluster")
    run = draw_plots(project)
    assert run.returncode == 0, run.stdout
    for name in PLOTS.values():
        image = imread(project / "results" / "plots" / "lj7_cluster" / name)
        assert image.std() > 0, f"{name} is empty"


def test_failed_landscape_stops_the_workflow(project):
    band = project / "results" / "neb" / "lj7_cluster"
    write_band(band)
    (band / "neb_path_000.con").write_text("no band")
    run = draw_plots(project)
    assert run.returncode != 0
    assert "Error in rule plot_neb_2d_rmsd" in run.stdout
    assert not (project / "results/plots/lj7_cluster/2D_rmsd.png").exists()


@pytest.mark.parametrize("rule", CLEANED)
def test_clean_rule_removes_its_results(rule, project):
    write_results(project / "results")
    run = run_snakemake(project, rule)
    assert run.returncode == 0, run.stdout
    assert results_left(project / "results") == set(PATHS) - CLEANED[rule]


@pytest.mark.parametrize("rule", CLEANED)
def test_clean_rule_of_a_module_removes_its_own_results(rule, project):
    write_results(project / "results")
    write_results(project / "bands")
    run = run_snakemake(
        project, f"neb_{rule}", snakefile=write_module(project, results="bands")
    )
    assert run.returncode == 0, run.stdout
    assert results_left(project / "results") == set(PATHS)
    assert results_left(project / "bands") == set(PATHS) - CLEANED[rule]
