"""The formulas the site words a board by, and which one a board takes (#428).

Each is a module of the same names, sitebuild/formula_2.py and sitebuild/formula_3.py: a row's words, and the words
of each part of a page that says something else under another formula. They word their figures with
sitebuild/formatting.py's helpers, so the choice between them is made here, apart from those helpers, and handed to
whatever words a board.
"""

from types import ModuleType

from sitebuild import formula_2, formula_3

FORMULAS = (formula_2, formula_3)
"""Every formula a board can be worded by, oldest first. The agent register names the columns each one's words
head (sitebuild/agent_register.py)."""


def formula_of(board: dict) -> ModuleType:
    """The formula whose words a board's rows and pages take, from the `formula_version` its file names: formula 3 for
    3 and any later version, and formula 2 for 2, or for a file that names none, as one from before
    AndrewGodlewsky/RisingRepos#47 does, whose rows carry no numbers to word. RisingRepos publishes every board day
    again with formula 3 in one commit, and until then site-data/ holds formula 2's files, so each board is worded by
    its own formula and never by the one How it works describes."""
    return formula_3 if board.get("formula_version", 2) >= 3 else formula_2
