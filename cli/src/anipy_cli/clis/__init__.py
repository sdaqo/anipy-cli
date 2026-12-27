from anipy_cli.clis.anilist_cli import AniListCli
from anipy_cli.clis.binge_cli import BingeCli
from anipy_cli.clis.default_cli import DefaultCli
from anipy_cli.clis.discovery_cli import DiscoveryCli
from anipy_cli.clis.download_cli import DownloadCli
from anipy_cli.clis.history_cli import HistoryCli
from anipy_cli.clis.mal_cli import MalCli
from anipy_cli.clis.seasonal_cli import SeasonalCli

__all__ = [
    "DefaultCli",
    "DiscoveryCli",
    "HistoryCli",
    "MalCli",
    "AniListCli",
    "SeasonalCli",
    "BingeCli",
    "DownloadCli",
]
