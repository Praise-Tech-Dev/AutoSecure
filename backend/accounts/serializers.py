"""
Declares Request and Response serializers for token-based authentication.
This ensures drf-spectacular can automatically generate interactive 
Swagger/OpenAPI input forms for the login endpoint.
"""

from rest_framework import serializers


class LoginRequestSerializer(serializers.Serializer):
    """
    Validates login credentials in the request body.
    """
    username = serializers.CharField(
        max_length=150, 
        required=True, 
        help_text="The security operator's username credentials."
    )
    password = serializers.CharField(
        max_length=128, 
        required=True, 
        write_only=True, 
        help_text="The security operator's secret password."
    )


class UserDetailSerializer(serializers.Serializer):
    """
    Serializes custom user metadata returned upon authentication.
    """
    id = serializers.IntegerField(help_text="The user unique numeric ID.")
    username = serializers.CharField(help_text="The operator's login name.")
    role = serializers.CharField(help_text="The authorized role (Admin / Security Personnel).")


class LoginResponseSerializer(serializers.Serializer):
    """
    Matches the success payload returning the session token and user details.
    """
    token = serializers.CharField(help_text="The secure static token to include in the Authorization headers.")
    user = UserDetailSerializer()