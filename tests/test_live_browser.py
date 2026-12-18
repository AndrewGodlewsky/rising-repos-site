"""The shared browser identifies live checks without opening a browser or sending a request (#549)."""

import contextlib
import unittest
from unittest.mock import patch

from evals.site.measure import DEPLOYED_SITE
from owner_tests import the_site


class LiveBrowser(unittest.TestCase):
    def settings(self, address):
        with (
            contextlib.ExitStack() as closing,
            patch.object(the_site, "_closing", closing),
            patch.object(the_site, "LIVE", address),
            patch.object(the_site, "sync_playwright") as start,
        ):
            chrome = start.return_value.start.return_value.chromium.launch.return_value
            session = chrome.new_browser_cdp_session.return_value
            session.send.return_value = {"userAgent": "HeadlessChrome/150.0"}
            site = the_site._open()
            site.browser.new_context(has_touch=True)
            site.browser.new_context(java_script_enabled=False)
            return [call.kwargs for call in chrome.new_context.call_args_list]

    def test_every_live_context_keeps_chromes_identity_and_names_the_check(self):
        agent = "HeadlessChrome/150.0 RisingReposLiveCheck/1.0"
        self.assertEqual(
            self.settings(DEPLOYED_SITE),
            [{"has_touch": True, "user_agent": agent}, {"java_script_enabled": False, "user_agent": agent}],
        )

    def test_a_local_build_and_an_unrelated_site_keep_the_default_browser(self):
        for address in ("http://127.0.0.1:8000", DEPLOYED_SITE + ".example.org"):
            self.assertEqual(self.settings(address), [{"has_touch": True}, {"java_script_enabled": False}])
