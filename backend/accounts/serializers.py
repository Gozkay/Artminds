from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from artworks.models import Category

from .models import get_profile

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(min_length=3, max_length=30)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    preferred_categories = serializers.ListField(child=serializers.CharField(), required=False)

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate(self, attrs):
        probe = User(username=attrs.get("username"), email=attrs.get("email"))
        try:
            validate_password(attrs["password"], probe)
        except Exception as exc:
            raise serializers.ValidationError({"password": list(getattr(exc, "messages", [str(exc)]))})
        return attrs

    def create(self, validated):
        cats = validated.pop("preferred_categories", [])
        user = User.objects.create_user(username=validated["username"], email=validated["email"],
                                        password=validated["password"])
        profile = get_profile(user)
        if cats:
            profile.preferred_categories.set(Category.objects.filter(slug__in=cats))
        return user


def user_payload(user):
    profile = get_profile(user)
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "date_joined": user.date_joined,
        "bio": profile.bio,
        "preferred_categories": list(profile.preferred_categories.values_list("slug", flat=True)),
        "preferred_styles": profile.preferred_styles,
        "is_staff": user.is_staff,
    }


class ProfileUpdateSerializer(serializers.Serializer):
    bio = serializers.CharField(required=False, allow_blank=True, max_length=500)
    preferred_categories = serializers.ListField(child=serializers.CharField(), required=False)
    preferred_styles = serializers.ListField(child=serializers.CharField(max_length=80), required=False, max_length=10)

    def update_profile(self, user):
        profile = get_profile(user)
        data = self.validated_data
        if "bio" in data:
            profile.bio = data["bio"]
        if "preferred_styles" in data:
            profile.preferred_styles = data["preferred_styles"]
        profile.save()
        if "preferred_categories" in data:
            profile.preferred_categories.set(Category.objects.filter(slug__in=data["preferred_categories"]))
