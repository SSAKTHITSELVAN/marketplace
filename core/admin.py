from django.contrib import admin
from .models import Store, MenuItem, Order, OrderItem, StaffMember

@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ['name', 'owner', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description', 'location']
    readonly_fields = ['secret_key', 'created_at']

@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'store', 'price', 'is_available', 'created_at']
    list_filter = ['is_available', 'store', 'created_at']
    search_fields = ['name', 'description']

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['menu_item', 'quantity', 'price']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'store', 'customer_name', 'status', 'total_amount', 'created_at']
    list_filter = ['status', 'store', 'created_at']
    search_fields = ['customer_name', 'customer_phone', 'razorpay_order_id']
    readonly_fields = ['created_at', 'updated_at', 'razorpay_order_id', 'razorpay_payment_id']
    inlines = [OrderItemInline]

@admin.register(StaffMember)
class StaffMemberAdmin(admin.ModelAdmin):
    list_display = ['user', 'store', 'created_at']
    list_filter = ['store', 'created_at']
    search_fields = ['user__username', 'store__name']