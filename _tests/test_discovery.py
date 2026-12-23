"""Offline checks for the release gate and changed page selection."""

import json
import unittest
from unittest.mock import patch

import discovery


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        self.home = discovery.ORIGIN + "/"
        self.guides = [self.home + "services/alpha/", self.home + "services/beta/"]
        self.published = {self.home, *self.guides, "https://example.org/",
                          self.home + "404.html", self.home + "services/internal/page/"}

    def test_initial_batch(self):
        urls = discovery.select_urls(["indexnow.txt"], self.published)
        self.assertEqual(urls, [self.home, *self.guides])

    def test_change_only(self):
        changes = ["index.html", "services/alpha/index.html", "services/hidden/index.html"]
        self.assertEqual(discovery.select_urls(changes, self.published), [self.home, self.guides[0]])
        self.assertEqual(discovery.select_urls(["robots.txt"], self.published), [])

    @patch("discovery.get", return_value="old release")
    def test_stale(self, read):
        with self.assertRaisesRegex(ValueError, "published"):
            discovery.live_urls("a" * 40, "test")
        read.assert_called_once()

    @patch("builtins.print")
    @patch("discovery.urlopen")
    def test_payload(self, send, log):
        discovery.notify([], "test")
        send.assert_not_called()
        send.return_value.__enter__.return_value.status = 202
        discovery.notify(self.guides, "test")
        log.assert_any_call("Verification is pending.")
        request = send.call_args.args[0]
        self.assertEqual(request.full_url, discovery.API)
        payload = json.loads(request.data)
        self.assertEqual(payload["keyLocation"], self.home + "indexnow.txt")
        self.assertEqual(payload["urlList"], self.guides)


if __name__ == "__main__":
    unittest.main()
