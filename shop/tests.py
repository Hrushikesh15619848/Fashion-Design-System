from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Category, Product, Customer, Order, OrderItem
from rest_framework.test import APIClient
from rest_framework import status

class ShopTests(TestCase):
    def setUp(self):
        # Create User and Customer
        self.user = User.objects.create_user(username='testuser', password='password')
        self.customer = Customer.objects.create(user=self.user, name="Test User", email="test@example.com")
        
        # Create Category and Product
        self.category = Category.objects.create(name='Electronics')
        self.product = Product.objects.create(
            name='Laptop',
            price=1000,
            category=self.category,
            image='placeholder.jpg'
        )

        # Create an Order and OrderItem
        self.order = Order.objects.create(customer=self.customer, complete=False)
        self.order_item = OrderItem.objects.create(
            product=self.product,
            order=self.order,
            quantity=2
        )
        
        self.client = APIClient()

    def test_cart_total(self):
        # The quantity is 2, price is 1000, total should be 2000
        self.assertEqual(self.order_item.get_total, 2000)
        self.assertEqual(self.order.get_cart_total, 2000)
        
    def test_api_products(self):
        response = self.client.get(reverse('api-products'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should return 1 product
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], 'Laptop')
        
    def test_api_categories(self):
        response = self.client.get(reverse('api-categories'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], 'Electronics')
