from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from .models import Choice, Poll, Vote


class ChoiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Choice
        fields = ["id", "text"]


class PollSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True)
    owner_name = serializers.CharField(source="owner.username", read_only=True)
    votes_count = serializers.IntegerField(read_only=True, default=0)
    is_open = serializers.BooleanField(read_only=True)

    class Meta:
        model = Poll
        fields = [
            "id", "title", "description", "image", "ends_at", "is_active", "is_open",
            "owner_name", "choices", "votes_count", "created_at",
        ]
        read_only_fields = ["image"]  # rasm alohida /image/ manziliga yuklanadi

    def validate_ends_at(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("Tugash vaqti kelajakda bo'lishi kerak.")
        return value

    def validate_choices(self, choices):
        if not 2 <= len(choices) <= 10:
            raise serializers.ValidationError("Variantlar soni 2 tadan 10 tagacha bo'lsin.")
        texts = [choice["text"].strip().lower() for choice in choices]
        if len(texts) != len(set(texts)):
            raise serializers.ValidationError("Bir xil variantlar bor.")
        if self.instance and self.instance.votes.exists():
            raise serializers.ValidationError("Ovoz berish boshlangan, variantlar o'zgarmaydi.")
        return choices

    @transaction.atomic
    def create(self, validated_data):
        choices = validated_data.pop("choices")
        poll = Poll.objects.create(**validated_data)
        Choice.objects.bulk_create(Choice(poll=poll, **choice) for choice in choices)
        return poll

    @transaction.atomic
    def update(self, instance, validated_data):
        choices = validated_data.pop("choices", None)
        instance = super().update(instance, validated_data)
        if choices is not None:
            instance.choices.all().delete()
            Choice.objects.bulk_create(Choice(poll=instance, **choice) for choice in choices)
        return instance


class PollImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Poll
        fields = ["image"]
        extra_kwargs = {"image": {"required": True, "allow_empty_file": False}}


class VoteInputSerializer(serializers.Serializer):
    choice = serializers.IntegerField(help_text="Tanlangan variantning id raqami")


class VoteSerializer(serializers.ModelSerializer):
    poll_title = serializers.CharField(source="poll.title", read_only=True)
    choice_text = serializers.CharField(source="choice.text", read_only=True)

    class Meta:
        model = Vote
        fields = ["id", "poll", "poll_title", "choice", "choice_text", "created_at"]
        read_only_fields = fields


class ChoiceResultSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    text = serializers.CharField()
    votes = serializers.IntegerField()
    percent = serializers.FloatField()


class ResultSerializer(serializers.Serializer):
    poll = serializers.CharField()
    total = serializers.IntegerField()
    results = ChoiceResultSerializer(many=True)
