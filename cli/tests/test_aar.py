import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

import requests

from anipy_cli.aar import AarClient, AarError
from anipy_cli.arg_parser import parse_args


class AarTests(unittest.TestCase):
    def setUp(self):
        delay = patch("anipy_cli.aar.time.sleep")
        delay.start()
        self.addCleanup(delay.stop)
        self.session = Mock()
        self.client = AarClient("test-only-key", self.session)
        self.anime = {
            "work_id": "v2:main:5663",
            "title": "Steins;Gate",
            "type": "anime",
            "release_year": 2011,
        }

    def response(self, data, status=200):
        res = Mock(status_code=status)
        res.json.return_value = data
        return res

    def test_no_requests_on_construction(self):
        self.session.request.assert_not_called()

    def test_search_sends_safe_request(self):
        self.session.request.return_value = self.response({"results": [self.anime]})
        result = self.client.search(" time travel ")
        self.assertEqual(result[0].title, "Steins;Gate")
        args, kwargs = self.session.request.call_args
        self.assertEqual(args, ("POST", "https://api.aarecords.tech/v2/search"))
        self.assertEqual(kwargs["headers"]["x-api-key"], "test-only-key")
        self.assertNotIn("test-only-key", args[1])
        self.assertFalse(kwargs["allow_redirects"])
        self.assertEqual(kwargs["timeout"], (5, 30))
        self.assertEqual(kwargs["json"]["question"], "time travel")
        self.assertEqual(kwargs["json"]["scope"], {"types": ["anime"], "adult": False})

    def test_sequential_calls_are_paced(self):
        self.session.request.return_value = self.response({"results": [self.anime]})
        with patch(
            "anipy_cli.aar.time.monotonic", side_effect=[100, 100, 100.2, 101.05]
        ), patch("anipy_cli.aar.time.sleep") as pause:
            self.client.search("first")
            self.client.search("second")
        pause.assert_called_once()
        self.assertAlmostEqual(pause.call_args.args[0], 0.85)

    def test_spacing_is_measured_after_response(self):
        clock = [100.0]

        def response(*args, **kwargs):
            clock[0] += 0.4
            return self.response({"results": [self.anime]})

        self.session.request.side_effect = response
        with patch("anipy_cli.aar.time.monotonic", side_effect=lambda: clock[0]), patch(
            "anipy_cli.aar.time.sleep"
        ) as pause:
            self.client.search("first")
            self.client.search("second")
        pause.assert_called_once()
        self.assertAlmostEqual(pause.call_args.args[0], 1.05)

    def test_invalid_queries_do_not_send(self):
        for query in ["", " ", "x" * 2001]:
            with self.assertRaises(AarError):
                self.client.search(query)
        self.session.request.assert_not_called()

    def test_empty_key_does_not_send(self):
        with self.assertRaisesRegex(AarError, "https://aarecords.tech/signup"):
            AarClient(" ", self.session).search("story")
        self.session.request.assert_not_called()

    def test_invalid_results_duplicates_and_manga_are_dropped(self):
        self.session.request.return_value = self.response(
            {
                "results": [
                    None,
                    {},
                    self.anime,
                    self.anime,
                    dict(self.anime, type="manga"),
                    dict(self.anime, work_id=3),
                ]
            }
        )
        self.assertEqual(len(self.client.search("story")), 1)

    def test_terminal_controls_are_removed(self):
        self.session.request.return_value = self.response(
            {
                "results": [
                    dict(self.anime, title="Name\n\x1btitle\x07"),
                ]
            }
        )
        self.assertEqual(self.client.search("story")[0].title, "Nametitle")

    def test_non_list_response_is_an_error(self):
        self.session.request.return_value = self.response({"results": "bad"})
        with self.assertRaises(AarError):
            self.client.search("story")

    def test_multiple_seeds_are_resolved_and_deduplicated(self):
        resolved = {"resolved_work_id": self.anime["work_id"], "matches": [self.anime]}
        self.session.request.side_effect = [
            self.response(resolved),
            self.response(resolved),
            self.response({"recommendations": [self.anime]}),
        ]
        self.client.recommend(["mal:9253", "Steins;Gate"])
        self.assertEqual(self.session.request.call_count, 3)
        body = self.session.request.call_args.kwargs["json"]
        self.assertEqual(body["seed_work_ids"], ["v2:main:5663"])
        self.assertTrue(body["exclude_same_franchise"])
        self.assertFalse(body["include_adult"])
        self.assertEqual(body["catalog"], "all_sfw")

    def test_seed_is_url_encoded(self):
        self.session.request.return_value = self.response(
            {"resolved_work_id": None, "matches": []}
        )
        with self.assertRaises(AarError):
            self.client.recommend(["Title?key=oops&x=y"])
        self.assertTrue(
            self.session.request.call_args.args[1].endswith(
                "/resolve?name=Title%3Fkey%3Doops%26x%3Dy"
            )
        )

    def test_manga_seed_rejected_before_paid_request(self):
        self.session.request.return_value = self.response(
            {
                "resolved_work_id": "v2:main:2",
                "matches": [{"work_id": "v2:main:2", "type": "manga"}],
            }
        )
        with self.assertRaisesRegex(AarError, "must resolve to anime"):
            self.client.recommend(["Berserk"])
        self.assertEqual(self.session.request.call_count, 1)

    def test_invalid_seed_counts(self):
        for seeds in [[], ["a"] * 6, [" "], ["x" * 301]]:
            with self.assertRaises(AarError):
                self.client.recommend(seeds)
        self.session.request.assert_not_called()

    def test_http_errors_do_not_echo_secrets_or_retry(self):
        for status in [301, 401, 403, 402, 429, 500]:
            with self.subTest(status=status):
                self.session.request.reset_mock()
                self.session.request.return_value = self.response(
                    {"detail": "test-only-key"}, status
                )
                with self.assertRaises(AarError) as error:
                    self.client.search("story")
                self.assertNotIn("test-only-key", str(error.exception))
                self.assertEqual(self.session.request.call_count, 1)

    def test_network_and_json_errors(self):
        for error in [
            requests.Timeout("test-only-key"),
            requests.ConnectionError("test-only-key"),
        ]:
            self.session.request.side_effect = error
            with self.assertRaises(AarError) as caught:
                self.client.search("story")
            self.assertNotIn("test-only-key", str(caught.exception))
        self.session.request.side_effect = None
        self.session.request.return_value = self.response({})
        self.session.request.return_value.json.side_effect = ValueError("bad JSON")
        with self.assertRaisesRegex(AarError, "invalid response"):
            self.client.search("story")


