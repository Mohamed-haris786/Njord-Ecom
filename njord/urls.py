"""
URL configuration for njord project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from napp import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('signup/', views.signup, name='signup'),
    path('signin/', views.signin, name='signin'),
    path("logout/",views.logout,name="logout"),
    path('category/<int:pk>/', views.category_products, name='category'),
    path("categories/", views.categories_all, name="categories"),
    path("category/<int:pk>/", views.category_products, name="category"),
    path("products/", views.product_list, name="product_list"),
    path("products/<int:pk>/", views.product_detail, name="product_detail"),
    path("cart/add/<int:pk>/", views.add_to_cart, name="add_to_cart"),
    path("cart/", views.cart_view, name="cart"),
    path("cart/update/<int:pk>/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("cart/checkout/", views.cart_checkout, name="cart_checkout"),
    path("favourites/", views.favourites_view, name="favorites"),
    path("favourite/<int:pk>/", views.toggle_favorite, name="toggle_favorite"),
    path("order/<int:pk>/", views.order_now, name="order_now"),
    path("orders/", views.orders_view, name="orders"),
    path("orders/<int:pk>/cancel/", views.order_cancel, name="order_cancel"),
    path("info/<slug:slug>/", views.info_page, name="info_page"),
    path("contact/", views.contact, name="contact"),
]

# Serve media files (uploaded images/files) during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)