from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect
from .models import signup as Customer

SESSION_KEY = "customer_id"

def get_customer(request):
    cid = request.session.get(SESSION_KEY)
    return Customer.objects.filter(pk=cid).first() if cid else None


def login_customer(request, customer):
    request.session.cycle_key()
    request.session[SESSION_KEY] = customer.pk


def logout_customer(request):
    request.session.flush()


def customer_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if get_customer(request) is None:
            if request.method == "GET":
                request.session["login_next"] = request.get_full_path()
            messages.info(request, "Please sign in to continue.")
            return redirect("signin")
        return view(request, *args, **kwargs)
    return wrapper