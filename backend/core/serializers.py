from django.contrib.contenttypes.models import ContentType
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from .models import Vote
from users.models import User


class VoteSerializer(serializers.ModelSerializer):
    """
    Serializer for handling vote actions on different content types (e.g., Phrase, Word).
    """

    user = serializers.SlugRelatedField(
        queryset=User.objects.all(), slug_field="username", required=False
    )
    value = serializers.ChoiceField(choices=Vote.VOTE_CHOICES, required=True)

    class Meta:
        model = Vote
        fields = ["user", "value", "voted_at"]
        extra_kwargs = {
            "user": {"read_only": True},
        }

    def create(self, validated_data):
        """
        Create or update a vote for a specific content object (Phrase, Word, Definition, etc.).
        """
        user = self.context["request"].user
        value = validated_data.get("value")
        view = self.context["view"]
        target = view.get_target_object(view.kwargs)

        if target.contributor == user:
            raise PermissionDenied("You cannot vote on your own entries.")

        # Create or update the vote record
        vote, created = Vote.objects.get_or_create(
            user=user,
            content_type=ContentType.objects.get_for_model(target),
            object_id=target.pk,
            defaults={"value": value},
        )

        if not created:
            # Update the vote value if it already exists
            vote.value = value
            vote.save()

        return vote


class DynamicFieldsSerializer(serializers.ModelSerializer):
    """
    A serializer that allows dynamic inclusion of fields.
    Only fields listed in the 'fields' argument will be included.
    """

    def __init__(self, *args, **kwargs):
        # Remove the 'fields' argument before passing it to the superclass
        fields = kwargs.pop("fields", None)

        # Initialize the superclass with the remaining arguments
        super().__init__(*args, **kwargs)

        if fields is not None:
            # Only include the specified fields
            allowed = set(fields)
            existing = set(self.fields)
            for field_name in existing - allowed:
                self.fields.pop(field_name)
