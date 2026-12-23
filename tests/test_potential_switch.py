"""config['model'] selects the potential for every rule that evaluates one."""

import os
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from ase.calculators.lj import LennardJones
from ase.io import read, write
from eon_schema.config import read_ini
from snakemake.exceptions import WorkflowError

ROOT = Path(__file__).resolve().parents[1]
POTENTIAL_SMK = ROOT / "workflow" / "rules" / "potential.smk"

# model section -> eOn sections every rule has to write, and the model file.
# The paths of model files are relative to the working directory here and
# absolute in config.ini.
SELECTIONS = {
    "pet-mad": (
        {"type": "pet-mad", "version": "v1.1.0"},
        {"Potential": {"potential": "metatomic"}, "Metatomic": {"device": "cpu"}},
        "results/models/pet-mad-v1.1.0.pt",
    ),
    "pet-mad-xs": (
        {"type": "pet-mad-xs", "version": "v1.5.0"},
        {"Potential": {"potential": "metatomic"}, "Metatomic": {"device": "cpu"}},
        "results/models/pet-mad-xs-v1.5.0.pt",
    ),
    "pet-mad-s": (
        {"type": "pet-mad-s", "version": "v1.5.0", "name": "pet-mad-s-v1.5.0"},
        {"Potential": {"potential": "metatomic"}, "Metatomic": {"device": "cpu"}},
        "results/models/pet-mad-s-v1.5.0.pt",
    ),
    "pet-mad-m": (
        {"type": "pet-mad-m", "version": "v1.6.0"},
        {"Potential": {"potential": "metatomic"}, "Metatomic": {"device": "cpu"}},
        "results/models/pet-mad-m-v1.6.0.pt",
    ),
    "upet": (
        {"type": "upet", "name": "pet-omad-xs-v1.0.0"},
        {"Potential": {"potential": "metatomic"}, "Metatomic": {"device": "cpu"}},
        "results/models/pet-omad-xs-v1.0.0.pt",
    ),
    "metatomic": (
        {
            "type": "metatomic",
            "path": "own/model.pt",
            "options": {"variant_base": "pbesol", "check_consistency": True},
        },
        {
            "Potential": {"potential": "metatomic"},
            "Metatomic": {
                "device": "cpu",
                "variant_base": "pbesol",
                "check_consistency": True,
            },
        },
        "own/model.pt",
    ),
    "xtb": (
        {"type": "xtb"},
        {"Potential": {"potential": "xtb"}, "XTBPot": {"paramset": "GFN2xTB"}},
        None,
    ),
    "xtb-options": (
        {"type": "xtb", "options": {"paramset": "GFN1xTB", "charge": -1}},
        {
            "Potential": {"potential": "xtb"},
            "XTBPot": {"paramset": "GFN1xTB", "charge": -1.0},
        },
        None,
    ),
    "lj": (
        {"type": "lj"},
        {"Potential": {"potential": "lj"}},
        None,
    ),
}

