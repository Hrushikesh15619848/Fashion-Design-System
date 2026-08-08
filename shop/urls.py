from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("cart/", views.cart, name="cart"),
    path("checkout/", views.checkout, name="checkout"),
    path("update_item/", views.updateItem, name="update_item"),
    path("product_view/<int:myid>/", views.product_view, name="product_view"),
    path("search/", views.search, name="search"),
    path("tracker/", views.tracker, name="tracker"),
    path("contact/", views.contact, name="contact"),
    path("loggedin_contact/", views.loggedin_contact, name="loggedin_contact"),

    # Stripe
    path("create-checkout-session/", views.create_checkout_session, name="create-checkout-session"),
    path("payment-success/", views.payment_success, name="payment-success"),
    path("payment-cancel/", views.payment_cancel, name="payment-cancel"),
    
    # Dashboard
    path("dashboard/", views.dashboard, name="dashboard"),
    path("download-invoice/<int:order_id>/", views.download_invoice, name="download-invoice"),

    path("register/", views.register, name="register"),
    path("change_password/", views.change_password, name="change_password"),
    path("login/", views.Login, name="login"),
    path("logout/", views.Logout, name="logout"),
    
    # API endpoints
    path("api/products/", views.ProductListAPIView.as_view(), name="api-products"),
    path("api/categories/", views.CategoryListAPIView.as_view(), name="api-categories"),
]
