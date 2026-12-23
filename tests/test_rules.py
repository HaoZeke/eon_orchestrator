"""The rules around the potential: what they keep, remove and refuse."""

import pytest
from helpers import PATHS, run_snakemake, write_module

CLEANED = {
    "clean": set(PATHS),
    "clean_models": {"models"},
    "clean_neb": {"neb", "idpp", "plots", "cache"},
}


def write_results(directory):
    for name in PATHS:
        path = directory / name / "hcn_isom.pt"
        path.parent.mkdir(parents=True)
        path.write_text("")


def results_left(directory):
    return {path.parent.name for path in directory.glob("*/*.pt")}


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