# model section -> what the message has to name.
REFUSALS = {
    "unknown type": (
        {"type": "pet-mda", "version": "v1.1.0"},
        ["model.type", "'pet-mda'", "pet-mad", "upet", "metatomic", "xtb", "lj"],
    ),
    "no type": ({"version": "v1.1.0"}, ["model.type", "pet-mad", "xtb", "lj"]),
    "two types": ({"type": ["xtb", "lj"]}, ["model.type", "['xtb', 'lj']", "pet-mad"]),
    "not a section": ("xtb", ["model is 'xtb'", "type"]),
    "options not a section": (
        {"type": "xtb", "options": "GFN2xTB"},
        ["model.options is 'GFN2xTB'"],
    ),
    "unknown key": (
        {"type": "xtb", "paramset": "GFN2xTB"},
        ["'paramset'", "options"],
    ),
    "no version": ({"type": "pet-mad"}, ["model.version", "v1.5.0"]),
    "version without v": (
        {"type": "pet-mad-s", "version": 1.5},
        ["model.version", "1.5", "v1.5.0"],
    ),
    "name of another model": (
        {"type": "pet-mad-xs", "version": "v1.5.0", "name": "pet-mad-s-v1.5.0"},
        ["model.name", "pet-mad-s-v1.5.0", "pet-mad-xs-v1.5.0", "upet"],
    ),
    "upet without name": (
        {"type": "upet", "version": "v1.5.0"},
        ["model.name", "lab-cosmo/upet"],
    ),
    "metatomic without path": ({"type": "metatomic"}, ["model.path"]),
    "unknown option": (
        {"type": "xtb", "options": {"parameters": "GFN2xTB"}},
        ["'parameters'", "paramset", "charge"],
    ),
    "option value": (
        {"type": "xtb", "options": {"paramset": "GFN3xTB"}},
        ["model.options.paramset", "GFN3xTB", "GFN1xTB", "GFN2xTB"],
    ),
    "options of a potential without any": (
        {"type": "lj", "options": {"sigma": 3.4}},
        ["'sigma'", "lj"],
    ),
    "option set elsewhere": (
        {"type": "metatomic", "path": "m.pt", "options": {"device": "cuda"}},
        ["'device'", "compute.device"],
    ),
}

# Stands in for eonclient: keeps the configuration it is started with and
# writes the files the rules declare.
RECORDING_CLIENT = """#!/bin/sh
set -e
cp config.ini "$EON_RECORD/$$.ini"
if grep -q '^job = minimization' config.ini; then
    cp pos.con min.con
else
    cp reactant.con neb.con
    touch results.dat neb.dat
fi
"""


needs_eonclient = pytest.mark.skipif(
    shutil.which("eonclient") is None,
    reason="needs eonclient: pixi run -e eon test",
)


def resolve(model):
    config = {
        "model": model,
        "compute": {"device": "cpu"},
        "paths": {"models": "results/models"},
    }
    return runpy.run_path(str(POTENTIAL_SMK), {"config": config})["POTENTIAL"]


@pytest.fixture
def project(tmp_path):
    """A working directory with the shipped configuration and the HCN example."""
    shutil.copytree(ROOT / "config", tmp_path / "config")
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    return tmp_path


@pytest.fixture
def recording_client(project):
    """Environment that runs RECORDING_CLIENT instead of eonclient."""
    client = project / "bin" / "eonclient"
    client.parent.mkdir()
    client.write_text(RECORDING_CLIENT)
    client.chmod(0o755)
    record = project / "record"
    record.mkdir()
    return {
        "PATH": f"{client.parent}{os.pathsep}{os.environ['PATH']}",
        "EON_RECORD": str(record),
    }


