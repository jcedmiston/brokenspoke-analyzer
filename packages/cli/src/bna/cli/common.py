"""Defines the values shared amongst the CLI modules."""

import pathlib
import re
from datetime import (
    UTC,
    datetime,
)
from importlib import metadata
from typing import (
    Annotated,
    TypedDict,
)
lazy from collections.abc import Callable

import typer

from bna.lib import (
    constant,
    utils,
)
from bna.lib.core import exporter

# Default constants shared with the library.
DEFAULT_BUFFER = constant.DEFAULT_BUFFER
DEFAULT_CITY_FIPS_CODE = constant.DEFAULT_CITY_FIPS_CODE
DEFAULT_COMPUTE_PARTS = constant.DEFAULT_COMPUTE_PARTS
DEFAULT_MAX_TRIP_DISTANCE = constant.DEFAULT_MAX_TRIP_DISTANCE
DEFAULT_RETRIES = constant.DEFAULT_RETRIES

# Default constants specific to the CLI.
DEFAULT_BLOCK_POPULATION = 100
DEFAULT_BLOCK_SIZE = 500
DEFAULT_CITY_SPEED_LIMIT = 30
DEFAULT_CONTAINER_NAME = "brokenspoke-analyzer"
DEFAULT_DATA_DIR = pathlib.Path("./data").resolve()
DEFAULT_DOCKER_IMAGE = "azavea/pfb-network-connectivity:0.19.0"
DEFAULT_EXPORT_DIR = pathlib.Path("./results").resolve()
DEFAULT_LODES_YEAR = 2022
DEFAULT_WORLDPOP_YEAR: int = datetime.now(tz=UTC).year


def validate_region(ctx: typer.Context, value: str | None) -> str | None:
    """Ensure the region is set for US cities."""
    country = ctx.params["country"]
    # Ensure USA cities have the right parameters.
    if utils.is_usa(country) and not value:
        raise typer.BadParameter("`state` is required for US cities")
    return value


def validate_fips_code(ctx: typer.Context, value: str) -> str:
    """Ensure the FIPS code is set for US cities."""
    country = ctx.params["country"]
    # Ensure USA cities have the right parameters.
    if utils.is_usa(country) and value == DEFAULT_CITY_FIPS_CODE:
        raise typer.BadParameter("`fips_code` is required for US cities")
    if not bool(re.compile(r"^\d{7}$").fullmatch(value)):
        raise typer.BadParameter(f"must be 7-digits, including leading zeros")
    return value


def validate_exporter(
    ctx: typer.Context, value: exporter.Exporter
) -> exporter.Exporter:
    """Ensure the s3_bucket and s3_dir are set for exporters that require them."""
    exporters_requiring_s3_dir = [
        exporter.Exporter.s3_custom,
        exporter.Exporter.r2_custom,
    ]
    exporters_requiring_s3_bucket = [
        exporter.Exporter.s3,
        exporter.Exporter.r2,
        *exporters_requiring_s3_dir,
    ]
    if value in exporters_requiring_s3_bucket and not ctx.params.get("s3_bucket"):
        raise typer.BadParameter(
            f"the `s3_bucket` option is required when exporting to {value}"
        )
    if value in exporters_requiring_s3_dir and not ctx.params.get("s3_dir"):
        raise typer.BadParameter(
            f"the `s3_dir` option is required when exporting to {value}"
        )
    return value


# Default Typer Arguments/Options.
BlockPopulation = Annotated[
    int,
    typer.Option(help="population of a synthetic block for non-US cities"),
]
BlockSize = Annotated[
    int,
    typer.Option(help="size of a synthetic block for non-US cities (in meters)"),
]
Buffer = Annotated[int, typer.Option(help="define the buffer area")]
CacheDir = Annotated[
    pathlib.Path | None,
    typer.Option(
        file_okay=False,
        dir_okay=True,
        exists=True,
        resolve_path=True,
        readable=True,
        help="path to the cache directory",
    ),
]
City = Annotated[str, typer.Argument()]
ComputeParts = Annotated[
    list[constant.ComputePart] | None,
    typer.Option(help="parts of the analysis to compute"),
]
ContainerName = Annotated[
    str | None,
    typer.Option(help="give a specific name to the container running the BNA"),
]
Country = Annotated[
    str, typer.Argument(is_eager=True, callback=utils.normalize_country_name)
]
DatabaseURL = Annotated[str, typer.Option(help="database URL", envvar="DATABASE_URL")]
DataDir = Annotated[
    pathlib.Path,
    typer.Option(
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
        help="directory where the files to import are located",
    ),
]
DockerImage = Annotated[
    str | None,
    typer.Option(help="override the BNA Docker image"),
]


