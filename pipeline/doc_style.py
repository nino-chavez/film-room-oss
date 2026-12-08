"""One look for the pipeline's HTML document-assets (delivery report, decision
aid, operator index).

These are local print-style documents, not portal surfaces — the portal
consumes packages/design-tokens/tokens.json via @blueprint/design-tokens.
The doc-assets carried three inline copies of the same palette, and the
copies had begun to drift (the report grew --accent/--bg the others lack;
the index grew status colors). One module, one palette; a generator that
needs doc-specific vars passes them as `extra` instead of forking the base.
"""

PALETTE = {
    "ink": "#15181d",     # body text
    "dim": "#5d6570",     # secondary text
    "line": "#e3e6ea",    # hairlines, card borders
    "soft": "#f6f7f9",    # recessed panels
    "accent": "#1f6feb",  # links / emphasis
    "bg": "#fff",
}

FONT_STACK = '-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif'


def css_vars(extra: dict[str, str] | None = None) -> str:
    """The :root variable block. `extra` adds doc-specific vars (status colors
    and the like) on top of the shared palette."""
    pal = {**PALETTE, **(extra or {})}
    return ":root { " + " ".join(f"--{k}:{v};" for k, v in pal.items()) + " }"
