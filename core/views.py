from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q
from django.conf import settings
from decimal import Decimal
import json

from .models import Store, MenuItem, Order, OrderItem, StaffMember
from .utils import (
    generate_order_qr, calculate_optimal_pickup_time,
    verify_razorpay_signature, create_razorpay_order,
    verify_qr_token
)

def home(request):
    """List all active stores"""
    stores = Store.objects.filter(is_active=True)
    return render(request, 'home.html', {'stores': stores})

def store_detail(request, store_id):
    """Store menu page"""
    store = get_object_or_404(Store, id=store_id, is_active=True)
    menu_items = store.menu_items.filter(is_available=True)
    return render(request, 'store_detail.html', {
        'store': store,
        'menu_items': menu_items
    })

def cart_view(request):
    """Shopping cart page"""
    return render(request, 'cart.html')

@csrf_exempt
@require_http_methods(["POST"])
def create_order(request):
    """Create order and initiate payment"""
    try:
        data = json.loads(request.body)
        store_id = data.get('store_id')
        items = data.get('items', [])
        customer_name = data.get('customer_name')
        customer_phone = data.get('customer_phone')
        customer_email = data.get('customer_email', '')
        scheduled_time = data.get('scheduled_time')
        
        store = get_object_or_404(Store, id=store_id)
        
        # Calculate total
        total = Decimal('0')
        order_items = []
        
        for item in items:
            menu_item = get_object_or_404(MenuItem, id=item['id'])
            quantity = item['quantity']
            total += menu_item.price * quantity
            order_items.append({
                'menu_item': menu_item,
                'quantity': quantity,
                'price': menu_item.price
            })
        
        # Create Razorpay order
        razorpay_order = create_razorpay_order(total)
        
        # Create order
        order = Order.objects.create(
            store=store,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email,
            total_amount=total,
            razorpay_order_id=razorpay_order['id'],
            status='pending'
        )
        
        # Handle scheduled time
        if scheduled_time:
            order.scheduled_pickup_time = timezone.datetime.fromisoformat(scheduled_time)
            order.auto_scheduled = False
        else:
            order.scheduled_pickup_time = calculate_optimal_pickup_time(store)
            order.auto_scheduled = True
        order.save()
        
        # Create order items
        for item_data in order_items:
            OrderItem.objects.create(
                order=order,
                menu_item=item_data['menu_item'],
                quantity=item_data['quantity'],
                price=item_data['price']
            )
        
        return JsonResponse({
            'success': True,
            'order_id': order.id,
            'razorpay_order_id': razorpay_order['id'],
            'razorpay_key': settings.RAZORPAY_KEY_ID,
            'amount': int(total * 100)
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@csrf_exempt
@require_http_methods(["POST"])
def verify_payment(request):
    """Verify payment and generate QR"""
    try:
        data = json.loads(request.body)
        order_id = data.get('order_id')
        razorpay_payment_id = data.get('razorpay_payment_id')
        razorpay_order_id = data.get('razorpay_order_id')
        razorpay_signature = data.get('razorpay_signature')
        
        order = get_object_or_404(Order, id=order_id)
        
        # Verify signature
        if verify_razorpay_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature):
            order.status = 'paid'
            order.razorpay_payment_id = razorpay_payment_id
            order.razorpay_signature = razorpay_signature
            order.save()
            
            return JsonResponse({
                'success': True,
                'order_id': order.id
            })
        else:
            return JsonResponse({'success': False, 'error': 'Invalid signature'}, status=400)
            
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

def order_detail(request, order_id):
    """Order detail page with QR code"""
    order = get_object_or_404(Order, id=order_id)
    
    qr_code = None
    if order.status in ['paid', 'pending_pickup', 'ready']:
        qr_code = generate_order_qr(order)
    
    return render(request, 'order_detail.html', {
        'order': order,
        'qr_code': qr_code
    })

def my_orders(request):
    """View customer orders by phone"""
    phone = request.GET.get('phone', '')
    orders = []
    
    if phone:
        orders = Order.objects.filter(
            customer_phone=phone
        ).exclude(status='pending')
    
    return render(request, 'my_orders.html', {
        'orders': orders,
        'phone': phone
    })

# Staff Views
def staff_login(request):
    """Staff login page"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(username=username, password=password)
        
        if user and hasattr(user, 'staffmember'):
            login(request, user)
            return redirect('staff_dashboard')
        else:
            return render(request, 'staff_login.html', {
                'error': 'Invalid credentials or not a staff member'
            })
    
    return render(request, 'staff_login.html')

@login_required
def staff_dashboard(request):
    """Staff dashboard"""
    if not hasattr(request.user, 'staffmember'):
        return redirect('staff_login')
    
    staff = request.user.staffmember
    store = staff.store
    
    orders = Order.objects.filter(
        store=store,
        status__in=['paid', 'pending_pickup', 'ready']
    ).order_by('scheduled_pickup_time')
    
    return render(request, 'staff_dashboard.html', {
        'store': store,
        'orders': orders
    })

@login_required
@require_http_methods(["POST"])
def update_order_status(request, order_id):
    """Update order status"""
    try:
        order = get_object_or_404(Order, id=order_id)
        staff = request.user.staffmember
        
        if order.store != staff.store:
            return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)
        
        data = json.loads(request.body)
        new_status = data.get('status')
        
        if new_status in ['pending_pickup', 'ready', 'collected', 'cancelled']:
            order.status = new_status
            
            if new_status == 'pending_pickup':
                order.pickup_approved = True
            
            order.save()
            return JsonResponse({'success': True})
        
        return JsonResponse({'success': False, 'error': 'Invalid status'}, status=400)
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
@require_http_methods(["POST"])
def scan_qr(request):
    """Verify and collect order via QR"""
    try:
        data = json.loads(request.body)
        qr_data = json.loads(data.get('qr_data'))
        
        order_id = qr_data.get('order_id')
        expiry = timezone.datetime.fromisoformat(qr_data.get('expiry'))
        token = qr_data.get('token')
        
        order = get_object_or_404(Order, id=order_id)
        staff = request.user.staffmember
        
        if order.store != staff.store:
            return JsonResponse({'success': False, 'error': 'Wrong store'}, status=403)
        
        # Check if already collected
        if order.qr_used_at:
            return JsonResponse({
                'success': False,
                'error': 'QR already used',
                'collected_at': order.qr_used_at.isoformat()
            }, status=400)
        
        # Check expiry
        if timezone.now() > expiry:
            return JsonResponse({'success': False, 'error': 'QR expired'}, status=400)
        
        # Verify token
        if not verify_qr_token(order.store.secret_key, order.id, expiry, token):
            return JsonResponse({'success': False, 'error': 'Invalid QR'}, status=400)
        
        # Mark as collected
        order.status = 'collected'
        order.qr_used_at = timezone.now()
        order.save()
        
        return JsonResponse({
            'success': True,
            'order_id': order.id,
            'customer_name': order.customer_name
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

def staff_logout(request):
    """Staff logout"""
    logout(request)
    return redirect('staff_login')

# Store Onboarding
def store_onboard(request):
    """Store self-onboarding"""
    if request.method == 'POST':
        store_name = request.POST.get('store_name')
        description = request.POST.get('description')
        location = request.POST.get('location')
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Create user
        user = User.objects.create_user(
            username=username,
            password=password
        )
        
        # Create store
        store = Store.objects.create(
            name=store_name,
            description=description,
            location=location,
            owner=user
        )
        
        # Create staff member
        StaffMember.objects.create(user=user, store=store)
        
        login(request, user)
        return redirect('staff_dashboard')
    
    return render(request, 'store_onboard.html')