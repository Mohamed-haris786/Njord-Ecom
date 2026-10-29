from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.core.paginator import Paginator
from django.db.models import Prefetch, F, Q
from django.http import Http404
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.db import transaction
from .customer_auth import get_customer, login_customer, logout_customer,customer_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.shortcuts import redirect, render, get_object_or_404

from .models import (
    signup as SignupUser,
    Category,
    Product,
    Order,
    OrderItem,
    CartItem,
    Favourite,
    ContactMessage,
)
def home(request):
    categories = Category.objects.filter(status=True)[:12]
    trending = Product.objects.filter(status=True, trending=True, offer_percentage__gt = 8 ).order_by("-offer_percentage")[:16]
    return render(request, 'njord_hero.html', {"categories": categories, "trending": trending})

def category_products(request, pk):
    category = get_object_or_404(Category, pk=pk, status=True)
    products = category.products.filter(status=True)
    return render(request, 'category.html', {"category": category, "products": products})

def signup(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        phno = request.POST.get('phno')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm = request.POST.get('confirm')
        if password != confirm:
            messages.error(request, "Passwords do not match.")
            return render(request, 'sign_up.html')
        elif len(phno) != 10:
            messages.error(request, "Phone number must be 10 digits.")
            return render(request, 'sign_up.html')
        elif not name or not phno or not email or not password or not confirm:
            messages.error(request, "All fields are required.")
            return render(request, 'sign_up.html')
        elif not email.endswith('@gmail.com'):
            messages.error(request, "Email must be a valid Gmail address.")
            return render(request, 'sign_up.html')
        elif not any(char.isdigit() for char in password):
            messages.error(request, "Password must contain at least one number.")
            return render(request, 'sign_up.html')
        elif len(password) < 8:
            messages.error(request, "Password must be at least 8 characters long.")
            return render(request, 'sign_up.html')
        else:
            user = SignupUser.objects.create(
                name=name,
                phno=phno,
                email=email.strip().lower(),
                password=make_password(password),
                confirm=make_password(confirm),
            )
            request.session["user_id"] = user.pk
            return render(request, 'njord_hero.html')
    return render(request, 'sign_up.html')

def signin(request):
    if get_customer(request):
        return redirect("home")
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        user = SignupUser.objects.filter(email__iexact=email).first()
        if user and check_password(password, user.password):
            login_customer(request, user)
            messages.success(request, f"Welcome back, {user.name}!")
            return redirect("home")
        messages.error(request, "Invalid email or password.")
    return render(request, "sign_in.html")
@require_POST
def logout(request):
    request.session.flush()
    logout_customer(request)
    messages.success(request, "You have been signed out.")
    return redirect("home")
 
def product_list(request):
    products = Product.objects.filter(
        status=True,
        category__status=True
    ).select_related("category")

    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category")
    offers = request.GET.get("offers")

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(vendor__icontains=query) |
            Q(product_code__icontains=query)
        )

    if category_id and category_id.isdigit():
        products = products.filter(category_id=int(category_id))

    if offers == "1":
        products = products.filter(offer_percentage__gt=0)

    categories = Category.objects.filter(status=True)

    return render(request, "product_list.html", {
        "products": products,
        "categories": categories,
        "query": query,
        "selected_category": category_id,
        "offers": offers,
    })


def product_detail(request, pk):
    # 1. mudhala product edukkanum
    product = get_object_or_404(
        Product,
        pk=pk,
        status=True,
        category__status=True,
    )

    related_products = Product.objects.filter(
        category=product.category,
        status=True,
        category__status=True,
    ).exclude(pk=product.pk)[:12]

    # 2. appuram favourite check (product ippo irukku)
    cust = get_customer(request)
    is_fav = bool(cust and Favourite.objects.filter(user=cust, product=product).exists())

    return render(request, "product_details.html", {
        "product": product,
        "related_products": related_products,
        "is_fav": is_fav,
    })
def navbar_user(request):
    user = None
    cart_count = 0
    favorite_count = 0

    user_id = request.session.get("user_id")

    if user_id:
        user = SignupUser.objects.filter(pk=user_id).first()

        if user:
            # CartItem uses the field name "customer"
            cart_count = CartItem.objects.filter(
                customer=user
            ).count()

            # Favourite uses the field name "user"
            favorite_count = Favourite.objects.filter(
                user=user
            ).count()

    return {
        "nav_user": user,
        "cart_count": cart_count,
        "favorite_count": favorite_count,
    }
