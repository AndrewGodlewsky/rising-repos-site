"""Shared link measurements keep the month and repository tests independent of their import order (#398)."""

MARKED = (
    """(link) => getComputedStyle(link, "::after").content === "none" ? [...link.querySelectorAll("*")].at(-1) : link"""
)
"""Run on a repository's link: the part of it that the stylesheet draws the mark after, which follows the name's last
letters: the link itself, or, where the link draws nothing after it, the innermost part that ends it (#384)."""

UNDER = """(link) => {
  const lines = [...link.getClientRects()].filter((box) => box.width > 0);
  const text = document.createRange();
  text.selectNodeContents(link);
  const letters = [...text.getClientRects()].filter((box) => box.width > 0);
  return lines.at(-1).top - letters.at(-1).top;
}"""
"""Run on a repository's link: how far the link's last line lies below the line of its last letters, in pixels. The
link's own boxes hold the mark the stylesheet draws after the name, and a range over its text holds the letters
alone, so a mark that begins a line of its own leaves the first a line below the second, and a mark on the line of
the last letters leaves them level."""
