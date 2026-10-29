from .customer_auth import get_customer
from .models import CartItem, Favourite


def customer(request):
    cust = get_customer(request)
    if cust is None:
        return {"customer": None}
    return {
        "customer": cust,
        "cart_count": CartItem.objects.filter(customer=cust).count(),
        "fav_count": Favourite.objects.filter(user=cust).count(),
    }