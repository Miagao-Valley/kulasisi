from django.shortcuts import get_object_or_404
from django.contrib.auth import update_session_auth_hash
from django.db.models import Avg, FloatField
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework import generics
from rest_framework.filters import SearchFilter, OrderingFilter

from languages.models import LanguageProficiency
from utils.subqueries import related_total
from .models import User
from .stats import user_stats
from .serializers import (
    UserSerializer,
    ChangeEmailSerializer,
    ChangePhoneNumberSerializer,
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    DeleteUserSerializer,
)


class ListUserView(generics.ListAPIView):
    queryset = User.objects.filter(is_active=True)
    serializer_class = UserSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ["first_name", "last_name", "username"]
    ordering_fields = [
        "username",
        "reputation",
        "num_languages",
        "avg_proficiency",
        "phrase_count",
        "translation_count",
        "word_count",
        "definition_count",
        "vote_count",
        "date_joined",
        "last_login",
    ]
    ordering = ["username"]

    def get_queryset(self):
        queryset = super().get_queryset()

        proficiencies = LanguageProficiency.objects.all()
        queryset = queryset.annotate(
            **user_stats(),
            num_languages=related_total(proficiencies, "user"),
            avg_proficiency=related_total(
                proficiencies, "user", Avg("level"), FloatField()
            ),
        ).prefetch_related("language_proficiencies__lang")

        return queryset


class CreateUserView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer


class RetrieveUserView(generics.RetrieveAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    lookup_field = "username"


class UpdateUserView(generics.UpdateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    lookup_field = "username"
    permission_classes = [IsAuthenticated]

    def get_object(self):
        user = get_object_or_404(User, username=self.kwargs["username"])

        if user != self.request.user:
            raise PermissionDenied(
                detail="You do not have permission to update this account."
            )

        return user


class ChangeEmailView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangeEmailSerializer

    def post(self, request, *args, **kwargs):
        user = get_object_or_404(User, username=self.kwargs["username"])

        if user != request.user:
            raise PermissionDenied(
                detail="You do not have permission to change this account's email."
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user.email = serializer.validated_data["new_email"]
        user.save()

        return Response({"new_email": user.email}, status=status.HTTP_200_OK)


class ChangePhoneNumberView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePhoneNumberSerializer

    def post(self, request, *args, **kwargs):
        user = get_object_or_404(User, username=self.kwargs["username"])

        if user != request.user:
            raise PermissionDenied(
                detail="You do not have permission to change this account's phone number."
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user.phone_number = serializer.validated_data["new_phone_number"]
        user.save()

        return Response(
            {"new_phone_number": user.phone_number}, status=status.HTTP_200_OK
        )


class ChangePasswordView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def post(self, request, *args, **kwargs):
        user = get_object_or_404(User, username=self.kwargs["username"])

        if user != request.user:
            raise PermissionDenied(
                detail="You do not have permission to change this account's password."
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user.set_password(serializer.validated_data["new_password"])
        user.save()

        update_session_auth_hash(request, user)

        # Existing tokens stop working, so this session needs new ones.
        refresh = CustomTokenObtainPairSerializer.get_token(user)

        return Response(
            {
                "detail": "Password changed successfully.",
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_200_OK,
        )


class DeleteUserView(generics.DestroyAPIView):
    queryset = User.objects.all()
    serializer_class = DeleteUserSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "username"

    def get_object(self):
        user = get_object_or_404(User, username=self.kwargs["username"])

        if user != self.request.user:
            raise PermissionDenied(
                detail="You do not have permission to delete this account."
            )

        return user

    def perform_destroy(self, instance):
        serializer = self.get_serializer(data=self.request.data)
        serializer.is_valid(raise_exception=True)

        instance.close_account()
