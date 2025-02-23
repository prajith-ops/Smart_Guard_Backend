from rest_framework import viewsets
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.core.mail import send_mail
from django.utils.timezone import now, timedelta
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.shortcuts import redirect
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
    

def send_alert_email(lock):
    """Send an email notification to all users with access to the lock if frequent alerts are detected."""
    time_threshold = now() - timedelta(minutes=1)  # Define time window
    alert_count = Alert.objects.filter(lock=lock, detected_time__gte=time_threshold).count()
    
    if alert_count >= 1:  # Threshold for frequent alerts
        users = UserLockAccess.objects.filter(lock=lock).values_list('user__email', flat=True)
        recipient_list = list(users)
        
        if recipient_list:
            send_mail(
                subject=f"Frequent Alerts for Lock: {lock.name}",
                message=f"There have been {alert_count} alerts triggered for lock '{lock.name}' in the past 10 minutes. Please check immediately.",
                from_email="rasp@smartguard.space",
                recipient_list=recipient_list,
                fail_silently=False,
            )

@receiver(post_save, sender=Alert)
def check_frequent_alerts(sender, instance, **kwargs):
    """Check for frequent alerts and notify users via email when an alert is created."""
    send_alert_email(instance.lock)