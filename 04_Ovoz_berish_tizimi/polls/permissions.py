from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsOrganizerOrReadOnly(BasePermission):
    """So'rovnomani tashkilotchi ochadi, faqat egasi o'zgartiradi."""

    message = "Bu amal faqat so'rovnoma egasi uchun."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return user.is_authenticated and (user.is_staff or user.role == "organizer")

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_staff or obj.owner_id == request.user.id
