from backend.database.operations import get_member_profile, save_member_profile


def _authenticated_member_id(authenticated_user: dict) -> int:
    """Return the ID from a valid authenticated member session."""
    if not isinstance(authenticated_user, dict) or authenticated_user.get("role") != "member":
        raise PermissionError("Fitness profiles are available to members only")

    member_id = authenticated_user.get("id")
    if type(member_id) is not int or member_id <= 0:
        raise ValueError("A valid authenticated member ID is required")
    return member_id


def get_fitness_profile(authenticated_user: dict) -> dict | None:
    """Retrieve the profile belonging to the authenticated member."""
    return get_member_profile(_authenticated_member_id(authenticated_user))


def update_fitness_profile(authenticated_user: dict, profile_data: dict) -> dict:
    """Create or update only the authenticated member's fitness profile."""
    return save_member_profile(
        _authenticated_member_id(authenticated_user),
        profile_data,
    )