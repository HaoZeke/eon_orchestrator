==================
Contributing Guide
==================

    :Author: Rohit Goswami
    :Date: 2026-03-13

.. contents::


1 Contributing to NEB Orchestrator
----------------------------------

Thank you for your interest in contributing to NEB Orchestrator!

2 Table of Contents
-------------------

.. toctree::
   :maxdepth: 2

   code_of_conduct

3 Getting Started
-----------------

3.1 Fork and Clone
~~~~~~~~~~~~~~~~~~

.. code:: bash

    # Fork on GitHub, then clone
    git clone https://github.com/YOUR_USERNAME/eon_orchestrator.git
    cd eon_orchestrator
    git remote add upstream https://github.com/HaoZeke/eon_orchestrator.git

3.2 Set Up Development Environment
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

`pixi <https://pixi.sh>`_ installs everything from ``pixi.lock``:

.. code:: bash

    # Validation, plots and tests
    pixi install

    # Also eOn, to run the examples
    pixi install -e eon

4 How to Contribute
-------------------

4.1 Reporting Bugs
~~~~~~~~~~~~~~~~~~

Before creating bug reports, please check existing issues. When creating a bug report, include:

- Clear title and description

- Steps to reproduce

- Expected vs actual behavior

- Snakemake version

- Configuration file (with paths redacted)

- Error messages and logs

4.2 Suggesting Enhancements
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Enhancement suggestions are welcome! Please provide:

- Clear description of the enhancement

- Motivation and use case

- Examples of how it would work

- Discussion of alternatives considered

4.3 Pull Requests
~~~~~~~~~~~~~~~~~

1. Create a feature branch from ``develop``

2. Make your changes

3. Write or update tests

4. Update documentation

5. Run ``pixi run lint``, ``pixi run validate`` and ``pixi run test``

6. Submit PR to ``develop`` with clear description

5 Development Workflow
----------------------

5.1 Branch Naming
~~~~~~~~~~~~~~~~~

- ``feature/description``: New features

- ``fix/description``: Bug fixes

- ``docs/description``: Documentation updates

- ``refactor/description``: Code refactoring

5.2 Commit Messages
~~~~~~~~~~~~~~~~~~~

Follow `Conventional Commits <https://www.conventionalcommits.org/>`_:

.. code:: text

    feat: add DFT validation step
    fix: correct force convergence threshold
    docs: update configuration reference
    refactor: simplify NEB rule structure

5.3 Code Style
~~~~~~~~~~~~~~

- Python: PEP 8 with Black formatting

- Snakemake: Follow Snakemake best practices

- Documentation: Orgmode format

- Line length: 88 characters (Python), 100 (Snakemake)

6 Adding New Rules
------------------

When adding a new workflow rule:

1. Create ``workflow/rules/your_rule.smk``

2. Include comprehensive docstring

3. Define clear inputs and outputs

4. Use parameters for configurability

5. Add the packages it needs to ``pixi.toml``

6. Update main Snakefile

7. Document its parameters in ``docs/orgmode/reference/configuration.org``

8. Add tests in ``tests/``

6.1 Example Rule Structure
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code:: snakemake

    # -*- mode: snakemake; -*-
    """
    Rule description with purpose and methodology.

    References
    ----------
    - Citation 1
    - Citation 2
    """

    rule your_rule_name:
        """
        Detailed rule docstring.

        Parameters
        ----------
        config['your_param'] : type
            Description with default value
        """
        input:
            # Input files
        output:
            # Output files
        params:
            # Parameters from config
        run:
            # Implementation

7 Testing
---------

7.1 Workflow Validation
~~~~~~~~~~~~~~~~~~~~~~~

.. code:: bash

    # Dry run
    snakemake -n --configfile config/config.yaml

    # Generate rulegraph
    snakemake --rulegraph > test_rulegraph.dot

7.2 Example Testing
~~~~~~~~~~~~~~~~~~~

.. code:: bash

    # Test with HCN example, from the root of the repository
    snakemake -n --configfile examples/hcn_isom/config.yaml

8 Documentation
---------------

8.1 Building Documentation
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. code:: bash

    pixi run -e docs docbld

This writes the pages of ``docs/source/`` from the files in ``docs/orgmode/`` and
builds the site in ``docs/build/``. Edit the files in ``docs/orgmode/`` and commit
both.

8.2 Documentation Standards
~~~~~~~~~~~~~~~~~~~~~~~~~~~

- Tutorials: Follow Diataxis tutorial quadrant

- Reference: Comprehensive, structured, no opinions

- Explanation: Context, background, why not how

- How-to: Problem-focused, step-by-step

9 Code of Conduct
-----------------

Please read and follow our `Code of Conduct <code_of_conduct.rst>`_.

10 Questions?
-------------

- Open an issue on `GitHub <https://github.com/HaoZeke/eon_orchestrator/issues>`_

- Check `Tutorials <../tutorials/index.rst>`_ for usage guides

- Review `Reference <../reference/index.rst>`_ for technical details

11 License
----------

By contributing, you agree that your contributions will be licensed under the
MIT License. See `LICENSE <https://github.com/HaoZeke/eon_orchestrator/blob/main/LICENSE>`_ file for details.
