"""`sitework keeper` carries a run's case for room under a limit, and the keeper's answer to it, on the issue's
thread, and says where the talk stands (#261).

No test reaches GitHub. `sitework.shell.run` is replaced by the stand-in the ship tests use, which answers each
command from what the test gives it and keeps what each command was handed. The numbers the keeper holds are a
small set given here, not limits.json, so that a ruling there changes no test.
"""

import unittest
from unittest import mock

from test_sitework_ship import Shell, said

from sitework import keeper, rules, shell

KNOWN = {
    "page_bytes": {"limit": 1000, "bound": "at most", "tier": "keeper"},
    "eval.phone.requests": {"limit": 1, "bound": "at most", "tier": "owner"},
    "eval.phone.accessibility": {"limit": 100, "bound": "at least", "tier": "floor"},
}
"""A number the keeper decides, one the owner decides, and a floor."""

REQUEST = """## What it tried

Moved the two-day gain into history.json: 549,980 bytes, still 1,430 over on the largest board.

## What it breaks

Limit: page_bytes

The heaviest page of the largest made-up board comes to 551,430 bytes, 1,430 over.

## Why it is worth it

A reader sees at a glance which repositories rose two days running.
"""

POSTED = "gh issue comment 27 --body-file -"

SHA = "0123456789abcdef0123456789abcdef01234567"

CHANGE = f"""## What it changes

The brief names the board the size tests make up as the one a page's weight is measured on.

## Why it is worth it

Two keepers measured a smaller board, and granted room the size tests then refused.

Commit: {SHA}
"""
"""A feedback loop's request for a change to the keeper's own files (the owner, 28 November 2026)."""

HELD = {"git rev-parse --verify": SHA + "\n"}
"""What git answers when the checkout holds the commit a request names."""


def asked(number: int) -> dict:
    return said("Site workflow: keeper request\n\n" + REQUEST, number=number)


def answered(verdict: str, number: int, more: str = "") -> dict:
    return said(f"Site workflow: keeper\n\nKeeper: {verdict}\n{more}\nWhy, at length.", number=number)


def asked_change(number: int, commit: str = SHA) -> dict:
    return said("Site workflow: keeper request\n\n" + CHANGE.replace(SHA, commit), number=number)


def rounds(count: int, verdict: str = "try") -> list[dict]:
    """`count` rounds, each a request and an answer of `verdict`."""
    talk = []
    for one in range(count):
        talk += [asked(2 * one + 1), answered(verdict, 2 * one + 2, "## Try\n\n- Less markup in each row.")]
    return talk


class KeeperTest(unittest.TestCase):
    def setUp(self):
        self.shell = Shell({POSTED: "https://github.com/the-owner/the-site/issues/27#issuecomment-9"})
        self.enterContext(mock.patch.object(shell, "run", self.shell))

    def assertRefused(self, call, *arguments) -> None:
        with self.assertRaises(keeper.Refused):
            call(27, *arguments)
        self.assertEqual(self.shell.count("gh issue comment"), 0)


