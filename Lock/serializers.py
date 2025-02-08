from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth import authenticate

from .models import *

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model=User
        fields='__all__'


class LockSerializer(serializers.ModelSerializer):
    class Meta:
        model=Lock
        fields='__all__'


class UserLockAccessSerializer(serializers.ModelSerializer):
    class Meta:
        model=UserLockAccess
        fields='__all__'


class SensorDataSerializer(serializers.ModelSerializer):
    class Meta:
        model=SensorData
        fields='__all__'


class AlertSerializer(serializers.ModelSerializer):
    class Meta:
        model=Alert
        fields='__all__'


class LogSerializer(serializers.ModelSerializer):
    class Meta:
        model=Log
        fields='__all__'


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        username = data.get('username')
        password = data.get('password')

        if username and password:
            # Authenticate the user
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError("Invalid login credentials")
        else:
            raise serializers.ValidationError("Both fields are required")

        data['user'] = user
        return data
    
    
class SignUpSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=255)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)

    def validate(self, data):
        # Check if the username is already taken
        if User.objects.filter(username=data['username']).exists():
            raise serializers.ValidationError("Username is already taken")
        
        # Check if the email is already registered
        if User.objects.filter(email=data['email']).exists():
            raise serializers.ValidationError("Email is already registered")
        
        # Check for password strength, if needed
        # e.g., length, complexity, etc.

        return data

    def create(self, validated_data):
        # Create a new user and hash the password
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )
        return user
    

class LockStatusUpdateSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(choices=Lock.status_choices)

    class Meta:
        model = Lock
        fields = ['id', 'status']

    def update(self, instance, validated_data):
        instance.status = validated_data.get('status', instance.status)
        instance.save()
        return instance