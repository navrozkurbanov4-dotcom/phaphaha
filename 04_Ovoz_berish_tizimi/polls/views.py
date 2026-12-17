import csv

from django.db.models import Count
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .filters import PollFilter
from .models import Poll, Vote
from .permissions import IsOrganizerOrReadOnly
from .serializers import (
    PollImageSerializer,
    PollSerializer,
    ResultSerializer,
    VoteInputSerializer,
    VoteSerializer,
)


def count_results(poll):
    choices = list(poll.choices.annotate(total=Count("votes")))
    total = sum(choice.total for choice in choices)
    results = [
        {
            "id": choice.pk,
            "text": choice.text,
            "votes": choice.total,
            "percent": round(choice.total * 100 / total, 1) if total else 0.0,
        }
        for choice in choices
    ]
    return {"poll": poll.title, "total": total, "results": results}


class PollViewSet(viewsets.ModelViewSet):
    queryset = Poll.objects.select_related("owner").prefetch_related("choices").with_votes()
    serializer_class = PollSerializer
    permission_classes = [IsOrganizerOrReadOnly]
    filterset_class = PollFilter
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "ends_at", "votes_count"]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @extend_schema(summary="Rasm yuklash", request=PollImageSerializer, responses=PollImageSerializer)
    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def image(self, request, pk=None):
        serializer = PollImageSerializer(
            self.get_object(), data=request.data, context=self.get_serializer_context()
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @extend_schema(summary="Ovoz berish", request=VoteInputSerializer, responses={201: VoteSerializer})
    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def vote(self, request, pk=None):
        poll = self.get_object()
        if not poll.is_open:
            raise ValidationError({"detail": "Ovoz berish yopilgan."})
        data = VoteInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        choice = poll.choices.filter(pk=data.validated_data["choice"]).first()
        if choice is None:
            raise ValidationError({"choice": "Bu so'rovnomada bunday variant yo'q."})
        vote, created = Vote.objects.get_or_create(
            poll=poll, user=request.user, defaults={"choice": choice}
        )
        if not created:
            raise ValidationError({"detail": "Siz allaqachon ovoz bergansiz."})
        return Response(VoteSerializer(vote).data, status=201)

    @extend_schema(summary="Natijalar", responses=ResultSerializer)
    @action(detail=True, methods=["get"])
    def results(self, request, pk=None):
        poll = self.get_object()
        user = request.user
        can_see = not poll.is_open or (
            user.is_authenticated
            and (user.is_staff or poll.owner_id == user.id or poll.votes.filter(user=user).exists())
        )
        if not can_see:
            raise PermissionDenied("Natijani ko'rish uchun avval ovoz bering.")
        return Response(count_results(poll))

    @extend_schema(summary="Natijani CSV faylda yuklab olish", responses={200: OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def export(self, request, pk=None):
        poll = self.get_object()
        if not (request.user.is_staff or poll.owner_id == request.user.id):
            raise PermissionDenied("Faqat so'rovnoma egasi yuklab oladi.")
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="natija_{poll.pk}.csv"'
        response.write("﻿")  # Excel o'zbekcha harflarni to'g'ri ochishi uchun
        writer = csv.writer(response)
        writer.writerow(["Variant", "Ovozlar", "Foiz"])
        for row in count_results(poll)["results"]:
            # "=" bilan boshlangan matnni Excel formula deb bajarmasin
            text = f"'{row['text']}" if row["text"][0] in "=+-@" else row["text"]
            writer.writerow([text, row["votes"], row["percent"]])
        return response


class VoteViewSet(viewsets.ReadOnlyModelViewSet):
    """Foydalanuvchi faqat o'z ovozlarini ko'radi."""

    queryset = Vote.objects.select_related("poll", "choice")
    serializer_class = VoteSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["poll"]
    ordering_fields = ["created_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):
            return queryset
        return queryset.filter(user=self.request.user)
