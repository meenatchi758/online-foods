# views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.db import transaction
from django.contrib import messages
from .models import *
from .forms import *
import uuid
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # ✅ This line requires the import
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})

# views.py

def home(request):
    user = request.user
    cart_item_count = 0

    if user.is_authenticated:
        cart = user.cart_set.filter(is_active=True).first()
        if cart:
            cart_item_count = cart.cart_items.count()

    return render(request, 'base.html', {'cart_item_count': cart_item_count})


def restaurant_menu(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, id=restaurant_id, is_active=True)
    categories = Category.objects.filter(restaurant=restaurant).prefetch_related('menuitem_set')
    return render(request, 'food/menu.html', {
        'restaurant': restaurant,
        'categories': categories
    })

@login_required
def add_to_cart(request, item_id):
    menu_item = get_object_or_404(MenuItem, id=item_id, is_available=True)
    
    cart, created = Cart.objects.get_or_create(user=request.user, is_active=True)
    
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        menu_item=menu_item,
        defaults={'quantity': 1}
    )
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    
    messages.success(request, f"{menu_item.name} added to cart!")
    return redirect('restaurant_menu', restaurant_id=menu_item.category.restaurant.id)

@login_required
def view_cart(request):
    cart = get_object_or_404(Cart, user=request.user, is_active=True)
    return render(request, 'food/cart.html', {'cart': cart})

@login_required
def update_cart_item(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    
    if request.method == 'POST':
        form = CartItemForm(request.POST, instance=cart_item)
        if form.is_valid():
            form.save()
            messages.success(request, "Cart updated successfully!")
        else:
            messages.error(request, "Error updating cart item.")
    
    return redirect('view_cart')

@login_required
def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    cart_item.delete()
    messages.success(request, "Item removed from cart!")
    return redirect('view_cart')

@login_required
def checkout(request):
    cart = get_object_or_404(Cart, user=request.user, is_active=True)
    
    if cart.cart_items.count() == 0:
        messages.error(request, "Your cart is empty!")
        return redirect('view_cart')
    
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Create order
                    order = Order.objects.create(
                        user=request.user,
                        restaurant=cart.cart_items.first().menu_item.category.restaurant,
                        order_number=f"ORD-{uuid.uuid4().hex[:8].upper()}",
                        total_amount=cart.total_price,
                        delivery_address=form.cleaned_data['delivery_address'],
                        special_instructions=form.cleaned_data['special_instructions']
                    )
                    
                    # Create order items
                    for cart_item in cart.cart_items.all():
                        OrderItem.objects.create(
                            order=order,
                            menu_item=cart_item.menu_item,
                            quantity=cart_item.quantity,
                            price=cart_item.menu_item.price,
                            special_instructions=cart_item.special_instructions
                        )
                    
                    # Deactivate cart
                    cart.is_active = False
                    cart.save()
                    
                    messages.success(request, f"Order #{order.order_number} placed successfully!")
                    return redirect('order_detail', order_id=order.id)
                    
            except Exception as e:
                messages.error(request, f"Error placing order: {str(e)}")
    else:
        form = CheckoutForm()
    
    return render(request, 'food/checkout.html', {
        'cart': cart,
        'form': form
    })

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    return render(request, 'food/order_detail.html', {'order': order})

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'food/order_history.html', {'orders': orders})

# Admin Views
@staff_member_required
def admin_dashboard(request):
    restaurant = Restaurant.objects.first()  # For simplicity, assuming one restaurant
    orders = Order.objects.filter(restaurant=restaurant).order_by('-created_at')
    
    # Statistics
    total_orders = orders.count()
    pending_orders = orders.filter(status='pending').count()
    revenue = sum(order.total_amount for order in orders.filter(payment_status='paid'))
    
    context = {
        'restaurant': restaurant,
        'orders': orders[:10],  # Recent 10 orders
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'revenue': revenue,
    }
    return render(request, 'food/admin/dashboard.html', context)

@staff_member_required
def update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            order.save()
            messages.success(request, f"Order #{order.order_number} status updated to {order.get_status_display()}")
        else:
            messages.error(request, "Invalid status!")
    
    return redirect('admin_dashboard')

# views.py
def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful!')
            return redirect('home')
    else:
        form = UserRegistrationForm()
    return render(request, 'registration/register.html', {'form': form})
