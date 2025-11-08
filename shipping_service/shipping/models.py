from django.db import models

class Shipment(models.Model):
    order_id = models.IntegerField()
    address = models.TextField()
    status = models.CharField(max_length=20, default='Processing')
    shipped_at = models.DateTimeField(null=True, blank=True)
