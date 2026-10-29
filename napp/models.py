from django.db import models
from django.contrib.auth.hashers import make_password,check_password
import datetime
import os


def getFileName(request,filename):
    now_time=datetime.datetime.now().strftime("%Y%m%d%H:%M:%S")
    new_filename="%s%s"%(now_time,filename)
    return os.path.join('uploads/',new_filename)

class signup(models.Model):
    name = models.CharField(max_length=100,blank=False,null=False)
    phno = models.CharField(max_length=10,blank=False,null=False)
    email = models.EmailField(max_length=100, unique=True)
    password = models.CharField(max_length=100)
    confirm = models.CharField(max_length=100)
    
    class Meta:
        db_table = "signup"
        ordering = ["name"]

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    image = models.ImageField(upload_to=getFileName, null=True, blank=True)
    description = models.CharField(max_length=255)
    status = models.BooleanField(default=True)

    class Meta:
        db_table = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products")
    name = models.CharField(max_length=150)
    image = models.URLField(max_length=500)
    vendor = models.CharField(max_length=100)
    product_code = models.CharField(max_length=20, unique=True)
    quantity = models.IntegerField(default=0)
    original_price = models.DecimalField(max_digits=10, decimal_places=2)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    offer_percentage = models.IntegerField(default=0)
    description = models.CharField(max_length=255)
    status = models.BooleanField(default=True)
    trending = models.BooleanField(default=False)
    source_db = models.CharField(max_length=10)

    class Meta:
        db_table = "products"
        ordering = ["name"]

    def __str__(self):
        return self.name

class Order(models.Model):
    STATUS_CHOICES = [
        ("placed", "Placed"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]
    customer = models.ForeignKey(signup, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="placed")
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "orders"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} ({self.status})"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)   

    class Meta:
        db_table = "order_items"
class CartItem(models.Model):
    customer = models.ForeignKey(signup, on_delete=models.CASCADE, related_name="cart_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="cart_items")
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cart_items"
        ordering = ["-added_at"]

class Favourite(models.Model):
    user = models.ForeignKey(
        signup,
        on_delete=models.CASCADE,
        related_name="favorites"
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="favorited_by"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "favourite"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product"],
                name="unique_favorite_per_user"
            )
        ]

    def __str__(self):
        return f"{self.user.name} - {self.product.name}"
class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=100)
    subject = models.CharField(max_length=150, blank=True)
    message = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = "contact_messages"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} - {self.subject or 'No subject'}"