class TheRequest(KeeperTest):
    def test_a_request_with_its_three_parts_and_a_limit_is_posted_as_the_workflows_keeper_request(self):
        keeper.ask(27, REQUEST, [], KNOWN)
        self.assertTrue(self.shell.stdin[POSTED].startswith("Site workflow: keeper request\n\n## What it tried"))

    def test_a_request_without_what_it_tried_is_refused_and_nothing_is_posted(self):
        self.assertRefused(keeper.ask, REQUEST.replace("## What it tried", "## What it did"), [], KNOWN)

    def test_a_request_that_names_no_limit_is_refused(self):
        self.assertRefused(keeper.ask, REQUEST.replace("Limit: page_bytes", "The page limit."), [], KNOWN)

    def test_a_request_naming_a_number_that_limits_json_does_not_hold_is_refused(self):
        self.assertRefused(keeper.ask, REQUEST.replace("Limit: page_bytes", "Limit: scripts_per_page"), [], KNOWN)

    def test_a_request_while_another_waits_for_its_answer_is_refused(self):
        self.assertRefused(keeper.ask, REQUEST, [asked(1)], KNOWN)

    def test_a_sixth_request_is_refused_once_five_rounds_are_answered(self):
        keeper.ask(27, REQUEST, rounds(4), KNOWN)
        self.shell.ran.clear()
        self.assertRefused(keeper.ask, REQUEST, rounds(5), KNOWN)

    def test_a_request_for_a_number_the_keeper_refused_or_gave_the_owner_is_refused(self):
        for verdict in ("refuse", "owner"):
            with self.subTest(verdict=verdict):
                self.assertRefused(keeper.ask, REQUEST, [asked(1), answered(verdict, 2)], KNOWN)

    def test_a_request_after_the_issue_was_stopped_is_refused_so_the_count_never_starts_again(self):
        stopped = said("Site workflow: stopped\n\nThe keeper refused, and why.", number=3)
        self.assertRefused(keeper.ask, REQUEST, [asked(1), answered("refuse", 2), stopped], KNOWN)

    def test_a_request_for_a_change_to_the_keeper_s_own_files_names_its_commit_and_is_posted(self):
        self.shell.answers.update(HELD)
        keeper.ask(27, CHANGE, [], KNOWN)
        self.assertTrue(self.shell.stdin[POSTED].startswith("Site workflow: keeper request\n\n## What it changes"))

    def test_a_request_for_a_change_whose_commit_the_checkout_does_not_hold_is_refused(self):
        self.shell.answers["git rev-parse --verify"] = shell.Failed("git rev-parse: exit 1")
        self.assertRefused(keeper.ask, CHANGE, [], KNOWN)

    def test_a_request_for_a_change_without_what_it_changes_is_refused(self):
        self.shell.answers.update(HELD)
        self.assertRefused(keeper.ask, CHANGE.replace("## What it changes", "## What it does"), [], KNOWN)

    def test_a_request_for_a_number_and_a_change_at_once_is_refused(self):
        self.shell.answers.update(HELD)
        self.assertRefused(keeper.ask, REQUEST + "\n" + CHANGE, [], KNOWN)

    def test_a_change_the_keeper_refused_or_gave_the_owner_is_not_asked_of_a_keeper_again(self):
        self.shell.answers.update(HELD)
        for verdict in ("refuse", "owner"):
            with self.subTest(verdict=verdict):
                self.assertRefused(keeper.ask, CHANGE, [asked_change(1), answered(verdict, 2)], KNOWN)


class TheKeeperStarts(KeeperTest):
    def test_the_prompt_names_the_issue_the_checkout_the_brief_and_the_round_and_nothing_of_the_request(self):
        prompt = keeper.prompt(27, [*rounds(1), asked(3)])
        for part in ("#27", str(shell.ROOT), "docs/workflow/keeper.md", "round 2 of at most 5"):
            with self.subTest(part=part):
                self.assertIn(part, prompt)
        self.assertNotIn("two-day gain", prompt)

    def test_the_prompt_for_a_change_names_its_commit_and_how_to_read_it(self):
        prompt = keeper.prompt(27, [asked_change(1)])
        paths = " ".join(f"'{path}'" for path in rules.KEEPER_OWN)
        self.assertIn(f"git diff origin/main...{SHA} -- {paths}", prompt)

    def test_no_prompt_is_given_when_no_request_waits(self):
        with self.assertRaises(keeper.Refused):
            keeper.prompt(27, rounds(1))


