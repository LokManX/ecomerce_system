from django.db import models

class Notification(models.Model):
    recipient_id = models.IntegerField(null=True, blank=True)
    message = models.TextField()
    status = models.CharField(max_length=20, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"To: {self.recipient} - {self.status}"
