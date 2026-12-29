from enum import Enum


class LeadStatus(str, Enum):
    NEW = "New"
    CONTACTED = "Contacted"
    QUALIFIED = "Qualified"
    CLOSED = "Closed"


class LeadTemperature(str, Enum):
    HOT = "Hot"
    WARM = "Warm"
    COLD = "Cold"


class NotificationStatus(str, Enum):
    ACCEPTED = "accepted"
    FAILED = "failed"
