from django.urls import path
from . import views

urlpatterns = [
    # Customer
    path('', views.landing, name='landing'),
    path('signup/', views.customer_signup, name='customer_signup'),
    path('login/', views.customer_login, name='customer_login'),
    path('logout/', views.customer_logout, name='customer_logout'),
    path('shop/', views.shop, name='shop'),
    path('cart/', views.cart, name='cart'),
    path('add-to-cart/<int:item_id>/', views.add_to_cart, name='add_to_cart'),
    path('remove-from-cart/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('recommend/', views.recommend, name='recommend'),
    path('reviews/', views.reviews, name='reviews'),
    path('order-history/', views.order_history, name='order_history'),
    
    # Shop Admin
    path('shop-admin/', views.shop_admin_login, name='shop_admin_login'),
    path('shop-admin/dashboard/', views.shop_admin_dashboard, name='shop_admin_dashboard'),
    path('shop-admin/profile/', views.admin_profile, name='admin_profile'),
    path('shop-admin/quick-refill/<int:item_id>/', views.admin_quick_refill, name='admin_quick_refill'),
    path('shop-admin/add-item/', views.admin_add_item, name='admin_add_item'),
    path('shop-admin/inventory/', views.admin_inventory, name='admin_inventory'),
    path('shop-admin/reports/', views.admin_reports, name='admin_reports'),
    path('shop-admin/hot-cold/', views.admin_hot_cold, name='admin_hot_cold'),
    path('shop-admin/requests/', views.admin_requests, name='admin_requests'),
]
