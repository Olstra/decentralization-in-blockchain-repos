from typing import Any

from pydantic import AliasPath
from sqlmodel import Field


def source_field(*path: str, default=None, **kwargs: Any):
    return Field(
        default=default,
        validation_alias=AliasPath("source", *path),
        **kwargs,
    )
