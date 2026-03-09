from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from django.db.models import Sum
from .models import Item, Report, RefillRequest, Recommendation, Review, UserProfile

# --- CUSTOMER VIEWS ---

def landing(request):
    return render(request, 'store/landing.html')

def customer_signup(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        n = request.POST.get('name')
        a = request.POST.get('address')
        ph = request.POST.get('phone')
        
        if User.objects.filter(username=u).exists():
            messages.error(request, 'Username already exists')
        else:
            user = User.objects.create_user(username=u, password=p, first_name=n)
            UserProfile.objects.create(user=user, address=a, phone=ph)
            messages.success(request, 'Account created successfully')
            return redirect('customer_login')
            
    return render(request, 'store/signup.html')

def customer_login(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        if user is not None:
            if not user.is_superuser:
                login(request, user)
                return redirect('shop')
            else:
                messages.error(request, 'Use admin login page for admin access')
        else:
            messages.error(request, 'Invalid credentials')
    return render(request, 'store/login.html')

@login_required
def customer_logout(request):
    logout(request)
    return redirect('landing')

@login_required
def shop(request):
    query = request.GET.get('q', '')
    category_filter = request.GET.get('category', '')
    
    items = Item.objects.all()
    
    if query:
        items = items.filter(name__icontains=query)
    if category_filter:
        items = items.filter(category=category_filter)
        
    categories = Item.objects.values_list('category', flat=True).distinct()
    
    # Calculate Hot Items (Top 4)
    reports = Report.objects.values('item_name').annotate(total_qty=Sum('qty'))
    sales_dict = {r['item_name']: r['total_qty'] for r in reports}
    
    combined_data = []
    for item in Item.objects.all():
        qty = sales_dict.get(item.name, 0)
        combined_data.append({'item': item, 'total_qty': qty})
        
    hot_items = []
    if combined_data:
        sorted_desc = sorted(combined_data, key=lambda x: x['total_qty'], reverse=True)
        hot_items = [x['item'] for x in sorted_desc[:4]]
    
    cart = request.session.get('cart', {})
    cart_count = sum(cart.values())
    
    return render(request, 'store/shop.html', {
        'items': items, 
        'cart_count': cart_count, 
        'query': query,
        'categories': categories,
        'selected_category': category_filter,
        'hot_items': hot_items
    })

@login_required
def cart(request):
    cart_data = request.session.get('cart', {})
    cart_items = []
    total = 0
    for item_id, qty in cart_data.items():
        try:
            item = Item.objects.get(id=item_id)
            cost = item.cost * qty
            total += cost
            cart_items.append({'item': item, 'qty': int(qty), 'total_cost': cost})
        except Item.DoesNotExist:
            pass
            
    return render(request, 'store/cart.html', {'cart_items': cart_items, 'total': total})

@login_required
def add_to_cart(request, item_id):
    item = get_object_or_404(Item, id=item_id)
    cart = request.session.get('cart', {})
    
    qty_to_add = int(request.POST.get('qty', 1))
    current_qty = cart.get(str(item_id), 0)
    
    if item.quantity >= (current_qty + qty_to_add):
        cart[str(item_id)] = current_qty + qty_to_add
        request.session['cart'] = cart
        messages.success(request, f"{item.name} added to cart.")
    else:
        messages.error(request, f"Not enough stock for {item.name}.")
        
    return redirect('shop')

@login_required
def remove_from_cart(request, item_id):
    cart = request.session.get('cart', {})
    if str(item_id) in cart:
        del cart[str(item_id)]
        request.session['cart'] = cart
        messages.success(request, "Item removed from cart.")
    return redirect('cart')

@login_required
def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, "Your cart is empty.")
        return redirect('shop')
        
    if request.method == 'POST':
        cname = request.POST.get('name')
        address = request.POST.get('address')
        phone = request.POST.get('phone')
        
        if cname and address and phone:
            for item_id, qty in cart.items():
                try:
                    item = Item.objects.get(id=int(item_id))
                    if item.quantity >= qty:
                        item.quantity -= qty
                        item.save()
                        
                        cost = item.cost * qty
                        
                        Report.objects.create(
                            item_name=item.name,
                            qty=qty,
                            total_cost=cost,
                            available=item.quantity,
                            customer_name=cname
                        )
                except Item.DoesNotExist:
                    pass
            
            request.session['cart'] = {}
            messages.success(request, "Order placed successfully!")
            return redirect('shop')
        else:
            messages.error(request, "Please fill in all details.")
            
    return render(request, 'store/checkout.html')

@login_required
def recommend(request):
    if request.method == 'POST':
        item_name = request.POST.get('item_name')
        description = request.POST.get('description')
        if item_name:
            Recommendation.objects.create(item_name=item_name, description=description, customer_name=request.user.first_name)
            messages.success(request, "Recommendation submitted.")
            return redirect('shop')
    return render(request, 'store/recommend.html')

@login_required
def reviews(request):
    all_reviews = Review.objects.all().order_by('-created_at')
    if request.method == 'POST':
        content = request.POST.get('content')
        rating = int(request.POST.get('rating', 5))
        if content:
            Review.objects.create(customer_name=request.user.first_name, content=content, rating=rating)
    return render(request, 'store/reviews.html', {'reviews': all_reviews})

@login_required
def order_history(request):
    user_orders = Report.objects.filter(customer_name=request.user.username).order_by('-date_sold')
    # Since checking checkout logic, "customer_name" in Report seems to be saved from the form `cname` field
    # But usually, checking `request.user.username` or `request.user.first_name` might be the tie. 
    # Let's check checkout view logic for cname, fallback to all reports containing their username/firstname
    first_name_orders = Report.objects.filter(customer_name__icontains=request.user.first_name).order_by('-date_sold')
    
    # Try unifying them safely
    orders = user_orders | first_name_orders
    orders = orders.distinct().order_by('-date_sold')
    
    return render(request, 'store/order_history.html', {'orders': orders})

# --- ADMIN VIEWS ---

def is_admin(user):
    return user.is_superuser

def shop_admin_login(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        if user is not None and user.is_superuser:
            login(request, user)
            return redirect('shop_admin_dashboard')
        else:
            messages.error(request, 'Invalid Admin credentials')
    return render(request, 'store/admin_login.html')

@user_passes_test(is_admin, login_url='/shop-admin/')
def shop_admin_dashboard(request):
    total_amount = Report.objects.aggregate(Sum('total_cost'))['total_cost__sum'] or 0
    
    out_of_stock_items = Item.objects.filter(quantity=0)
    if out_of_stock_items.exists():
        messages.warning(request, f"Attention: {out_of_stock_items.count()} items are currently OUT OF STOCK and need immediate refilling.")
    
    return render(request, 'store/admin_dashboard.html', {'total_amount': total_amount, 'out_of_stock_items': out_of_stock_items})

@user_passes_test(is_admin, login_url='/shop-admin/')
def admin_quick_refill(request, item_id):
    if request.method == 'POST':
        item = get_object_or_404(Item, id=item_id)
        qty_to_add = int(request.POST.get('qty', 10))
        item.quantity += qty_to_add
        item.save()
        messages.success(request, f"Successfully refilled {item.name} with {qty_to_add} units.")
    return redirect('shop_admin_dashboard')

@user_passes_test(is_admin, login_url='/shop-admin/')
def admin_profile(request):
    if request.method == 'POST':
        old_username = request.POST.get('old_username')
        old_password = request.POST.get('old_password')
        new_username = request.POST.get('new_username')
        new_password = request.POST.get('new_password')
        
        user = request.user
        
        # Verify old credentials first
        if not authenticate(request, username=old_username, password=old_password) or old_username != user.username:
            messages.error(request, "Incorrect old username or password. Profile not updated.")
            return redirect('admin_profile')
            
        updated = False
        
        if new_username and new_username != user.username:
            if User.objects.filter(username=new_username).exists():
                messages.error(request, "New username already exists.")
                return redirect('admin_profile')
            user.username = new_username
            updated = True
            
        if new_password:
            user.set_password(new_password)
            updated = True
            
        if updated:
            user.save()
            update_session_auth_hash(request, user)  # Keep user logged in
            messages.success(request, "Profile updated successfully.")
            return redirect('shop_admin_dashboard')
        else:
            messages.info(request, "No changes were made.")
            return redirect('admin_profile')
            
    return render(request, 'store/admin_profile.html')

@user_passes_test(is_admin, login_url='/shop-admin/')
def admin_add_item(request):
    if request.method == 'POST':
        n = request.POST.get('name')
        c = request.POST.get('category', 'General')
        p = request.POST.get('price')
        q = request.POST.get('quantity')
        img = request.FILES.get('image')
        
        if n and p and q:
            item, created = Item.objects.get_or_create(
                name=n, 
                defaults={
                    'category': c,
                    'cost': int(p), 
                    'quantity': int(q),
                    'image': img
                }
            )
            if not created:
                item.quantity += int(q)
                # optionally update image and category if re-adding
                if img:
                    item.image = img
                if c != 'General':
                    item.category = c
                item.save()
            messages.success(request, "Item added successfully")
            return redirect('admin_add_item')
            
    return render(request, 'store/admin_add_item.html')

@user_passes_test(is_admin, login_url='/shop-admin/')
def admin_inventory(request):
    items = Item.objects.all()
    refill_needed = items.filter(quantity__lt=10)
    return render(request, 'store/admin_inventory.html', {'items': items, 'refill_needed': refill_needed})

@user_passes_test(is_admin, login_url='/shop-admin/')
def admin_reports(request):
    reports = Report.objects.all().order_by('-date_sold')
    return render(request, 'store/admin_reports.html', {'reports': reports})

@user_passes_test(is_admin, login_url='/shop-admin/')
def admin_hot_cold(request):
    items = Item.objects.all()
    reports = Report.objects.values('item_name').annotate(total_qty=Sum('qty'))
    
    sales_dict = {r['item_name']: r['total_qty'] for r in reports}
    
    combined_data = []
    for item in items:
        qty = sales_dict.get(item.name, 0)
        combined_data.append({'item_name': item.name, 'total_qty': qty})
        
    hot_items = []
    cold_items = []
    sorted_desc = []
    
    if combined_data:
        sorted_desc = sorted(combined_data, key=lambda x: x['total_qty'], reverse=True)
        hot_items = sorted_desc[:4]
        
        sorted_asc = sorted(combined_data, key=lambda x: x['total_qty'])
        cold_items = sorted_asc[:4]
        
    return render(request, 'store/admin_hot_cold.html', {'hot_item': hot_items, 'cold_item': cold_items, 'all_items': sorted_desc})

@user_passes_test(is_admin, login_url='/shop-admin/')
def admin_requests(request):
    refill_requests = RefillRequest.objects.all().order_by('-created_at')
    recommendations = Recommendation.objects.all().order_by('-created_at')
    reviews = Review.objects.all().order_by('-created_at')
    
    return render(request, 'store/admin_requests.html', {
        'refill_requests': refill_requests, 
        'recommendations': recommendations,
        'reviews': reviews
    })