# food/views.py
from django.shortcuts import render
from .models import Restaurant, Order

def home(request):
    restaurants = Restaurant.objects.filter(is_active=True)
    
    context = {
        'restaurants': restaurants,
        'total_orders': 0,
        'pending_orders': 0,
        'delivered_orders': 0,
    }
    
    if request.user.is_authenticated:
        user_orders = Order.objects.filter(user=request.user)
        context.update({
            'total_orders': user_orders.count(),
            'pending_orders': user_orders.filter(status='pending').count(),
            'delivered_orders': user_orders.filter(status='delivered').count(),
        })
    
    return render(request, 'food/home.html', context)

# food/views.py (update the checkout view)
# food/views.py - Update the checkout function
@login_required
def checkout(request):
    try:
        cart = Cart.objects.get(user=request.user, is_active=True)
    except Cart.DoesNotExist:
        messages.error(request, "Your cart is empty!")
        return redirect('view_cart')
    
    if not cart.cart_items.exists():
        messages.error(request, "Your cart is empty!")
        return redirect('view_cart')
    
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Get payment method from form
                    payment_method = request.POST.get('payment_method', 'cash')
                    
                    # Create order
                    order = Order.objects.create(
                        user=request.user,
                        restaurant=cart.cart_items.first().menu_item.category.restaurant,
                        order_number=f"ORD{uuid.uuid4().hex[:8].upper()}",
                        total_amount=cart.total_price,
                        delivery_address=form.cleaned_data['delivery_address'],
                        special_instructions=form.cleaned_data['special_instructions'],
                        payment_status='paid' if payment_method != 'cash' else 'pending'
                    )
                    
                    # Create order items
                    for cart_item in cart.cart_items.all():
                        OrderItem.objects.create(
                            order=order,
                            menu_item=cart_item.menu_item,
                            quantity=cart_item.quantity,
                            price=cart_item.menu_item.price,
                            special_instructions=cart_item.special_instructions
                        )
                    
                    # Deactivate cart
                    cart.is_active = False
                    cart.save()
                    
                    messages.success(request, f"Order #{order.order_number} placed successfully!")
                    return redirect('order_detail', order_id=order.id)
                    
            except Exception as e:
                messages.error(request, f"Error placing order: {str(e)}")
    else:
        form = CheckoutForm()
    
    return render(request, 'food/checkout.html', {
        'cart': cart,
        'form': form
    })
# food/views.py - Update the view_cart function
@login_required
def view_cart(request):
    try:
        cart = Cart.objects.get(user=request.user, is_active=True)
    except Cart.DoesNotExist:
        # Create an empty cart context instead of returning 404
        cart = None
    
    return render(request, 'food/cart.html', {'cart': cart})

# food/views.py - Update the add_to_cart function
@login_required
def add_to_cart(request, item_id):
    menu_item = get_object_or_404(MenuItem, id=item_id, is_available=True)
    
    # Get or create active cart for user
    try:
        cart = Cart.objects.get(user=request.user, is_active=True)
    except Cart.DoesNotExist:
        cart = Cart.objects.create(user=request.user, is_active=True)
    
    # Check if item already in cart
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        menu_item=menu_item,
        defaults={'quantity': 1}
    )
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    
    messages.success(request, f"{menu_item.name} added to cart!")
    return redirect('restaurant_menu', restaurant_id=menu_item.category.restaurant.id)

# food/views.py - Add this function
from django.contrib.auth import logout
from django.shortcuts import redirect

def custom_logout(request):
    logout(request)
    messages.success(request, "You have been successfully logged out.")
    return redirect('home')
# food/views.py
@login_required
def add_to_cart(request, item_id):
    menu_item = get_object_or_404(MenuItem, id=item_id, is_available=True)
    
    # Get or create active cart for user
    try:
        cart = Cart.objects.get(user=request.user, is_active=True)
    except Cart.DoesNotExist:
        cart = Cart.objects.create(user=request.user, is_active=True)
    
    # Check if item already in cart
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        menu_item=menu_item,
        defaults={'quantity': 1}
    )
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    
    # Get updated cart count for the message
    cart_count = cart.cart_items.count()
    
    messages.success(request, f"{menu_item.name} added to cart! Your cart now has {cart_count} item(s).")
    return redirect('restaurant_menu', restaurant_id=menu_item.category.restaurant.id)