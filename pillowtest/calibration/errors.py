"""Input errors shared by the calibration, assessment and hearing code."""

from pillowtest.core.errors import PillowTestError


class InvalidInput(PillowTestError):
    code = "invalid_input"
    status = 422
