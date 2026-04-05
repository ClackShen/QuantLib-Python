from enum import Enum

class BusinessDayConvention(Enum):
    """Business-day adjustment conventions for non-business dates."""

    FOLLOWING = "following"
    MODIFIED_FOLLOWING = "modified_following"
    PRECEDING = "preceding"
    MODIFIED_PRECEDING = "modified_preceding"
    UNADJUSTED = "unadjusted"


class DateGenerationRule(Enum):
    """Rules used to generate schedule dates."""

    FORWARD = "forward"
    BACKWARD = "backward"
