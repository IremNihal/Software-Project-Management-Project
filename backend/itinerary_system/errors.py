"""Errors that the itinerary system can report to the user."""


class ItineraryError(Exception):
    """Base class for every error of the itinerary system."""


class ValidationError(ItineraryError):
    """Data is missing or invalid.

    ``problems`` lists *every* problem found, so the user interface can show
    them all at once instead of one at a time.
    """

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


class PermissionDeniedError(ItineraryError):
    """The user is not allowed to perform this action."""


class NotFoundError(ItineraryError):
    """The requested itinerary or stop does not exist (or is not visible)."""


class InvalidStatusError(ItineraryError):
    """The action is not allowed in the itinerary's current status.

    Example: changing the stops of an itinerary that is already Published.
    """
