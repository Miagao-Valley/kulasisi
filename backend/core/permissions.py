from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStaffOrReadOnly(BasePermission):
    """Allows anyone to read, but only staff to write."""

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or bool(
            request.user and request.user.is_staff
        )


class IsContributorOrReadOnly(BasePermission):
    """Allows anyone to read an entry, but only its contributor or staff to change it."""

    def has_object_permission(self, request, view, obj):
        return (
            request.method in SAFE_METHODS
            or request.user.is_staff
            or obj.contributor_id == request.user.pk
        )
