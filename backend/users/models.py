from uuid import uuid4

from django.db import models, transaction
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """
    Custom user model that includes additional fields for profile and reputation system.
    """

    email = models.EmailField(
        unique=True, blank=False, null=False, help_text="The user's email address."
    )
    phone_number = models.CharField(
        max_length=15, blank=True, null=True, help_text="The user's phone number."
    )
    first_name = models.CharField(
        max_length=30, blank=True, null=True, help_text="The user's first name."
    )
    last_name = models.CharField(
        max_length=30, blank=True, null=True, help_text="The user's last name."
    )
    date_of_birth = models.DateField(
        blank=True, null=True, help_text="The user's date of birth."
    )
    location = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="The user's location (e.g., city, country).",
    )
    gender = models.CharField(
        max_length=10,
        choices=[
            ("M", "Male"),
            ("F", "Female"),
            ("O", "Other"),
            ("N", "Prefer not to say"),
        ],
        blank=True,
        null=True,
        help_text="The user's gender.",
    )
    bio = models.TextField(
        max_length=200,
        blank=True,
        null=True,
        help_text="A short biography about the user.",
    )
    website = models.URLField(
        blank=True, null=True, help_text="The user's personal or professional website."
    )

    def get_reputation(self):
        """Calculates the user's reputation based on their contributions and votes."""
        base_points = self.phrases.count() + self.translations.count()

        UPVOTE_POINT = 10
        DOWNVOTE_POINT = -2
        upvote_points = self.votes.filter(value=1).count() * UPVOTE_POINT
        downvote_points = self.votes.filter(value=-1).count() * DOWNVOTE_POINT

        return base_points + upvote_points + downvote_points

    def __str__(self):
        return self.username

    def close_account(self):
        """Deletes the user, or anonymizes them if they have contributions."""
        try:
            self.delete()
        except models.ProtectedError:
            self.anonymize()

    def anonymize(self):
        """
        Removes the user's personal details and login, but keeps the account so
        that their contributions stay in place.
        """
        self.username = f"deleted-{uuid4().hex[:12]}"
        self.email = f"{self.username}@deleted.invalid"
        self.first_name = "Deleted"
        self.last_name = "user"
        self.phone_number = None
        self.date_of_birth = None
        self.location = None
        self.gender = None
        self.bio = None
        self.website = None
        self.last_login = None
        self.is_active = False
        self.is_staff = False
        self.is_superuser = False
        self.set_unusable_password()

        with transaction.atomic():
            self.save()
            self.groups.clear()
            self.user_permissions.clear()
            self.language_proficiencies.all().delete()
            self.wordle_games.all().delete()

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
