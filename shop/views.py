from django.http.response import HttpResponse
from django.shortcuts import render, redirect
from .models import *
from django.http import JsonResponse
import json
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from . inherit import cartData
from django.conf import settings
import stripe
from django.http import HttpResponseRedirect
import io
from reportlab.pdfgen import canvas
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import os
from django.core.cache import cache


def index(request):
    data = cartData(request)
    items = data['items']
    order = data['order']
    cartItems = data['cartItems']

    category_id = request.GET.get('category')
    sort_by = request.GET.get('sort')

    cache_key = f"products_{category_id}_{sort_by}"
    products = cache.get(cache_key)

    if products is None:
        products = Product.objects.all()
        
        if category_id:
            products = products.filter(category_id=category_id)
            
        if sort_by == 'price_low':
            products = products.order_by('price')
        elif sort_by == 'price_high':
            products = products.order_by('-price')
            
        # Cache the evaluated queryset as a list to avoid serialization issues
        products = list(products)
        cache.set(cache_key, products, 60 * 15)

    categories = cache.get('all_categories')
    if categories is None:
        categories = list(Category.objects.all())
        cache.set('all_categories', categories, 60 * 60)
    
    return render(request, "index.html", {
        'products': products, 
        'cartItems': cartItems,
        'categories': categories,
        'current_category': category_id,
        'current_sort': sort_by
    })


def cart(request):
    data = cartData(request)
    items = data['items']
    order = data['order']
    cartItems = data['cartItems']
    try:
        cart = json.loads(request.COOKIES['cart'])
    except:
        cart = {}
    print('Cart:', cart)

    for i in cart:
        try:
            cartItems += cart[i]["quantity"]

            product = Product.objects.get(id=i)
            total = (product.price * cart[i]["quantity"])

            order["get_cart_total"] += total
            order["get_cart_items"] += cart[i]["quantity"]

            item = {
                'product':{
                    'id':product.id,
                    'name':product.name,
                    'price':product.price,
                    'image':product.image,
                },
                'quantity':cart[i]["quantity"],
                'get_total':total
            }
            items.append(item)
        except:
            pass
    return render(request, "cart.html", {'items':items, 'order':order, 'cartItems':cartItems})


def checkout(request):
    data = cartData(request)
    items = data['items']
    order = data['order']
    cartItems = data['cartItems']
    total = order.get_cart_total
    if request.method == "POST":
        address = request.POST['address']
        city = request.POST['city']
        state = request.POST['state']
        zipcode = request.POST['zipcode']
        phone_number = request.POST['phone_number']
        payment = request.POST['payment']
        shipping_adress = CheckoutDetail.objects.create(address=address, city=city, phone_number=phone_number, state=state, zipcode=zipcode, customer=request.user.customer, total_amount=total, order=order, payment=payment)
        shipping_adress.save()
        if total == order.get_cart_total:
            order.complete = True
        order.save()
        id = order.id  
        alert = True
        return render(request, "checkout.html", {'alert':alert, 'id':id})
    return render(request, "checkout.html", {'items':items, 'order':order, 'cartItems':cartItems})


def updateItem(request):
    data = json.loads(request.body)
    productID = data['productID']
    action = data['action']

    print('Action:', action)
    print('productID:', productID)

    customer = request.user.customer
    product = Product.objects.get(id=productID)
    order, created = Order.objects.get_or_create(customer=customer, complete=False)
    orderItem, created = OrderItem.objects.get_or_create(order=order, product=product)
    update_order, created = UpdateOrder.objects.get_or_create(order_id=order, desc="Your Order is Successfully Placed.")

    if action == 'add':
        orderItem.quantity = (orderItem.quantity + 1)
    elif action == 'remove':
        orderItem.quantity = (orderItem.quantity - 1)

    orderItem.save()
    update_order.save()

    if orderItem.quantity <= 0:
        orderItem.delete()
        item_qty = 0
        item_total = 0
    else:
        item_qty = orderItem.quantity
        item_total = orderItem.get_total

    items_list = []
    for item in order.orderitem_set.all():
        items_list.append({
            'id': item.product.id,
            'name': item.product.name,
            'image': item.product.image.url if item.product.image else '',
            'price': item.product.price,
            'quantity': item.quantity,
            'total': item.get_total
        })

    return JsonResponse({
        'cartItems': order.get_cart_items,
        'cartTotal': order.get_cart_total,
        'itemQuantity': item_qty,
        'itemTotal': item_total,
        'items': items_list
    }, safe=False)


