# -*- mode: snakemake; -*-
"""
Retrieval of the model file for the metatomic potentials.

potential.smk resolves config['model'] to the file the other rules depend on.
The rules here write that file, by downloading a checkpoint from HuggingFace and
exporting it with metatrain for eOn's metatomic potential:

- type pet-mad: a release of lab-cosmo/pet-mad
- types pet-mad-xs, pet-mad-s, pet-mad-m and upet: a checkpoint of lab-cosmo/upet

Only the rules of the selected type are defined, because two of them could
otherwise write the same file. Type metatomic reads the file the user names in
config['model']['path'], and xtb and lj have no model file.
"""

if POTENTIAL["source"] == "pet-mad":

    rule download_petmad_ckpt:
        """
        Download PET-MAD checkpoint from HuggingFace.

        The checkpoint is marked as temporary since it's only used for conversion.
        """
        output:
            temp(f"{config['paths']['models']}/{POTENTIAL['name']}.ckpt"),
        params:
            name=POTENTIAL["name"],
            version=config['model']['version'],
        shell:
            """
            curl -fL -o {output} \
            'https://huggingface.co/lab-cosmo/pet-mad/resolve/{params.version}/models/{params.name}.ckpt'
            """

    rule convert_ckpt_to_pt:
        """
        Convert checkpoint to .pt format using metatrain.

        Uses `mtt export` to convert the checkpoint to a format compatible with
        metatomic potential evaluator. Output is protected to prevent accidental
        deletion.
        """
        input:
            f"{config['paths']['models']}/{POTENTIAL['name']}.ckpt",
        output:
            protected(POTENTIAL["file"]),
        shell:
            """
            mtt export {input} -o {output}
            """

elif POTENTIAL["source"] == "upet":

    rule get_upet_model:
        """
        Download and export a checkpoint of the uPET repository.

        It holds the PET-MAD models by size (xs, s, m) and the PET models trained
        on other data sets (pet-omad, pet-oam, pet-omat, pet-spice, ...).
        """
        output:
            protected(POTENTIAL["file"]),
        params:
            name=POTENTIAL["name"],
        shell:
            """
            mtt export lab-cosmo/upet models/{params.name}.ckpt -o {output}
            """
