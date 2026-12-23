# -*- mode: snakemake; -*-
"""
Runs of eonclient that have to converge.

eonclient exits with 0 when a job stops at its iteration limit, and writes its
files as usual. Only results.dat tells such a job from a converged one.
"""

import subprocess
from pathlib import Path

from eon_schema.jobs import results_dat_to_dict
from snakemake.exceptions import WorkflowError


def run_eonclient(directory, task, limit):
    """
    Run the job of directory/config.ini and check that it converged.

    `task` names the job in the error, and `limit` the setting that ends it.
    """
    subprocess.run(["eonclient"], cwd=directory, check=True)
    results = results_dat_to_dict((Path(directory) / "results.dat").read_text())
    # GOOD is 0 for minimizations and for bands, the other codes differ.
    if results.get("termination_reason") == 0:
        return
    reason = str(results.get("termination_reason_text", "no reason in results.dat"))
    hint = f", reached config {limit}" if "MAX_ITERATIONS" in reason else ""
    raise WorkflowError(f"{task} did not converge: {reason}{hint}")