def _qty(request):
    try:
        return max(int(request.POST.get("quantity", 1)), 1)
    except ValueError:
        return 1


@require_POST
@customer_required
def add_to_cart(request, pk):
    cust = get_customer(request)
    product = get_object_or_404(Product, pk=pk, status=True, category__status=True)
    if product.quantity < 1:
        messages.error(request, "Sorry, this product is out of stock.")
        return redirect("product_detail", pk=pk)
    item, _ = CartItem.objects.get_or_create(customer=cust, product=product, defaults={"quantity": 0})
    item.quantity = min(item.quantity + _qty(request), product.quantity)
    item.save(update_fields=["quantity"])
    messages.success(request, f"{product.name} added to your cart.")
    return _back(request, reverse("product_detail", args=[pk]))


@require_POST
@customer_required
def toggle_favorite(request, pk):
    cust = get_customer(request)
    product = get_object_or_404(Product, pk=pk, status=True, category__status=True)
    fav, created = Favourite.objects.get_or_create(user=cust, product=product)
    if created:
        messages.success(request, "Added to your favourites.")
    else:
        fav.delete()
        messages.info(request, "Removed from your favourites.")
    return _back(request, reverse("product_detail", args=[pk]))


@require_POST
@customer_required
def order_now(request, pk):
    cust = get_customer(request)
    qty = _qty(request)
    with transaction.atomic():
        product = get_object_or_404(
            Product.objects.select_for_update(),
            pk=pk, status=True, category__status=True,
        )
        if product.quantity < qty:
            messages.error(request, f"Only {product.quantity} left in stock.")
            return redirect("product_detail", pk=pk)
        product.quantity -= qty            # stock kuraiyum
        product.save(update_fields=["quantity"])
        order = Order.objects.create(customer=cust, total=product.selling_price * qty)
        OrderItem.objects.create(order=order, product=product,
                                 quantity=qty, price=product.selling_price)
    messages.success(request, f"Order #{order.pk} placed for {product.name}.")
    return redirect("product_detail", pk=pk)
def _back(request, fallback):
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect(fallback)
# ----------------------------------------------------------------- cart
@customer_required
def cart_view(request):
    cust = get_customer(request)
    items = list(CartItem.objects.filter(customer=cust).select_related("product__category"))
    total = 0
    has_unavailable = False
    for item in items:
        item.line_total = item.product.selling_price * item.quantity
        item.unavailable = (not item.product.status) or item.product.quantity < item.quantity
        if item.unavailable:
            has_unavailable = True
        else:
            total += item.line_total
    return render(request, "cart.html", {
        "items": items, "total": total, "has_unavailable": has_unavailable,
    })


@require_POST
@customer_required
def cart_update(request, pk):
    item = get_object_or_404(CartItem, customer=get_customer(request), product_id=pk)
    qty = _qty(request)
    if qty > item.product.quantity:
        qty = item.product.quantity
        messages.info(request, f"Only {qty} available for {item.product.name}.")
    if qty < 1:
        item.delete()
    else:
        item.quantity = qty
        item.save(update_fields=["quantity"])
    return redirect("cart")


@require_POST
@customer_required
def cart_remove(request, pk):
    CartItem.objects.filter(customer=get_customer(request), product_id=pk).delete()
    messages.info(request, "Item removed from your cart.")
    return redirect("cart")


@require_POST
@customer_required
def cart_checkout(request):
    cust = get_customer(request)
    items = list(CartItem.objects.filter(customer=cust))
    if not items:
        messages.info(request, "Your cart is empty.")
        return redirect("cart")

    with transaction.atomic():
        products = {
            p.pk: p for p in
            Product.objects.select_for_update().filter(pk__in=[i.product_id for i in items])
        }
        # mudhala ella items-um stock-la irukkaanu check
        for i in items:
            p = products[i.product_id]
            if not p.status or p.quantity < i.quantity:
                messages.error(request, f"'{p.name}': only {p.quantity} left. Please update your cart.")
                return redirect("cart")

        order = Order.objects.create(customer=cust, total=0)
        total = 0
        for i in items:
            p = products[i.product_id]
            p.quantity -= i.quantity                 # stock kuraiyum
            p.save(update_fields=["quantity"])
            OrderItem.objects.create(order=order, product=p,
                                     quantity=i.quantity, price=p.selling_price)
            total += p.selling_price * i.quantity
        order.total = total
        order.save(update_fields=["total"])
        CartItem.objects.filter(customer=cust).delete()

    messages.success(request, f"Order #{order.pk} placed successfully!")
    return redirect("cart")