class ExportDirKwargs(TypedDict):
    """Keyword arguments shared by the export directory argument and option."""

    file_okay: bool
    dir_okay: bool
    writable: bool
    readable: bool
    help: str


export_dir_kwargs: ExportDirKwargs = {
    "file_okay": False,
    "dir_okay": True,
    "writable": True,
    "readable": True,
    "help": "directory where to export the results",
}
ExportDirArg = Annotated[pathlib.Path, typer.Argument(**export_dir_kwargs)]
ExportDirOpt = Annotated[pathlib.Path, typer.Option(**export_dir_kwargs)]
Exporter = Annotated[
    exporter.Exporter,
    typer.Option(callback=validate_exporter),
]
FIPSCode = Annotated[
    str, typer.Argument(help="US city FIPS code", callback=validate_fips_code)
]
LODESYear = Annotated[
    int | None,
    typer.Option(help="year to use to retrieve US job data"),
]
MaxTripDistance = Annotated[int, typer.Option()]
Mirror = Annotated[
    str | None,
    typer.Option(help="use a mirror to fetch the US census files"),
]
NoCache = Annotated[
    bool,
    typer.Option("--no-cache", help="disable the cache folder"),
]
Region = Annotated[
    str | None,
    typer.Argument(
        help="world region (e.g., state, province, community, etc...)",
        callback=validate_region,
    ),
]
Retries = Annotated[
    int, typer.Option(min=0, help="number of times to retry downloading files")
]
SpeedLimit = Annotated[
    int | None,
    typer.Option(min=1, help="override the city default speed limit (in mph)"),
]
WithBundle = Annotated[bool, typer.Option(help="bundle all the files in a zip archive")]
WorldPopYear = Annotated[
    int,
    typer.Option(help="year to use to retrieve WorldPop data"),
]


def version_callback(distribution: str) -> Callable[..., None]:
    """Build a ``--version`` option callback for a distribution.

    The returned callback prints ``<distribution> version: <version>`` and
    exits when the flag is given. Click runs option callbacks on every
    invocation, so the version is only looked up when the flag is given:
    the rest of the command line never depends on the distribution metadata.

    Parameters
    ----------
    distribution
        Name of the installed distribution whose version to print.

    Returns
    -------
    Callable[..., None]
        A callback to pass to ``typer.Option(callback=...)``.

    Examples
    --------
    >>> callback = version_callback("bna-cli")
    >>> callback(value=False)
    """

    def _callback(*, value: bool) -> None:
        if value:
            version = metadata.version(distribution)
            typer.echo(f"{distribution} version: {version}")
            raise typer.Exit

    return _callback


def echo_cleaning_report(
    item_count: int, space_gb: float, *, dry_run: bool, include_hidden: bool
) -> None:
    """Print how many items a cleaning command removed and the space reclaimed.

    Every cleaning command (``bna cache clean``, ``bna-bench clean``) prints
    this same report on standard output.

    Parameters
    ----------
    item_count
        Number of files and folders removed, or to be removed in a dry run.
    space_gb
        Space reclaimed, or to be reclaimed in a dry run, in GB.
    dry_run
        Whether nothing was removed, which adds a preview header.
    include_hidden
        Whether hidden items (starting with ``.``) were removed too.

    Examples
    --------
    >>> echo_cleaning_report(3, 0.515, dry_run=True, include_hidden=True)
    === DRY RUN PREVIEW ===
    Deleted 3 items (including hidden)
    Space reclaimed: 0.515 GB
    >>> echo_cleaning_report(27, 18.246, dry_run=False, include_hidden=False)
    Deleted 27 items (excluding hidden)
    Space reclaimed: 18.246 GB
    """
    if dry_run:
        typer.echo("=== DRY RUN PREVIEW ===")
    hidden = "including" if include_hidden else "excluding"
    typer.echo(f"Deleted {item_count} items ({hidden} hidden)")
    typer.echo(f"Space reclaimed: {space_gb} GB")