def run_snakemake(project, *args, snakefile=ROOT / "workflow" / "Snakefile", env=None):
    return subprocess.run(
        [
            sys.executable, "-m", "snakemake", "--cores", "1",
            "--snakefile", str(snakefile),
            "--directory", str(project),
            *args,
        ],
        cwd=project,
        env={**os.environ, **(env or {})},
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


def snakemake(project, model, *args, env=None):
    """Run the HCN example with another model section."""
    (project / "model.yaml").write_text(yaml.safe_dump({"model": model}))
    return run_snakemake(
        project,
        *args,
        "--configfile", "examples/hcn_isom/config.yaml", "model.yaml",
        env=env,
    )


def planned_rules(run):
    """First words of a dry run's output, which hold the names of its rules."""
    return {line.split()[0] for line in run.stdout.splitlines() if line.split()}


def band(directory):
    """Images of a finished NEB, their energies relative to the first, and its energy."""
    values = {}
    for line in (directory / "results.dat").read_text().splitlines():
        fields = line.split()
        if len(fields) == 2:
            values[fields[1]] = fields[0]
    images = read(directory / "neb.con", index=":", format="eon")
    energies = [float(values[f"image{i}_energy"]) for i in range(len(images))]
    return images, energies, float(values["energy_reference"])


@pytest.mark.parametrize("case", SELECTIONS)
def test_type_selects_potential_and_model_file(case):
    model, sections, model_file = SELECTIONS[case]
    potential = resolve(model)
    assert potential["sections"] == sections
    assert potential["file"] == model_file


@pytest.mark.parametrize("case", REFUSALS)
def test_invalid_selection_is_refused(case):
    model, named = REFUSALS[case]
    with pytest.raises(WorkflowError) as error:
        resolve(model)
    for text in named:
        assert text in str(error.value)


@pytest.mark.parametrize("case", SELECTIONS)
def test_every_rule_writes_the_selected_potential(case, project, recording_client):
    model, sections, model_file = SELECTIONS[case]
    if model_file:
        path = project / model_file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")

    run = snakemake(
        project, model, "results/neb/hcn_isom/results.dat", env=recording_client
    )
    assert run.returncode == 0, run.stdout

    written = [read_ini(path) for path in (project / "record").glob("*.ini")]
    jobs = sorted(ini["Main"]["job"] for ini in written)
    assert jobs == ["minimization", "minimization", "nudged_elastic_band"]

    expected = {title: dict(keys) for title, keys in sections.items()}
    for ini in written:
        if model_file:
            # Minimization runs in a shadow directory, which links the model.
            written_path = Path(ini["Metatomic"].pop("model_path"))
            assert written_path.is_absolute()
            assert written_path.parts[-2:] == Path(model_file).parts[-2:]
        for title, keys in expected.items():
            assert ini[title] == {
                key: str(value).lower() if isinstance(value, bool) else str(value)
                for key, value in keys.items()
            }
        others = {"Metatomic", "XTBPot"} - set(expected)
        assert not others & set(ini)


@pytest.mark.parametrize(
    ("case", "rules"),
    [
        ("pet-mad", {"download_petmad_ckpt", "convert_ckpt_to_pt"}),
        ("pet-mad-xs", {"get_upet_model"}),
        ("upet", {"get_upet_model"}),
        ("xtb", set()),
        ("lj", set()),
    ],
)
def test_only_the_selected_model_is_retrieved(case, rules, project):
    run = snakemake(project, SELECTIONS[case][0], "--dry-run")
    assert run.returncode == 0, run.stdout
    retrieval = {"download_petmad_ckpt", "convert_ckpt_to_pt", "get_upet_model"}
    planned = planned_rules(run)
    assert planned & retrieval == rules
    assert {"minimize_endpoints", "run_neb"} <= planned


def test_missing_own_model_is_reported(project):
    run = snakemake(project, SELECTIONS["metatomic"][0], "--dry-run")
    assert run.returncode != 0
    assert "own/model.pt" in run.stdout


def test_workflow_stops_on_unknown_type(project):
    run = snakemake(project, {"type": "pet-mda"}, "--dry-run")
    assert run.returncode != 0
    assert "unknown potential 'pet-mda'" in run.stdout
    assert "minimize_endpoints" not in run.stdout


def test_changed_potential_reruns_every_rule(project, recording_client):
    target = "results/neb/hcn_isom/results.dat"
    first = snakemake(project, {"type": "lj"}, target, env=recording_client)
    assert first.returncode == 0, first.stdout

    same = snakemake(project, {"type": "lj"}, target, "--dry-run")
    assert "Nothing to be done" in same.stdout
    options = {"type": "xtb", "options": {"charge": 0}}
    other = snakemake(project, options, target, "--dry-run")
    assert {"minimize_endpoints", "run_neb"} <= planned_rules(other)


@pytest.mark.parametrize(
    "example",
    sorted(path.parent.name for path in (ROOT / "examples").glob("*/config.yaml")),
)
def test_example_plans(example, project):
    run = run_snakemake(
        project, "--dry-run", "--configfile", f"examples/{example}/config.yaml"
    )
    assert run.returncode == 0, run.stdout
    assert "run_neb" in planned_rules(run)


def test_module_reads_its_own_model_section(project, recording_client):
    """The module of docs/orgmode/devnotes.org takes `model` from config["neb"]."""
    (project / "Snakefile").write_text(
        f"""
configfile: "module.yaml"

module neb_orchestrator:
    snakefile: "{ROOT / 'workflow' / 'Snakefile'}"
    config: config["neb"]

use rule * from neb_orchestrator as neb_*
"""
    )
    (project / "module.yaml").write_text(
        yaml.safe_dump(
            {
                "model": {"type": "of another workflow"},
                "neb": {
                    "systems": {
                        "hcn_isom": {
                            "reactant": "examples/hcn_isom/hcn.con",
                            "product": "examples/hcn_isom/hnc.con",
                            "use_ira": True,
                        }
                    },
                    "model": {"type": "xtb"},
                    "compute": {"device": "cpu"},
                    "paths": {
                        name: f"results/{name}"
                        for name in (
                            "models", "endpoints", "neb", "idpp", "plots", "cache"
                        )
                    },
                    "neb": {"optimization": {"images": 18}},
                },
            }
        )
    )
    run = run_snakemake(
        project,
        "results/neb/hcn_isom/results.dat",
        snakefile=project / "Snakefile",
        env=recording_client,
    )
    assert run.returncode == 0, run.stdout
    written = [read_ini(path) for path in (project / "record").glob("*.ini")]
    assert [ini["Potential"]["potential"] for ini in written] == ["xtb"] * 3


@needs_eonclient
def test_lj_example_finds_the_saddle_point(project):
    run = run_snakemake(
        project,
        "results/neb/lj7_cluster/results.dat",
        "--configfile", "examples/lj7_cluster/config.yaml",
    )
    assert run.returncode == 0, run.stdout
    images, energies, reference = band(project / "results" / "neb" / "lj7_cluster")

    # ASE's potential is the same: both shift every pair to zero at the cutoff
    # of 15, 7.4e-6 for the 21 pairs. results.dat has six decimals, so each of
    # the two terms is off by up to 5e-7.
    calculator = LennardJones(epsilon=1.0, sigma=1.0, rc=15.0)
    for image, energy in zip(images, energies):
        assert reference + energy == pytest.approx(
            calculator.get_potential_energy(image), abs=1e-6
        )

    # Stationary points of LJ7 from an eigenvector-following search on the bare
    # potential, and the smallest curvature at each of them.
    reactant, product, saddle = -16.505384, -15.935043, -15.444734
    k_reactant, k_product, k_saddle = 34.6, 30.6, 10.0
    # Every run stops below this norm of the force F. The energy of a structure
    # is then within F^2 / 2k of the stationary point, to second order.
    force = 0.0514221

    def bound(k, k_other):
        return force**2 / 2 * (1 / k + 1 / k_other)

    assert max(energies) == pytest.approx(
        saddle - reactant, abs=bound(k_saddle, k_reactant)
    )
    assert energies[-1] == pytest.approx(
        product - reactant, abs=bound(k_product, k_reactant)
    )


@needs_eonclient
@pytest.mark.skipif(shutil.which("xtb") is None, reason="needs the xtb program")
def test_xtb_energies_are_those_of_the_xtb_program(project):
    run = snakemake(project, {"type": "xtb"}, "results/neb/hcn_isom/results.dat")
    assert run.returncode == 0, run.stdout
    images, energies, _ = band(project / "results" / "neb" / "hcn_isom")

    def hartree(atoms):
        write(project / "image.xyz", atoms, format="xyz")
        out = subprocess.run(
            ["xtb", "image.xyz", "--gfn", "2", "--sp", "--etemp", "0"],
            cwd=project, check=True, capture_output=True, text=True,
        ).stdout
        return float(re.search(r"TOTAL ENERGY\s+(\S+) Eh", out).group(1))

    top = energies.index(max(energies))
    assert 0 < top < len(images) - 1
    start = hartree(images[0])
    # Both codes stop the self-consistency at a change of 1e-6 Eh in the energy.
    ev = 27.211386
    for i in (top, -1):
        expected = (hartree(images[i]) - start) * ev
        assert energies[i] == pytest.approx(expected, abs=2 * 1e-6 * ev)