# ----------------------------------------------------------- favourites
@customer_required
def favourites_view(request):
    favs = Favourite.objects.filter(user=get_customer(request)).select_related("product__category")
    return render(request, "favourites.html", {"favs": favs})

INFO_PAGES = {
    "transit": ("Transit & Port Duties",
                "Orders are packed within 1-2 working days.",
                " Delivery takes 3-7 working days depending on your port. Shipping charges, if any, are shown before you place the order."),
    "refunds": ("Returns & Tributes (Refunds)",
                "You may return an unused item within 7 days of delivery.",
                " Once we receive and inspect it, the refund is sent to your original payment method within 5-7 working days. if you want to coutact us go to home and click contact page"),
    "faq": ("Merchant Guild FAQ",
            "How do I order? ",
            "step 1 : Open a product ",
            "step 2 : choose a quantity and tap Order Now, or add items to your cart. ",
            "Can I cancel? Yes, while the order is still in Placed status, from the Orders page."),
}


def info_page(request, slug):
    page = INFO_PAGES.get(slug)
    if not page:
        raise Http404
    return render(request, "info_page.html", {"title": page[0], "body": page[1]})


@customer_required
def orders_view(request):
    orders = (Order.objects.filter(customer=get_customer(request))
              .prefetch_related("items__product"))
    return render(request, "orders.html", {"orders": orders})


@require_POST
@customer_required
def order_cancel(request, pk):
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(),
                                  pk=pk, customer=get_customer(request))
        if order.status != "placed":
            messages.error(request, f"Order #{order.pk} is already {order.status}.")
            return redirect("orders")
        for it in order.items.all():
            Product.objects.filter(pk=it.product_id).update(quantity=F("quantity") + it.quantity)  # stock thirumba
        order.status = "cancelled"
        order.save(update_fields=["status"])
    messages.info(request, f"Order #{order.pk} cancelled.")
    return redirect("orders")
def categories_all(request):
    preview = (Product.objects.filter(status=True)
               .order_by("-trending", "-offer_percentage", "name")[:10])    # ovvoru category-kum 10 products
    qs = (Category.objects.filter(status=True)
          .prefetch_related(Prefetch("products", queryset=preview, to_attr="preview")))
    page = Paginator(qs, 8).get_page(request.GET.get("page"))              # oru page-ku 8 categories
    return render(request, "categories.html", {"page": page})


def category_products(request, pk):
    category = get_object_or_404(Category, pk=pk, status=True)
    products = category.products.filter(status=True)
    page = Paginator(products, 24).get_page(request.GET.get("page"))
    return render(request, "category.html", {"category": category, "page": page})
def contact(request):
    cust = get_customer(request)
    data = {
        "name": cust.name if cust else "",
        "email": cust.email if cust else "",
        "subject": "",
        "message": "",
    }
    if request.method == "POST":
        data = {
            "name": request.POST.get("name", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "subject": request.POST.get("subject", "").strip(),
            "message": request.POST.get("message", "").strip(),
        }
        error = None
        if request.POST.get("website"):                 # honeypot: bot-a nirutha
            return redirect("contact")
        if not (data["name"] and data["email"] and data["message"]):
            error = "Name, email and message are required."
        elif len(data["name"]) > 100 or len(data["subject"]) > 150:
            error = "Name or subject is too long."
        elif len(data["message"]) < 10:
            error = "Message must be at least 10 characters."
        elif len(data["message"]) > 2000:
            error = "Message must be under 2000 characters."
        else:
            try:
                validate_email(data["email"])
            except ValidationError:
                error = "Please enter a valid email address."

        if error:
            messages.error(request, error)
        else:
            ContactMessage.objects.create(**data)
            messages.success(request, "Thank you! Your message has been sent. We will reply soon.")
            return redirect("contact")
    return render(request, "contact.html", {"data": data})