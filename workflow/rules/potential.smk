# -*- mode: snakemake; -*-
"""
Potential selection from config['model'].

`model.type` names the potential for every rule that evaluates energies and
forces (minimize_endpoints and run_neb). This file turns the `model` section
into the eOn sections those rules write and the model file they depend on, so no
rule names a potential itself.

The sections are written by rgpycrumbs' write_eon_config. Potential names,
option names and option values are checked against the eon-schema models. A
`model` section that does not select a potential stops the workflow while it is
read, before any job starts.
"""

import re
from collections.abc import Mapping
from pathlib import Path

from eon_schema.config import (
    MODEL_INI_SECTION,
    Metatomic,
    PotentialConfig,
    XTBPot,
)
from pydantic import ValidationError
from snakemake.exceptions import WorkflowError


# model.type -> (eOn potential, source of its model file)
#
# Sources, retrieved in get_model.smk:
#   pet-mad  release `version` of huggingface.co/lab-cosmo/pet-mad
#   upet     checkpoint of huggingface.co/lab-cosmo/upet
#   path     exported model of the user, at model.path
#   None     potential compiled into eOn, no model file
POTENTIALS = {
    "pet-mad": ("metatomic", "pet-mad"),
    "pet-mad-xs": ("metatomic", "upet"),
    "pet-mad-s": ("metatomic", "upet"),
    "pet-mad-m": ("metatomic", "upet"),
    "upet": ("metatomic", "upet"),
    "metatomic": ("metatomic", "path"),
    "xtb": ("xtb", None),
    "lj": ("lj", None),
}

# eOn potential -> eon-schema model of its own section, which checks
# model.options. eOn reads no options for lj.
OPTIONS = {"metatomic": Metatomic, "xtb": XTBPot}

# Options set unless model.options sets them. eOn's default for xtb is GFNFF, a
# force field that takes its bonds from the first structure it sees
# (https://doi.org/10.1002/anie.202004239), so no bond can form along a path.
# GFN2-xTB (https://doi.org/10.1021/acs.jctc.8b01176) is a self-consistent
# electronic structure method without that limit.
DEFAULTS = {"xtb": {"paramset": "GFN2xTB"}}

# Options that other parts of the configuration set.
SET_ELSEWHERE = {"model_path": "model.path", "device": "compute.device"}

MODEL_KEYS = ("type", "version", "name", "path", "options")


def checkpoint_name(kind, model):
    """
    Name of the checkpoint behind a downloaded model, without its suffix.

    The PET-MAD types are named by their release, `{type}-{version}`. `upet`
    covers every other checkpoint of the repository and takes `name` as it is.
    """
    name = model.get("name")
    if kind == "upet":
        if not name:
            raise WorkflowError(
                "config model.name is missing: type 'upet' needs the name of a "
                "checkpoint in huggingface.co/lab-cosmo/upet (models/NAME.ckpt), "
                "for example pet-omad-xs-v1.0.0"
            )
        return str(name)

    version = str(model.get("version", ""))
    if not re.fullmatch(r"v\d+\.\d+\.\d+", version):
        raise WorkflowError(
            f"config model.version is {version!r}: type {kind!r} needs the version "
            "of a release, for example v1.5.0"
        )
    released = f"{kind}-{version}"
    if name and name != released:
        raise WorkflowError(
            f"config model.name is {name!r}, but type {kind!r} and version "
            f"{version!r} select {released!r}. Remove model.name, or use type "
            "'upet' to select a checkpoint by its name"
        )
    return released


def potential_options(kind, model):
    """model.options for the potential's own section, checked and typed."""
    given = model.get("options") or {}
    if not isinstance(given, Mapping):
        raise WorkflowError(
            f"config model.options is {given!r}, it has to map options to values"
        )
    potential, _ = POTENTIALS[kind]
    schema = OPTIONS.get(potential)
    known = [
        key for key in (schema.model_fields if schema else ()) if key not in SET_ELSEWHERE
    ]
    for key in given:
        if key in known:
            continue
        if schema is Metatomic and key in SET_ELSEWHERE:
            raise WorkflowError(
                f"config model.options sets {key!r}: set {SET_ELSEWHERE[key]} instead"
            )
        raise WorkflowError(
            f"config model.options has the unknown option {key!r}: type {kind!r} "
            f"takes {', '.join(known) or 'no options'}"
        )
    if schema is None:
        return {}
    try:
        options = schema(**{**DEFAULTS.get(potential, {}), **given})
    except ValidationError as error:
        raise WorkflowError(
            f"config model.options does not fit type {kind!r}:\n"
            + "\n".join(
                f"  model.options.{'.'.join(map(str, issue['loc']))} is "
                f"{issue['input']!r}: {issue['msg']}"
                for issue in error.errors()
            )
        ) from error
    return options.model_dump(exclude_unset=True)


def resolve_potential(config):
    """
    Resolve config['model'] to the potential the rules run.

    Returns
    -------
    dict
        source : where the model file comes from, see POTENTIALS
        name : name of the downloaded checkpoint, None without a download
        file : model file the rules depend on, None without one
        sections : eOn sections that select and configure the potential,
            complete except for the absolute path of the model file, which
            potential_sections adds inside a job
    """
    model = config.get("model") or {}
    if not isinstance(model, Mapping):
        raise WorkflowError(
            f"config model is {model!r}, it has to be a section with a type"
        )
    kind = model.get("type")
    if not isinstance(kind, str) or kind not in POTENTIALS:
        raise WorkflowError(
            f"config model.type: unknown potential {kind!r}, choose one of "
            + ", ".join(POTENTIALS)
        )
    unknown = [key for key in model if key not in MODEL_KEYS]
    if unknown:
        raise WorkflowError(
            f"config model has the unknown key {', '.join(map(repr, unknown))}: it "
            f"takes {', '.join(MODEL_KEYS)}, and the settings of the potential "
            "belong in model.options"
        )

    potential, source = POTENTIALS[kind]
    name = file = None
    if source == "path":
        file = model.get("path")
        if not file:
            raise WorkflowError(
                f"config model.path is missing: type {kind!r} needs the path of an "
                "exported model (.pt)"
            )
    elif source:
        name = checkpoint_name(kind, model)
        file = f"{config['paths']['models']}/{name}.pt"

    options = potential_options(kind, model)
    if potential == "metatomic":
        options = {"device": config["compute"]["device"], **options}
    sections = {
        "Potential": {"potential": PotentialConfig(potential=potential).potential}
    }
    if options:
        sections[MODEL_INI_SECTION[OPTIONS[potential].__name__]] = options
    return {"source": source, "name": name, "file": file, "sections": sections}


def potential_sections(sections, model_file):
    """
    eOn sections of the selected potential for one job.

    eonclient does not run in the directory of the workflow, so config.ini gets
    the absolute path of the model file.
    """
    sections = {title: dict(options) for title, options in sections.items()}
    if model_file:
        sections["Metatomic"]["model_path"] = str(Path(model_file).absolute())
    return sections


POTENTIAL = resolve_potential(config)
