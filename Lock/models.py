from django.db import models
from django.contrib.auth.models import User

from django.db import models

class Lock(models.Model):
    status_choices = (
        ('Locked', 'Locked'),
        ('Open', 'Open')
    )

    name = models.CharField(max_length=50)
    status = models.CharField(max_length=6, choices=status_choices, default="Locked")
    last_updated = models.DateTimeField(auto_now=True)
    connection_id = models.PositiveIntegerField(unique=True, editable=False)

    def save(self, *args, **kwargs):
        if not self.connection_id:
            self.connection_id = self.generate_unique_connection_id()
        super().save(*args, **kwargs)

    @staticmethod
    def generate_unique_connection_id():
        """
        Generate a unique 8-digit connection ID.
        """
        last_lock = Lock.objects.order_by('id').last()
        if last_lock:
            return last_lock.connection_id + 1
        else:
            return 10000000  # Start from 8 digits

    def __str__(self):
        return f"{self.id} -> {self.name}"
    

class UserLockAccess(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    lock=models.ForeignKey(Lock,on_delete=models.CASCADE)
    access_granted=models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.id}:{self.user.username} -> {self.lock.id}:{self.lock.name}"
    

class SensorData(models.Model):
    lock=models.ForeignKey(Lock,on_delete=models.CASCADE)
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

    def __str__(self):
        return f"{self.lock.id} at {self.timestamp}"
    

class Alert(models.Model):
    alert_type_choices=(
        ('tamper','Tamper'),
        ('vibration','Vibration'),
    )

    lock=models.ForeignKey(Lock,on_delete=models.CASCADE)
    alert_type=models.CharField(max_length=50,choices=alert_type_choices)
    detected_time=models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Alert {self.lock.id}:{self.lock.name} - {self.alert_type} at {self.detected_time}"