class ArgumentTests(unittest.TestCase):
    def test_discovery_and_recommendation(self):
        self.assertEqual(
            parse_args(["--discover", "time travel"]).discover, "time travel"
        )
        self.assertEqual(
            parse_args(["--recommend", "mal:9253", "al:1"]).recommend,
            ["mal:9253", "al:1"],
        )

    def test_modes_are_mutually_exclusive(self):
        for args in [
            ["--discover", "story", "-D"],
            ["--discover", "story", "--recommend", "al:1"],
            ["--recommend", "al:1", "--search", "title:1:sub"],
            ["--discover", "story", "--seasonal-search", "2024:win"],
            ["--recommend"] + ["a"] * 6,
        ]:
            with self.subTest(args=args), patch("sys.stderr"), self.assertRaises(
                SystemExit
            ):
                parse_args(args)

    def test_existing_modes_parse(self):
        self.assertIsNone(parse_args([]).discover)
        self.assertTrue(parse_args(["-D"]).download)
        self.assertEqual(parse_args(["-s", "title:1:sub"]).search, "title:1:sub")


class DiscoveryFlowTests(unittest.TestCase):
    def test_selection_is_passed_to_existing_provider_prompt(self):
        from anipy_cli.aar import AarResult
        from anipy_cli.clis.discovery_cli import DiscoveryCli
        from contextlib import nullcontext

        cli = object.__new__(DiscoveryCli)
        cli.options = SimpleNamespace(discover="story", recommend=None)
        with patch("anipy_cli.clis.discovery_cli.AarClient") as client, patch(
            "anipy_cli.clis.discovery_cli.inquirer"
        ) as inquirer, patch(
            "anipy_cli.clis.discovery_cli.DotSpinner", return_value=nullcontext()
        ), patch(
            "anipy_cli.clis.discovery_cli.search_show_prompt", return_value="selected"
        ) as prompt:
            result = AarResult("v2:main:1", "Title: Subtitle", 2001)
            client.return_value.search.return_value = [result]
            inquirer.fuzzy.return_value.execute.return_value = result
            self.assertEqual(cli._get_anime_from_user(), "selected")
            prompt.assert_called_once_with(
                "default", skip_season_search=True, query="Title: Subtitle"
            )
            client.return_value.session.close.assert_called_once()

    def test_cancel_does_not_search_providers(self):
        from anipy_cli.aar import AarResult
        from anipy_cli.clis.discovery_cli import DiscoveryCli
        from contextlib import nullcontext

        cli = object.__new__(DiscoveryCli)
        cli.options = SimpleNamespace(discover="story", recommend=None)
        with patch("anipy_cli.clis.discovery_cli.AarClient") as client, patch(
            "anipy_cli.clis.discovery_cli.inquirer"
        ) as inquirer, patch(
            "anipy_cli.clis.discovery_cli.DotSpinner", return_value=nullcontext()
        ), patch(
            "anipy_cli.clis.discovery_cli.search_show_prompt"
        ) as prompt:
            client.return_value.search.return_value = [
                AarResult("v2:main:1", "Title", 2001)
            ]
            inquirer.fuzzy.return_value.execute.return_value = None
            self.assertIsNone(cli._get_anime_from_user())
            prompt.assert_not_called()


if __name__ == "__main__":
    unittest.main()