def product_view(request, myid):
    product = Product.objects.filter(id=myid).first()
    feature = Feature.objects.filter(product=product)
    reviews = Review.objects.filter(product=product)
    data = cartData(request)
    items = data['items']
    order = data['order']
    cartItems = data['cartItems']

    if request.method=="POST":
        if not request.user.is_authenticated:
            return redirect("/login/")
        content = request.POST['content']
        customer = request.user.customer
        review = Review(customer=customer, content=content, product=product)
        review.save()
        return redirect(f"/product_view/{product.id}")
    return render(request, "product_view.html", {'product':product, 'cartItems':cartItems, 'feature':feature, 'reviews':reviews})


def search(request):
    data = cartData(request)
    items = data['items']
    order = data['order']
    cartItems = data['cartItems']
    if request.method == "POST":
        search = request.POST['search']
        products = Product.objects.filter(name__contains=search)
        return render(request, "search.html", {'search':search, 'products':products, 'cartItems':cartItems})
    else:
        return render(request, "search.html")

def change_password(request):
    if not request.user.is_authenticated:
        return redirect('/login')
    data = cartData(request)
    items = data['items']
    order = data['order']
    cartItems = data['cartItems']
    if request.method == "POST":
        current_password = request.POST['current_password']
        new_password = request.POST['new_password']
        try:
            u = User.objects.get(id=request.user.id)
            if u.check_password(current_password):
                u.set_password(new_password)
                u.save()
                alert = True
                return render(request, "change_password.html", {'alert':alert})
            else:
                currpasswrong = True
                return render(request, "change_password.html", {'currpasswrong':currpasswrong})
        except:
            pass
    return render(request, "change_password.html", {'cartItems':cartItems})

def contact(request):
    if request.method=="POST":       
        name = request.POST['name']
        email = request.POST['email']
        phone = request.POST['phone']
        desc = request.POST['desc']
        contact = Contact(name=name, email=email, phone=phone, desc=desc)
        contact.save()
        alert = True
        return render(request, 'contact.html', {'alert':alert})
    return render(request, "contact.html")

def loggedin_contact(request):
    data = cartData(request)
    items = data['items']
    order = data['order']
    cartItems = data['cartItems']
    if request.method=="POST":       
        name = request.user
        email = request.user.email
        phone = request.user.customer.phone_number
        desc = request.POST['desc']
        contact = Contact(name=name, email=email, phone=phone, desc=desc)
        contact.save()
        alert = True
        return render(request, 'loggedin_contact.html', {'alert':alert})
    return render(request, "loggedin_contact.html", {'cartItems':cartItems})

def tracker(request):
    if not request.user.is_authenticated:
        return redirect('/login')
    data = cartData(request)
    items = data['items']
    order = data['order']
    cartItems = data['cartItems']
    if request.method == "POST":
        order_id = request.POST['order_id']
        order = Order.objects.filter(id=order_id).first()
        order_items = OrderItem.objects.filter(order=order)
        update_order = UpdateOrder.objects.filter(order_id=order_id)
        print(update_order)
        return render(request, "tracker.html", {'order_items':order_items, 'update_order':update_order})
    return render(request, "tracker.html", {'cartItems':cartItems})


def register(request):
    if request.user.is_authenticated:
        return redirect("/")
    else:
        if request.method=="POST":   
            username = request.POST.get('username', '')
            full_name = request.POST.get('full_name', '')
            password1 = request.POST.get('password1', '')
            password2 = request.POST.get('password2', '')
            phone_number = request.POST.get('phone_number', '')
            email = request.POST.get('email', '')

            if password1 != password2:
                alert = True
                return render(request, "register.html", {'alert':alert})
            
            user = User.objects.create_user(username=username, password=password1, email=email)
            customers = Customer.objects.create(user=user, name=full_name, phone_number=phone_number, email=email)
            user.save()
            customers.save()
            return redirect("/login/")
    return render(request, "register.html")

