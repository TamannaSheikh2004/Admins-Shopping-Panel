from django.db import models
from django.contrib.auth.models import User

class Item(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=50, default='General')
    cost = models.IntegerField()
    quantity = models.IntegerField()
    image = models.ImageField(upload_to='item_images/', blank=True, null=True)

    def __str__(self):
        return f"{self.name} - ${self.cost} ({self.quantity} left)"

class Report(models.Model):
    item_name = models.CharField(max_length=100)
    qty = models.IntegerField()
    total_cost = models.IntegerField()
    available = models.IntegerField()
    customer_name = models.CharField(max_length=100)
    date_sold = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.item_name} sold to {self.customer_name}"

class RefillRequest(models.Model):
    item_name = models.CharField(max_length=100)
    requested_qty = models.IntegerField(default=10)
    customer_name = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Refill requested for {self.item_name}"

class Recommendation(models.Model):
    item_name = models.CharField(max_length=100)
    description = models.TextField()
    customer_name = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Review(models.Model):
    customer_name = models.CharField(max_length=100)
    content = models.TextField()
    rating = models.IntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    address = models.TextField(blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    
    def __str__(self):
        return self.user.username
