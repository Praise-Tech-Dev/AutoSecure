from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema

# Load schemas to populate Swagger request/response parameters
from .serializers import LoginRequestSerializer, LoginResponseSerializer


@extend_schema(
    request=LoginRequestSerializer,
    responses={
        200: LoginResponseSerializer,
        400: "Invalid credential parameters or bad data structure."
    },
    description="Authenticates campus security operators and dispenses active system session token keys.",
    auth=[] # Bypasses global authentication requirements for easy Swagger testing
)
@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """
    Authenticates security operators using their username and password.
    Returns a dynamic authorization token and user metadata (ID, Username, Role).
    """
    # 1. Parse and validate parameters using our Request Serializer
    serializer = LoginRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    username = serializer.validated_data['username']
    password = serializer.validated_data['password']

    # 2. Run authentication against custom accounts.User model
    user = authenticate(request, username=username, password=password)
    
    if user is None:
        return Response(
            {'detail': 'Invalid username or password.'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # 3. Securely fetch or spin up an active session token
    token, _ = Token.objects.get_or_create(user=user)
    
    # 4. Map the response metadata cleanly
    response_data = {
        'token': token.key,
        'user': {
            'id': user.id,
            'username': user.username,
            'role': getattr(user, 'role', 'Security Personnel'),
        }
    }
    
    return Response(response_data, status=status.HTTP_200_OK)