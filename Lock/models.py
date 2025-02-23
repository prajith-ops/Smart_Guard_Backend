import random
from django.db import models
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
import uuid


class Lock(models.Model):
    status_choices = (
        ('Locked', 'Locked'),
        ('Open', 'Open')
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=50)
    status = models.CharField(max_length=6, choices=status_choices, default="Locked")
    created_at = models.DateTimeField(auto_now_add=True)  # Tracks first creation time
    last_updated = models.DateTimeField(auto_now=True)  # Tracks updates

    def save(self, *args, **kwargs):
        is_new = self._state.adding  # True if it's a new instance

        original = None if is_new else Lock.objects.filter(pk=self.pk).first()

        super().save(*args, **kwargs)  # Save before logging

        if is_new:
            Log.objects.create(
                lock=self,
                event_type="lock_created",
                description=f"Lock '{self.name}' was created with status '{self.status}'."
            )
        else:
            if original and original.name != self.name:
                Log.objects.create(
                    lock=self,
                    event_type="lock_updated",
                    description=f"Lock name changed from '{original.name}' to '{self.name}'."
                )

            if original and original.status != self.status:
                Log.objects.create(
                    lock=self,
                    event_type="lock_updated",
                    description=f"Lock '{self.name}' status changed from '{original.status}' to '{self.status}'."
                )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.id} -> {self.name}"


class UserLockAccess(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    lock = models.ForeignKey(Lock, on_delete=models.CASCADE)
    access_granted = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'lock')  # Ensure uniqueness
        ordering = ['-access_granted']

    def clean(self):
        if self.pk and UserLockAccess.objects.filter(pk=self.pk).exists():
            raise ValidationError("UserLockAccess entries cannot be modified after creation. Delete and recreate if needed.")


    def save(self, *args, **kwargs):
        self.full_clean()  # Ensures validation is enforced
        super().save(*args, **kwargs)

        # Log access granted
        Log.objects.create(
            lock=self.lock,
            event_type="access_granted",
            description=f"Access granted to user '{self.user.username}' for lock '{self.lock.name}'."
        )

    def delete(self, *args, **kwargs):
        # Log access removal before deleting
        Log.objects.create(
            lock=self.lock,
            event_type="access_revoked",
            description=f"Access for user '{self.user.username}' to lock '{self.lock.name}' was revoked."
        )
        super().delete(*args, **kwargs)
        
    def __str__(self):
        return f"{self.user.id}:{self.user.username} -> {self.lock.id}:{self.lock.name}"


class SensorData(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lock = models.ForeignKey(Lock, on_delete=models.CASCADE)
    timestamp = models.DateTimeField(auto_now_add=True)

    # Accelerometer data
    accel_x = models.FloatField()
    accel_y = models.FloatField()
    accel_z = models.FloatField()

    # Gyroscope data
    gyro_x = models.FloatField()
    gyro_y = models.FloatField()
    gyro_z = models.FloatField()

    # Tilt angles
    roll = models.FloatField()
    pitch = models.FloatField()

    # Vibration detection
    vibration_detected = models.BooleanField(default=False)

    # Device Tilted
    device_tilted = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)  # Save the SensorData instance first

        # Create alerts if conditions are met
        if self.vibration_detected:
            alert_message="Vibration detected on the lock device!"

            alert = Alert.objects.create(
                lock=self.lock,
                alert_type="vibration",
                alert_message=alert_message
            )

            Log.objects.create(
                lock=self.lock,
                event_type="alert",
                description= alert_message
            )

        if self.device_tilted:
            alert_message="Device has been tilted beyond the threshold!"

            alert = Alert.objects.create(
                lock=self.lock,
                alert_type="tilt",
                alert_message=alert_message
            )

            Log.objects.create(
                lock=self.lock,
                event_type="alert",
                description= alert_message
            )

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.lock.id} at {self.timestamp}"


class Alert(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    alert_type_choices = (
        ('tilt', 'Tilt'),
        ('vibration', 'Vibration'),
    )

    lock = models.ForeignKey(Lock, on_delete=models.CASCADE)
    alert_type = models.CharField(max_length=50, choices=alert_type_choices)
    alert_message = models.TextField()
    detected_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-detected_time']

    def __str__(self):
        return f"Alert {self.lock.id}:{self.lock.name} - {self.alert_type} at {self.detected_time}"


class Log(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type_choices = (
        ('lock_created', 'Lock Created'),
        ('lock_updated', 'Lock Updated'),
        ('access_granted', 'Access Granted'),
        ('access_revoked', 'Access Revoked'),
        ('alert', 'Alert'),
    )

    lock = models.ForeignKey(Lock, on_delete=models.CASCADE)
    event_type = models.CharField(max_length=50, choices=event_type_choices)
    description = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.event_type} - {self.description} at {self.timestamp}"