def Login(request):
    if request.user.is_authenticated:
        return redirect("/")
    else:
        if request.method == "POST":
            username = request.POST['username']
            password = request.POST['password']
            user = authenticate(username=username, password=password)

            if user is not None:
                login(request, user)
                return redirect("/")
            else:
                alert = True
                return render(request, "login.html", {"alert":alert})
    return render(request, "login.html")

def Logout(request):
    logout(request)
    alert = True
    return render(request, "index.html", {'alert':alert})

stripe.api_key = settings.STRIPE_SECRET_KEY

def create_checkout_session(request):
    if request.method == "POST":
        data = cartData(request)
        order = data['order']
        items = data['items']

        line_items = []
        for item in items:
            line_items.append({
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': item['product']['name'],
                    },
                    'unit_amount': int(item['product']['price'] * 100),
                },
                'quantity': item['quantity'],
            })

        try:
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=line_items,
                mode='payment',
                success_url=request.build_absolute_uri('/payment-success/') + "?session_id={CHECKOUT_SESSION_ID}",
                cancel_url=request.build_absolute_uri('/payment-cancel/'),
            )
            order.stripe_payment_id = checkout_session.id
            order.save()
            return JsonResponse({'id': checkout_session.id})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=403)
    return redirect('cart')

def payment_success(request):
    session_id = request.GET.get('session_id')
    if session_id:
        try:
            order = Order.objects.get(stripe_payment_id=session_id)
            order.complete = True
            order.payment_status = 'Completed'
            order.save()
            UpdateOrder.objects.get_or_create(order_id=order, desc="Your Payment was successful. Order is placed.")
            
            # Clear cart
            response = render(request, "payment_success.html", {'order': order})
            response.delete_cookie('cart')
            return response

        except Order.DoesNotExist:
            pass
    return render(request, "payment_success.html")

def payment_cancel(request):
    return render(request, "payment_cancel.html")

def dashboard(request):
    if not request.user.is_authenticated:
        return redirect('/login/')
    orders = Order.objects.filter(customer=request.user.customer, complete=True).order_by('-date_ordered')
    return render(request, 'dashboard.html', {'orders': orders})

def download_invoice(request, order_id):
    if not request.user.is_authenticated:
        return redirect('/login/')
        
    try:
        order = Order.objects.get(id=order_id, customer=request.user.customer)
    except Order.DoesNotExist:
        return HttpResponse("Order not found.", status=404)
        
    # Create the HttpResponse object with the appropriate PDF headers.
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.id}.pdf"'

    # Create the PDF object, using the response object as its "file."
    p = canvas.Canvas(response, pagesize=letter)

    # Draw things on the PDF
    p.setFont("Helvetica-Bold", 16)
    p.drawString(100, 750, f"Invoice for Order #{order.id}")
    
    p.setFont("Helvetica", 12)
    p.drawString(100, 720, f"Date: {order.date_ordered.strftime('%Y-%m-%d %H:%M')}")
    p.drawString(100, 700, f"Customer: {order.customer.name}")
    p.drawString(100, 680, f"Email: {order.customer.email}")
    p.drawString(100, 660, f"Payment Status: {order.payment_status}")
    
    y = 620
    p.drawString(100, y, "Items:")
    y -= 20
    
    order_items = order.orderitem_set.all()
    for item in order_items:
        p.drawString(120, y, f"- {item.product.name} (x{item.quantity}) : ${item.get_total}")
        y -= 20

    y -= 20
    p.setFont("Helvetica-Bold", 14)
    p.drawString(100, y, f"Total Amount: ${order.get_cart_total}")

    # Close the PDF object cleanly, and we're done.
    p.showPage()
    p.save()
    return response

from rest_framework import generics
from .serializers import ProductSerializer, CategorySerializer

class CategoryListAPIView(generics.ListAPIView):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

class ProductListAPIView(generics.ListAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer