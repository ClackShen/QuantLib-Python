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


class Frequency(Enum):
    """Coupon or compounding frequency labels used by rate conversions."""

    NO_FREQUENCY = "no_frequency"
    ONCE = "once"
    ANNUAL = "annual"
    SEMIANNUAL = "semiannual"
    QUARTERLY = "quarterly"
    MONTHLY = "monthly"


class Compounding(Enum):
    """Compounding rules used to convert between rates and discount factors."""

    SIMPLE = "simple"
    COMPOUNDED = "compounded"
    CONTINUOUS = "continuous"
