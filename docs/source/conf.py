"""Settings of the manual. CITATION.cff and meerkat.toml give the rest."""

extensions = ["meerkat.sphinx_site"]
html_baseurl = "https://neb-orchestrator.rgoswami.me/"

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "snakemake": ("https://snakemake.readthedocs.io/en/stable", None),
    "eon": ("https://eondocs.org", None),
}

html_theme_options = {"accent_color": "blue"}
