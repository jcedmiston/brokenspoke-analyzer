"""Validation functions for CLI arguments."""

lazy import re
lazy import typing

import typer
lazy from loguru import logger
lazy from typer._click.core import ParameterSource

lazy from bna.lib import (
    constant,
    utils,
)
lazy from bna.lib.core.exporter import Exporter


def region(ctx: typer.Context, value: str | None) -> str | None:
    """Ensure the region (state) is set for US cities."""
    country = ctx.params["country"]
    if utils.is_usa(country) and not value:
        raise typer.BadParameter("the state is required for US cities")
    return value


def fips_code(ctx: typer.Context, param: typer.CallbackParam, value: str) -> str:
    """Ensure the FIPS code is set and correct for US cities."""
    country = ctx.params["country"]
    if not utils.is_usa(country) and value != constant.DEFAULT_CITY_FIPS_CODE:
        logger.warning(
            f"[yellow]{param.name} only applies to US cities and will be ignored!"
        )
        value = constant.DEFAULT_CITY_FIPS_CODE
    if utils.is_usa(country) and value == constant.DEFAULT_CITY_FIPS_CODE:
        raise typer.BadParameter("a FIPS code is required for US cities")
    if not bool(re.compile(r"^\d{7}$").fullmatch(value)):
        raise typer.BadParameter("must be 7-digits, including leading zeros")

    return value


def exporter(ctx: typer.Context, value: Exporter) -> Exporter:
    """Ensure the s3_bucket and s3_dir are set for exporters that require them."""
    requires_s3_dir = [
        Exporter.s3_custom,
        Exporter.r2_custom,
    ]
    requires_s3_bucket = [
        Exporter.s3,
        Exporter.r2,
        *requires_s3_dir,
    ]
    needs_bucket = value in requires_s3_bucket and not ctx.params.get("s3_bucket")
    needs_dir = value in requires_s3_dir and not ctx.params.get("s3_dir")
    if needs_bucket or needs_dir:
        missing = [
            opt
            for opt, flag in (("--s3-bucket", needs_bucket), ("--s3-dir", needs_dir))
            if flag
        ]
        noun, verb = ("option", "is") if len(missing) == 1 else ("options", "are")
        param_hint = " and ".join(missing)
        raise typer.BadParameter(
            f"{noun} {verb} required for exporter '{value}'.", param_hint=param_hint
        )

    return value


def non_us_cities_only(
    ctx: typer.Context, param: typer.CallbackParam, value: typing.Any
) -> typing.Any:
    """Warn if a param is set on a US city that only applies to non-US cities."""
    source = ctx.get_parameter_source(param.name)
    if (
        (country := ctx.params.get("country"))
        and utils.is_usa(country)
        and source is ParameterSource.COMMANDLINE
    ):
        logger.warning(
            f"[yellow]{param.name} only applies to non-US cities and will be ignored!"
        )
    return value


def us_cities_only(
    ctx: typer.Context, param: typer.CallbackParam, value: typing.Any
) -> typing.Any:
    """Warn if a param is set on a non-US city that only applies to US cities."""
    source = ctx.get_parameter_source(param.name)
    if (
        (country := ctx.params.get("country"))
        and source is ParameterSource.COMMANDLINE
        and not utils.is_usa(country)
    ):
        logger.warning(
            f"[yellow]{param.name} only applies to US cities and will be ignored!"
        )
    return value
