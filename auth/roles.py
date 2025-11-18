from typing import Any, Dict, Iterable, List, Optional, Sequence, Set

DEFAULT_ROLE = "learner"

# Default ordering ensures deterministic role lists
ROLE_ORDER = {
    "learner": 0,
    "moderator": 1,
    "instructor": 2,
    "admin": 3,
}


def _coerce_iterable(roles: Optional[Iterable[str]]) -> List[str]:
    if roles is None:
        return []
    if isinstance(roles, str):
        return [roles]
    return [str(role) for role in roles if role is not None]


def normalize_roles(
    roles: Optional[Iterable[str]],
    *,
    ensure_default: bool = True,
) -> List[str]:
    """
    Normalize role values:
    - Trim whitespace
    - Lower-case values
    - Remove duplicates while preserving a deterministic ordering
    """
    normalized: List[str] = []
    seen: Set[str] = set()

    for role in _coerce_iterable(roles):
        clean = role.strip().lower()
        if not clean:
            continue
        if clean in seen:
            continue
        seen.add(clean)
        normalized.append(clean)

    if ensure_default and not normalized:
        normalized = [DEFAULT_ROLE]

    normalized.sort(key=lambda item: ROLE_ORDER.get(item, len(ROLE_ORDER)))
    return normalized


def ensure_user_roles(user_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Guarantee that a user document always contains normalized roles."""
    roles = normalize_roles(user_doc.get("roles"), ensure_default=True)
    user_doc["roles"] = roles
    # Keep legacy compatibility with `is_admin`
    user_doc["is_admin"] = "admin" in roles
    return user_doc


def normalize_role_name(role: Optional[str]) -> Optional[str]:
    normalized = normalize_roles([role], ensure_default=False)
    return normalized[0] if normalized else None


def user_has_role(user_doc: Dict[str, Any], role: str) -> bool:
    roles = user_doc.get("roles") or []
    return role in roles


def user_has_any_role(user_doc: Dict[str, Any], required_roles: Sequence[str]) -> bool:
    roles = set(user_doc.get("roles") or [])
    required = set(normalize_roles(required_roles, ensure_default=False))
    if not required:
        return True
    if "admin" in roles:
        return True
    return bool(roles.intersection(required))


def user_has_all_roles(user_doc: Dict[str, Any], required_roles: Sequence[str]) -> bool:
    roles = set(user_doc.get("roles") or [])
    required = set(normalize_roles(required_roles, ensure_default=False))
    if not required:
        return True
    if "admin" in roles:
        return True
    return required.issubset(roles)


def has_required_roles(
    user_doc: Dict[str, Any],
    required_roles: Sequence[str],
    *,
    require_all: bool = False,
    allow_admin_override: bool = True,
) -> bool:
    roles = set(user_doc.get("roles") or [])
    required = set(normalize_roles(required_roles, ensure_default=False))

    if not required:
        return True

    if allow_admin_override and "admin" in roles:
        return True

    if require_all:
        return required.issubset(roles)

    return bool(roles.intersection(required))

