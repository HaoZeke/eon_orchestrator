=========
Changelog
=========

    :Author: Rohit Goswami
    :Date: 2026-12-23


1 Changelog
-----------

All notable changes to NEB Orchestrator are documented in this file.

The format is based on `Keep a Changelog <https://keepachangelog.com/en/1.1.0/>`_,
and this project adheres to `Semantic Versioning <https://semver.org/spec/v2.0.0.html>`_.

2 [0.3.0] - 2026-12-23
----------------------

2.1 Added
~~~~~~~~~

- Example of the Claisen rearrangement. Assignments are one linear sum
  assignment per element, each candidate is superposed by a proper rotation,
  and the candidates are ranked by the energy of the Cartesian midpoint.

- ``tblite`` in the default environment, so that ranking can use GFN2-xTB.

2.2 Removed
~~~~~~~~~~~

- The unfinished Claisen example directory is removed.

2.3 Fixed
~~~~~~~~~

- ``CITATION.cff`` has the ORCID of the author. It named a record that does not exist.

3 [0.2.0] - 2026-12-23
----------------------

3.1 Added
~~~~~~~~~

- ``model.type`` selects the potential of every rule: PET-MAD (``pet-mad``,
  ``pet-mad-xs``, ``pet-mad-s``, ``pet-mad-m``), any other ``lab-cosmo/upet`` checkpoint
  (``upet``), your own exported model (``metatomic``), GFN-xTB (``xtb``) and
  Lennard-Jones (``lj``)

- ``model.options`` sets the options of the potential, checked by eon-schema

- Example LJ7 cluster rearrangement, which needs no model download

- Rule ``archive`` for the data of the examples

- Tests of the potential selection and of the rules (``pixi run test``)

3.2 Changed
~~~~~~~~~~~

- An unknown ``model.type``, a missing ``version``, ``name`` or ``path`` and a wrong
  option stop the workflow before any job starts. ``model.type`` had no effect
  before, ``model.name`` selected the model.

- ``model.name`` is only read by ``upet``. The PET-MAD types follow from ``type`` and
  ``version``, and a ``name`` that contradicts them is an error.

- A changed potential reruns the minimizations and the NEB

- A minimization or an NEB that ends at its iteration limit stops the workflow
  and names the setting of the limit. Such structures passed as results before.

- A 2D landscape that cannot be drawn stops the workflow. An empty image took its
  place before.

- The alignment prints a warning when ``use_ira`` is true and the IRA library is
  missing. The environments do not hold it, so the atoms keep their order.

- eOn 2.15 replaces 2.12, whose ``lj`` energies depend on uninitialized memory

- metatrain stays below 2026.3, because eOn 2.15 aborts on the models of later
  releases

- The environments hold the packages that the 2D landscape and its structures
  need

3.3 Removed
~~~~~~~~~~~

- The rules ``prepare_endpoints``, ``run_neb_for_system`` and
  ``visualize_for_system``, which Snakemake refused to run. The README names the
  file that ends each stage instead.

3.4 Fixed
~~~~~~~~~

- The model conversion no longer moves every ``.pt`` file of the working directory

- ``clean``, ``clean_models`` and ``clean_neb`` stopped with a ``NameError``

- A new NEB removes the iterations of an earlier one. The plots showed both.

- The IDPP path of ASE, its validation and its collision check could not run.
  The collision check now compares every pair of atoms with its limits.

- A ``kmax`` from the command line reaches the alignment as a number

- Expected barrier of the HCN example, 2.46 eV with PET-MAD-XS v1.5.0

- Links, references and commands in the documentation that led nowhere

4 [0.1.0] - 2026-03-13
----------------------

4.1 Added
~~~~~~~~~

- Initial release

- Core workflow orchestration

- PET-MAD/uPET model retrieval from HuggingFace

- IRA alignment for endpoint preparation

- CI-NEB optimization with energy-weighted springs

- MMF refinement at climbing image

- 1D and 2D visualization with rgpycrumbs

- GitHub Actions CI/CD workflows

- Sphinx documentation with Shibuya theme

- Seven modular rule files

- Comprehensive configuration with defaults

- Tutorial documentation (Diataxis structure)

- Reference documentation

- Example system (HCN isomerization)

5 Version History
-----------------

.. table::

    +---------+------------+-----------------------------------------------------------+
    | Version |       Date | Description                                               |
    +=========+============+===========================================================+
    |   0.3.0 | 2026-12-23 | Atom assignment and ranking for the Claisen rearrangement |
    +---------+------------+-----------------------------------------------------------+
    |   0.2.0 | 2026-12-23 | One setting selects the potential of every rule           |
    +---------+------------+-----------------------------------------------------------+
    |   0.1.0 | 2026-03-13 | Initial release                                           |
    +---------+------------+-----------------------------------------------------------+

6 Upcoming Features (Roadmap)
-----------------------------

6.1 Planned
~~~~~~~~~~~

- DFT single-point validation step

- Multiple model ensemble support

- Descriptor-based extrapolation detection

- Additional example systems

- Performance benchmarks

6.2 Under Consideration
~~~~~~~~~~~~~~~~~~~~~~~

- QM/MM support for enzymatic systems

- Surface reaction templates

- Automated parameter tuning

- MLflow experiment tracking integration

- Real-time workflow monitoring dashboard

7 Migration Guide
-----------------

7.1 From v0.1.0 to v0.2.0
~~~~~~~~~~~~~~~~~~~~~~~~~

- ``model.type`` now has an effect. v0.1.0 used the checkpoint in ``model.name``,
  whatever ``type`` said. A PET-MAD release needs ``type`` and ``version`` only. For
  any other checkpoint of ``lab-cosmo/upet``, set ``type: upet`` and ``name``.

- A minimization or an NEB that does not converge stops the workflow. Raise
  ``max_iterations`` in ``neb.minimization`` or ``neb.optimization``, or look at the
  last band in ``results/neb/SYSTEM/``.

- Replace the target ``prepare_endpoints`` by
  ``results/endpoints/SYSTEM/{reactant,product}.con``, ``run_neb_for_system`` by
  ``results/neb/SYSTEM/results.dat`` and ``visualize_for_system`` by
  ``results/plots/SYSTEM/.neb_plots.done``.

- Snakemake computes the results of v0.1.0 again, because the rules changed.

8 Contributors
--------------

- Built on eOn (`https://eondocs.org <https://eondocs.org>`_)

- Uses PET-MAD (`https://huggingface.co/lab-cosmo/pet-mad <https://huggingface.co/lab-cosmo/pet-mad>`_)

- Visualization with rgpycrumbs
