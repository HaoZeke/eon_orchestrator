=========
Changelog
=========

    :Date: 2026-03-13


1 Changelog
-----------

All notable changes to NEB Orchestrator are documented in this file.

The format is based on `Keep a Changelog <https://keepachangelog.com/en/1.1.0/>`_,
and this project adheres to `Semantic Versioning <https://semver.org/spec/v2.0.0.html>`_.

2 [Unreleased]
--------------

2.1 Added
~~~~~~~~~

- Initial workflow structure with modular Snakemake rules

- PET-MAD/uPET model retrieval from HuggingFace

- IRA alignment for endpoint preparation

- CI-NEB optimization with energy-weighted springs

- MMF refinement at climbing image

- 1D and 2D visualization with rgpycrumbs

- Example HCN isomerization system

- GitHub Actions CI/CD workflows

- Sphinx documentation with Shibuya theme

- ``model.type`` selects the potential of every rule: PET-MAD (``pet-mad``,
  ``pet-mad-xs``, ``pet-mad-s``, ``pet-mad-m``), any other ``lab-cosmo/upet`` checkpoint
  (``upet``), your own exported model (``metatomic``), GFN-xTB (``xtb``) and
  Lennard-Jones (``lj``)

- ``model.options`` sets the options of the potential, checked by eon-schema

- Example LJ7 cluster rearrangement, which needs no model download

- Tests of the potential selection (``pixi run test``)

2.2 Changed
~~~~~~~~~~~

- An unknown ``model.type``, a missing ``version``, ``name`` or ``path`` and a wrong
  option stop the workflow before any job starts. ``model.type`` had no effect
  before, ``model.name`` selected the model.

- ``model.name`` is only read by ``upet``. The PET-MAD types follow from ``type`` and
  ``version``, and a ``name`` that contradicts them is an error.

- A changed potential reruns the minimizations and the NEB

- eOn 2.15 replaces 2.12, whose ``lj`` energies depend on uninitialized memory

- metatrain stays below 2026.3, because eOn 2.15 aborts on the models of later
  releases

2.3 Deprecated
~~~~~~~~~~~~~~

- None yet

2.4 Removed
~~~~~~~~~~~

- None yet

2.5 Fixed
~~~~~~~~~

- The model conversion no longer moves every ``.pt`` file of the working directory

- Expected barrier of the HCN example, 2.46 eV with PET-MAD-XS v1.5.0

2.6 Security
~~~~~~~~~~~~

- None yet

3 [0.1.0] - 2026-03-13
----------------------

3.1 Added
~~~~~~~~~

- Initial release

- Core workflow orchestration

- Seven modular rule files

- Six conda environment specifications

- Comprehensive configuration with defaults

- Tutorial documentation (Diataxis structure)

- Reference documentation

- Example system (HCN isomerization)

4 Version History
-----------------

.. table::

    +---------+------------+-----------------+
    | Version |       Date | Description     |
    +=========+============+=================+
    |   0.1.0 | 2026-03-13 | Initial release |
    +---------+------------+-----------------+

5 Upcoming Features (Roadmap)
-----------------------------

5.1 Planned for v0.2.0
~~~~~~~~~~~~~~~~~~~~~~

- DFT single-point validation step

- Multiple model ensemble support

- Descriptor-based extrapolation detection

- Additional example systems

- Performance benchmarks

5.2 Under Consideration
~~~~~~~~~~~~~~~~~~~~~~~

- QM/MM support for enzymatic systems

- Surface reaction templates

- Automated parameter tuning

- MLflow experiment tracking integration

- Real-time workflow monitoring dashboard

6 Migration Guide
-----------------

6.1 From v0.1.0 to v0.2.0 (Planned)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

No breaking changes expected. New features will be additive.

7 Contributors
--------------

- Built on eOn (`https://eondocs.org <https://eondocs.org>`_)

- Uses PET-MAD (`https://huggingface.co/lab-cosmo/pet-mad <https://huggingface.co/lab-cosmo/pet-mad>`_)

- Visualization with rgpycrumbs
