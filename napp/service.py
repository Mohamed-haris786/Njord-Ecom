from django.db import transaction
from django.db.models import F

from .models import Order, OrderItem, Product


class StockError(Exception):
    """Product illa, inactive, illa stock podhaadhu."""


@transaction.atomic
def place_order(customer, cart):
    """cart = {product_id: quantity}. Order create panni stock kuraikkum, ellam illa onnum illa."""
    cart = {int(pid): int(qty) for pid, qty in cart.items() if int(qty) > 0}
    if not cart:
        raise StockError("Cart is empty.")

    # Rendu peru last item-a ore neram edukka koodadhu, adhanaala rows-a lock pannum.
    products = {p.pk: p for p in
                Product.objects.select_for_update().filter(pk__in=cart, status=True).order_by("pk")}

    order = Order.objects.create(customer=customer)
    total = 0
    for pid, qty in cart.items():
        product = products.get(pid)
        if product is None:
            raise StockError("A product in your cart is no longer available.")
        if product.quantity < qty:
            raise StockError(f"Only {product.quantity} left for {product.name}.")
        Product.objects.filter(pk=pid).update(quantity=F("quantity") - qty)
        OrderItem.objects.create(order=order, product=product, quantity=qty, price=product.selling_price)
        total += product.selling_price * qty

    order.total = total
    order.save(update_fields=["total"])
    return order


@transaction.atomic
def cancel_order(order):
    """Order cancel panni quantity-a thirumba stock-la serkkum."""
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status in ("cancelled", "delivered"):
        raise StockError(f"Order #{order.pk} is already {order.status}.")
    for item in order.items.all():
        Product.objects.filter(pk=item.product_id).update(quantity=F("quantity") + item.quantity)
    order.status = "cancelled"
    order.save(update_fields=["status"])
    return order