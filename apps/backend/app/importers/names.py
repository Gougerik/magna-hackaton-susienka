"""Shared name normalisation for production plan and converter rows."""

import logging
import re

logger = logging.getLogger(__name__)


def normalise_variant(value: str) -> str:
    name = " ".join(value.replace("_", " ").split())
    name = re.sub(r"^(\d{2})(?=[A-Z]\d)", r"\1 ", name)
    if name != value:
        logger.info("Normalised variant %r to %r", value, name)
    return name
