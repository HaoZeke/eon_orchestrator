import os
import sys

# -- Path setup --------------------------------------------------------------
sys.path.insert(0, os.path.abspath("../../workflow/scripts"))

# -- Project information -----------------------------------------------------
project = "NEB Orchestrator"
copyright = "2026, NEB Orchestrator Team, TurtleTech ehf"
author = "NEB Orchestrator Team"
# html_logo = "../../branding/logo.svg"  # Create this later

# -- General configuration ---------------------------------------------------
extensions = [
    "sphinxcontrib.programoutput",  # For dynamic examples
    "sphinx.ext.intersphinx",
    "sphinx_sitemap",
]

templates_path = ["_templates"]
exclude_patterns = []

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "snakemake": ("https://snakemake.readthedocs.io/en/stable", None),
    "eon": ("https://eondocs.org", None),
}

# -- Options for HTML output -------------------------------------------------
html_theme = "shibuya"
html_static_path = ["_static"]

html_context = {
    "source_type": "github",
    "source_user": "HaoZeke",
    "source_repo": "eon_orchestrator",
    "source_version": "main",
    "source_docs_path": "/docs/source/",
}

html_theme_options = {
    "github_url": "https://github.com/HaoZeke/eon_orchestrator",
    "accent_color": "blue",
    "dark_code": True,
    "globaltoc_expand_depth": 1,
    "nav_links": [
        {
            "title": "Ecosystem",
            "children": [
                {
                    "title": "eOn",
                    "url": "https://eondocs.org",
                    "summary": "Nudged Elastic Band engine",
                    "external": True,
                },
                {
                    "title": "PET-MAD",
                    "url": "https://huggingface.co/lab-cosmo/pet-mad",
                    "summary": "Machine learning potential",
                    "external": True,
                },
                {
                    "title": "rgpycrumbs",
                    "url": "https://rgpycrumbs.rgoswami.me",
                    "summary": "Alignment and visualization tools",
                    "external": True,
                },
            ],
        },
    ],
    "footer_links": [
        {
            "title": "TurtleTech ehf",
            "url": "https://turtletech.is",
            "external": True,
        },
    ],
}

html_sidebars = {
    "**": [
        "sidebars/localtoc.html",
        "sidebars/repo-stats.html",
        "sidebars/edit-this-page.html",
    ],
}

html_baseurl = "https://neb-orchestrator.rgoswami.me/"

# -- Sphinx Sitemap Configuration -------------------------------------------
sitemap_url_scheme = "{link}"
sitemap_locales = [None]
sitemap_excludes = ["search.html", "genindex.html"]
html_extra_path = ["robots.txt", "llms.txt"]


def _manual_preview(app, pagename, templatename, context, doctree):
    """Give generated reference pages and the manual a shared preview."""
    import html
    import re

    from docutils import nodes

    meta = dict(context.get("meta") or {})
    if not meta.get("cover") and not meta.get("image"):
        meta["cover"] = html_baseurl + "_static/preview.png"
    if pagename == "index":
        meta["description"] = "Set up an eOn nudged elastic band calculation with Snakemake, starting with example reactions and the parameters for each run."
    elif not meta.get("description"):
        title = context.get("title") or pagename.rsplit("/", 1)[-1]
        title = html.unescape(re.sub("<[^>]*>", "", title))
        meta["description"] = f"{title} in the {project} manual."
        if doctree is not None:
            for para in doctree.findall(nodes.paragraph):
                text = " ".join(para.astext().split())
                if len(text) >= 45:
                    if len(text) > 160:
                        text = text[:157].rsplit(" ", 1)[0] + "..."
                    meta["description"] = text
                    break
    context["meta"] = meta


def setup(app):
    app.connect("html-page-context", _manual_preview, priority=620)