class TheAnswer(KeeperTest):
    def test_an_answer_is_posted_as_the_workflows_keeper_comment(self):
        keeper.answer(27, "Keeper: grant\nGrant: page_bytes 1020\n\nWhy.", [asked(1)], KNOWN)
        self.assertTrue(self.shell.stdin[POSTED].startswith("Site workflow: keeper\n\nKeeper: grant\n"))

    def test_an_answer_with_no_verdict_line_or_one_the_scripts_do_not_know_is_refused(self):
        for text in ("The change may have the room.", "Keeper: maybe\n\nWhy."):
            with self.subTest(text=text):
                self.assertRefused(keeper.answer, text, [asked(1)], KNOWN)

    def test_a_try_that_names_no_way_to_try_is_refused(self):
        self.assertRefused(keeper.answer, "Keeper: try\n\nFind a way.", [asked(1)], KNOWN)

    def test_a_grant_that_names_no_number_is_refused(self):
        self.assertRefused(keeper.answer, "Keeper: grant\n\nIt is worth it.", [asked(1)], KNOWN)

    def test_a_grant_of_a_number_limits_json_does_not_hold_is_refused(self):
        self.assertRefused(keeper.answer, "Keeper: grant\nGrant: scripts_per_page 2", [asked(1)], KNOWN)

    def test_a_grant_of_a_number_the_owner_decides_is_refused(self):
        self.assertRefused(keeper.answer, "Keeper: grant\nGrant: eval.phone.requests 2", [asked(1)], KNOWN)

    def test_a_grant_that_lowers_a_floor_is_refused(self):
        self.assertRefused(keeper.answer, "Keeper: grant\nGrant: eval.phone.accessibility 95", [asked(1)], KNOWN)

    def test_a_grant_that_raises_a_floor_is_posted_as_the_keepers_comment(self):
        raised = KNOWN["eval.phone.accessibility"]["limit"] + 1
        keeper.answer(27, f"Keeper: grant\nGrant: eval.phone.accessibility {raised}\n\nWhy.", [asked(1)], KNOWN)
        self.assertTrue(self.shell.stdin[POSTED].startswith("Site workflow: keeper\n\nKeeper: grant\n"))

    def test_a_grant_whose_value_is_not_a_plain_number_is_refused(self):
        for value in ("1,100", "1_100", "1100 bytes"):
            with self.subTest(value=value):
                self.assertRefused(keeper.answer, f"Keeper: grant\nGrant: page_bytes {value}", [asked(1)], KNOWN)

    def test_a_grant_of_a_change_needs_no_grant_line_and_is_posted(self):
        keeper.answer(27, "Keeper: grant\n\nThe brief is truer to the charter.", [asked_change(1)], KNOWN)
        self.assertTrue(self.shell.stdin[POSTED].startswith("Site workflow: keeper\n\nKeeper: grant\n"))

    def test_a_change_is_never_answered_fits(self):
        self.assertRefused(keeper.answer, "Keeper: fits\n\nIt fits.", [asked_change(1)], KNOWN)

    def test_a_grant_of_a_change_moves_no_number(self):
        self.assertRefused(keeper.answer, "Keeper: grant\nGrant: page_bytes 1020\n\nWhy.", [asked_change(1)], KNOWN)

    def test_an_answer_when_no_request_waits_is_refused(self):
        self.assertRefused(keeper.answer, "Keeper: fits\n\nIt fits.", rounds(1), KNOWN)


class TheStatus(unittest.TestCase):
    def test_after_a_grant_the_run_carries_on_with_the_numbers_granted(self):
        status = keeper.status([asked(1), answered("grant", 2, "Grant: page_bytes 1100")])
        self.assertEqual((status["next"], status["grants"], status["rounds"]), ("carry on", {"page_bytes": 1100}, 1))

    def test_after_try_the_run_asks_again_until_the_fifth_round_and_then_stops(self):
        nexts = [keeper.status(rounds(count))["next"] for count in range(1, 6)]
        self.assertEqual(nexts, ["ask again"] * 4 + ["stop"])

    def test_after_refuse_or_owner_the_run_stops(self):
        for verdict in ("refuse", "owner"):
            with self.subTest(verdict=verdict):
                self.assertEqual(keeper.status([asked(1), answered(verdict, 2)])["next"], "stop")

    def test_a_later_grant_of_a_number_replaces_an_earlier_one(self):
        talk = [asked(1), answered("grant", 2, "Grant: page_bytes 1100")]
        talk += [asked(3), answered("grant", 4, "Grant: page_bytes 1050")]
        self.assertEqual(keeper.status(talk)["grants"], {"page_bytes": 1050})

    def test_a_grant_of_a_change_is_of_the_commit_its_request_named_and_no_other(self):
        talk = [asked_change(1, "f" * 40), answered("try", 2, "## Try\n\n- Name the board.")]
        talk += [asked_change(3), answered("grant", 4)]
        status = keeper.status(talk)
        self.assertEqual((status["next"], status["commits"], status["grants"]), ("carry on", [SHA], {}))

    def test_keeper_and_grant_lines_in_a_comment_the_workflow_did_not_write_grant_nothing(self):
        by_hand = said("Keeper: grant\nGrant: page_bytes 999999", number=2)
        status = keeper.status([asked(1), by_hand])
        self.assertEqual((status["grants"], status["rounds"], status["next"]), ({}, 0, "answer"))


if __name__ == "__main__":
    unittest.main()
