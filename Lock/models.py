import random
from django.db import models
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User


class Lock(models.Model):
    status_choices = (
        ('Locked', 'Locked'),
        ('Open', 'Open')
    )

    name = models.CharField(max_length=50)
    status = models.CharField(max_length=6, choices=status_choices, default="Locked")
    created_at = models.DateTimeField(auto_now_add=True)  # Tracks first creation time
    last_updated = models.DateTimeField(auto_now=True)  # Tracks updates
    connection_id = models.PositiveIntegerField(unique=True, editable=False)

    def save(self, *args, **kwargs):
        is_new = self.pk is None  # Check if this is a new Lock instance

        if is_new:
            self.connection_id = self.generate_unique_connection_id()

        original = Lock.objects.filter(pk=self.pk).first() if not is_new else None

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

    @staticmethod
    def generate_unique_connection_id():
        """Generate a unique 8-digit connection ID."""
        while True:
            connection_id = random.randint(10000000, 99999999)  # 8-digit number
            if not Lock.objects.filter(connection_id=connection_id).exists():
                return connection_id

    def delete(self, *args, **kwargs):
        Log.objects.create(
            lock=self,
            event_type="lock_deleted",
            description=f"Lock '{self.name}' was deleted."
        )
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.id} -> {self.name}"


class UserLockAccess(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    lock = models.ForeignKey(Lock, on_delete=models.CASCADE)
    access_granted = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'lock')  # Ensure uniqueness

    def clean(self):
        if self.pk:  # If the object already exists, prevent modification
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
        alerts = []
        if self.vibration_detected:
            alert = Alert.objects.create(
                lock=self.lock,
                alert_type="vibration",
                alert_message="Vibration detected on the lock device!"
            )
            alerts.append(alert.alert_message)

        if self.device_tilted:
            alert = Alert.objects.create(
                lock=self.lock,
                alert_type="tilt",
                alert_message="Device has been tilted beyond the threshold!"
            )
            alerts.append(alert.alert_message)

        if alerts:
            Log.objects.create(
                lock=self.lock,
                event_type="alert",
                description=" | ".join(alerts)
            )

    def __str__(self):
        return f"{self.lock.id} at {self.timestamp}"


class Alert(models.Model):
    alert_type_choices = (
        ('tilt', 'Tilt'),
        ('vibration', 'Vibration'),
    )

    lock = models.ForeignKey(Lock, on_delete=models.CASCADE)
    alert_type = models.CharField(max_length=50, choices=alert_type_choices)
    alert_message = models.TextField()
    detected_time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Alert {self.lock.id}:{self.lock.name} - {self.alert_type} at {self.detected_time}"


class Log(models.Model):
    event_type_choices = (
        ('lock_created', 'Lock Created'),
        ('lock_updated', 'Lock Updated'),
        ('lock_deleted', 'Lock Deleted'),
        ('access_granted', 'Access Granted'),
        ('access_revoked', 'Access Revoked'),
        ('alert', 'Alert'),
    )

    lock = models.ForeignKey(Lock, on_delete=models.CASCADE)
    event_type = models.CharField(max_length=50, choices=event_type_choices)
    description = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.event_type} - {self.description} at {self.timestamp}"