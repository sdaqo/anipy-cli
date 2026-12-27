import os
from typing import Optional

from anipy_api.anime import Anime
from anipy_cli.aar import AarClient, AarError
from anipy_cli.clis.default_cli import DefaultCli
from anipy_cli.prompts import search_show_prompt
from anipy_cli.util import DotSpinner, error
from InquirerPy import inquirer
from InquirerPy.base.control import Choice


class DiscoveryCli(DefaultCli):
    def print_header(self):
        print(
            "AAR discovery sends your description or selected seeds to "
            "api.aarecords.tech using your own API key and quota."
        )

    def _get_anime_from_user(self) -> Optional[Anime]:
        client = AarClient(os.environ.get("AAR_API_KEY", ""))
        try:
            with DotSpinner("Finding anime with AAR..."):
                if self.options.discover is not None:
                    results = client.search(self.options.discover)
                else:
                    results = client.recommend(self.options.recommend or [])
        except AarError as exc:
            error(str(exc))
            return None
        finally:
            client.session.close()

        if not results:
            error("AAR found no matching anime")
            return None

        selected = inquirer.fuzzy(
            message="Choose an anime to look up on your configured providers:",
            choices=[
                Choice(
                    value=item,
                    name=f"{item.title}" + (f" ({item.year})" if item.year else ""),
                )
                for item in results
            ],
            mandatory=False,
        ).execute()
        if selected is None:
            return None

        return search_show_prompt(
            "default", skip_season_search=True, query=selected.title
        )
