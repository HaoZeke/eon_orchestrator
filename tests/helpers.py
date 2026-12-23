"""Runs of the workflow in the directory of a test."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PATHS = ("models", "endpoints", "neb", "idpp", "plots", "cache")

# Stands in for eonclient: keeps the configuration it is started with and
# writes the files the rules read. The job named by EON_UNCONVERGED ends at its
# iteration limit, which eonclient only tells in results.dat.
RECORDING_CLIENT = """#!/bin/sh
set -e
cp config.ini "$EON_RECORD/$$.ini"
job=$(sed -n 's/^job = //p' config.ini)
if [ "$job" = minimization ]; then
    cp pos.con min.con
    code=1 reason=FAIL_MAX_ITERATIONS
else
    cp reactant.con neb.con
    touch neb.dat
    code=2 reason=BAD_MAX_ITERATIONS
fi
if [ "$job" != "$EON_UNCONVERGED" ]; then
    code=0 reason=GOOD
fi
echo "$code termination_reason" > results.dat
echo "$reason termination_reason_text" >> results.dat
"""

needs_eonclient = pytest.mark.skipif(
    shutil.which("eonclient") is None,
    reason="needs eonclient: pixi run -e eon test",
)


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


def run_lj7(project, *targets, options=(), env=None):
    """Write `targets` of the LJ7 example."""
    return run_snakemake(
        project,
        *options,
        "--configfile", "examples/lj7_cluster/config.yaml",
        "--", *targets,
        env=env,
    )


def write_module(project, results="results"):
    """
    A workflow that takes its rules from this one, as in docs/orgmode/devnotes.org.

    It has a `model` section of its own, and writes below the directory `results`.
    """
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
                    "paths": {name: f"{results}/{name}" for name in PATHS},
                    "neb": {"optimization": {"images": 18}},
                },
            }
        )
    )
    return project / "Snakefile"
