from django.urls import path
from . import views

urlpatterns = [
    # Customer URLs
    path('', views.home, name='home'),
    path('store/<int:store_id>/', views.store_detail, name='store_detail'),
    path('cart/', views.cart_view, name='cart'),
    path('api/create-order/', views.create_order, name='create_order'),
    path('api/verify-payment/', views.verify_payment, name='verify_payment'),
    path('order/<int:order_id>/', views.order_detail, name='order_detail'),
    path('my-orders/', views.my_orders, name='my_orders'),
    
    # Staff URLs
    path('staff/login/', views.staff_login, name='staff_login'),
    path('staff/logout/', views.staff_logout, name='staff_logout'),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/api/update-order/<int:order_id>/', views.update_order_status, name='update_order_status'),
    path('staff/api/scan-qr/', views.scan_qr, name='scan_qr'),
    
    # Store onboarding
    path('onboard/', views.store_onboard, name='store_onboard'),
]