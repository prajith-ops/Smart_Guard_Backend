from rest_framework import viewsets
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import *

class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset=User.objects.all()
    serializer_class=UserSerializer


class LockViewSet(viewsets.ModelViewSet):
    queryset=Lock.objects.all()
    serializer_class=LockSerializer


class UserLockAccessViewSet(viewsets.ModelViewSet):
    queryset=UserLockAccess.objects.all()
    serializer_class=UserLockAccessSerializer


class SensorDataViewSet(viewsets.ModelViewSet):
    queryset=SensorData.objects.all()
    serializer_class=SensorDataSerializer


class AlertViewSet(viewsets.ModelViewSet):
    queryset=Alert.objects.all()
    serializer_class=AlertSerializer


class LogViewSet(viewsets.ModelViewSet):
    queryset=Log.objects.all()
    serializer_class=LogSerializer


class LoginView(APIView):
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            user = serializer.validated_data['user']
            refresh = RefreshToken.for_user(user)  # Generate JWT token
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class SignUpView(APIView):
    def post(self, request):
        # Serialize the input data
        serializer = SignUpSerializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            # Create the user and get the instance
            user = serializer.save()

            # Generate refresh and access tokens for the new user
            refresh = RefreshToken.for_user(user)

            # Return both tokens in the response
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_201_CREATED)

        # Return validation errors if any
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    
class LockStatusUpdateView(APIView):
    """
    API to update the status of a lock.
    """

    def post(self, request):
        lock_id = request.data.get('id')
        new_status = request.data.get('status')

        # Validate lock exists
        lock = get_object_or_404(Lock, id=lock_id)

        # Serialize and validate data
        serializer = LockStatusUpdateSerializer(instance=lock, data={'status': new_status}, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({'message': 'Lock status updated successfully.', 'data': serializer.data}, status=status.HTTP_200_OK)
        return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)