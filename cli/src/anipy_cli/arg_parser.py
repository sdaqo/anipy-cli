import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

from anipy_cli import __version__


@dataclass()
class CliArgs:
    download: bool
    binge: bool
    history: bool
    seasonal: bool
    mal: bool
    anilist: bool
    delete: bool
    migrate_hist: bool
    quality: Optional[Union[str, int]]
    ffmpeg: bool
    auto_update: bool
    mal_sync_seasonals: bool
    anilist_sync_seasonals: bool
    optional_player: Optional[str]
    search: Optional[str]
    location: Optional[Path]
    verbosity: int
    stack_always: bool
    mal_user: Optional[str]
    mal_password: Optional[str]
    config: bool
    seasonal_search: Optional[str]
    subtitles: bool
    discover: Optional[str] = None
    recommend: Optional[list[str]] = None


def parse_args(override_args: Optional[list[str]] = None) -> CliArgs:
    parser = argparse.ArgumentParser(
        description="Play Animes from online anime providers locally or download them, and much more.",
        add_help=False,
    )

    # Workaround, so the Mutally Exclusive group can have a custom title+description
    actions_group = parser.add_argument_group(
        "Actions", "Different Actions and Modes of anipy-cli (only pick one)"
    )
    actions_group = actions_group.add_mutually_exclusive_group()

    options_group = parser.add_argument_group(
        "Options", "Options to change the behaviour of anipy-cli"
    )
    info_group = parser.add_argument_group(
        "Info", "Info about the current anipy-cli installation"
    )

    actions_group.add_argument(
        "-D",
        "--download",
        required=False,
        dest="download",
        action="store_true",
        help="Download mode. Download multiple episodes like so: first_number-second_number (e.g. 1-3)",
    )

    actions_group.add_argument(
        "-B",
        "--binge",
        required=False,
        dest="binge",
        action="store_true",
        help="Binge mode. Binge multiple episodes like so: first_number-second_number (e.g. 1-3)",
    )

    actions_group.add_argument(
        "-H",
        "--history",
        required=False,
        dest="history",
        action="store_true",
        help="Show your history of watched anime",
    )

    actions_group.add_argument(
        "-S",
        "--seasonal",
        required=False,
        dest="seasonal",
        action="store_true",
        help="Seasonal Anime mode. Bulk download or binge watch newest episodes.",
    )

    actions_group.add_argument(
        "-M",
        "--my-anime-list",
        required=False,
        dest="mal",
        action="store_true",
        help="MyAnimeList mode. Similar to seasonal mode, but using MyAnimeList "
        "(requires MAL account credentials to be set in config).",
    )

    actions_group.add_argument(
        "-A",
        "--anilist",
        required=False,
        dest="anilist",
        action="store_true",
        help="Anilist mode. Similar to seasonal mode, but using Anilist",
    )

    actions_group.add_argument(
        "--delete-history",
        required=False,
        dest="delete",
        action="store_true",
        help="Delete your History.",
    )

    actions_group.add_argument(
        "--migrate-history",
        required=False,
        dest="migrate_hist",
        action="store_true",
        help="Migrate your history to the current provider.",
    )

    actions_group.add_argument(
        "--discover",
        metavar="DESCRIPTION",
        help="Find anime by story, themes or mood using AAR (requires AAR_API_KEY).",
    )
    actions_group.add_argument(
        "--recommend",
        nargs="+",
        metavar="TITLE_OR_ID",
        help="Find anime similar to 1-5 titles or IDs using AAR (requires AAR_API_KEY).",
    )

    options_group.add_argument(
        "-s",
        "--search",
        required=False,
        dest="search",
        action="store",
        help="Provide a search term to Default, Download or Binge mode in this format: {query}:{episode range}:{dub/sub}. Examples: 'frieren:1-10:sub' or 'frieren:1:sub' or 'frieren:1-3 7-12:dub', this argument may be appended to any of the modes mentioned like so: 'anipy-cli (-D/B) -s <search>'",
    )

    options_group.add_argument(
        "-ss",
        "--seasonal-search",
        required=False,
        dest="seasonal_search",
        nargs="?",  # 1 or none possible args
        default=None,  # Used if flag is not present (added this line for clarity, because default is always None)
        const=True,  # Used if flag is present, but no value
        help="Provide search parameters for seasons to Default, Download, or Binge mode in this format: {year}:{season}. You can only use part of the season name if you wish. Examples: '2024:win' or '2020:fa'",
    )

    options_group.add_argument(
        "-q",
        "--quality",
        action="store",
        required=False,
        default="best",
        type=lambda v: int(v) if v.isdigit() else v,
        help="Change the quality of the video, accepts: best, worst or 360, 480, 720 etc.  Default: best",
    )

    options_group.add_argument(
        "-f",
        "--ffmpeg",
        required=False,
        dest="ffmpeg",
        action="store_true",
        help="Use ffmpeg to download m3u8 playlists, may be more stable but is way slower than internal downloader",
    )

    options_group.add_argument(
        "-a",
        "--auto-update",
        required=False,
        dest="auto_update",
        action="store_true",
        help="Automatically update and download all Anime in seasonals or mal mode from start EP to newest.",
    )

    options_group.add_argument(
        "-p",
        "--optional-player",
        required=False,
        choices=["mpv", "vlc", "iina", "syncplay", "mpvnet", "mpv-controlled"],
        help="Override the player set in the config.",
    )

    options_group.add_argument(
        "-l",
        "--location",
        required=False,
        dest="location",
        action="store",
        type=Path,
        default=None,
        help="Override all configured download locations",
    )

    options_group.add_argument(
        "-V",
        "--verbose",
        required=False,
        dest="verbosity",
        action="count",
        default=0,
        help="Verbosity levels in the console: -V = 'fatal' -VV = 'warnings' -VVV = 'info'",
    )

    options_group.add_argument(
        "--stack-always",
        required=False,
        dest="stack_always",
        action="store_true",
        help="Always show the stack trace on any log outputs.",
    )

    options_group.add_argument(
        "-so",
        "--sub-only",
        required=False,
        dest="subtitles",
        action="store_true",
        help="Download only subtitles",
    )

    options_group.add_argument(
        "--mal-password",
        required=False,
        dest="mal_password",
        action="store",
        help="Provide password for MAL login (overrides password set in config)",
    )
    options_group.add_argument(
        "--mal-user",
        required=False,
        dest="mal_user",
        action="store",
        help="Provide username for MAL login (overrides username set in config)",
    )

    options_group.add_argument(
        "--mal-sync-to-seasonals",
        required=False,
        dest="mal_sync_seasonals",
        action="store_true",
        help="Automatically sync myanimelist to seasonals (only works with `-M`)",
    )

    options_group.add_argument(
        "--anilist-sync-to-seasonals",
        required=False,
        dest="anilist_sync_seasonals",
        action="store_true",
        help="Automatically sync anilist to seasonals (only works with `-A`)",
    )

    info_group.add_argument(
        "-h", "--help", action="help", help="show this help message and exit"
    )

    info_group.add_argument("-v", "--version", action="version", version=__version__)

    info_group.add_argument(
        "--config-path",
        required=False,
        dest="config",
        action="store_true",
        help="Print path to the config file.",
    )

    args = parser.parse_args(args=override_args)
    if args.discover is not None or args.recommend is not None:
        if args.search is not None or args.seasonal_search is not None:
            parser.error("--discover/--recommend cannot be combined with --search or --seasonal-search")
        if args.recommend and len(args.recommend) > 5:
            parser.error("--recommend accepts at most five titles or IDs")
    return CliArgs(**vars(args))
