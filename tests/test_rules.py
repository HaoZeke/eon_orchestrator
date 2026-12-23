"""The rules around the potential: what they keep, remove and refuse."""

import re

import pytest
from helpers import PATHS, needs_eonclient, run_snakemake, snakemake, write_module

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
