# food/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Order, CartItem

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(required=False)
    last_name = forms.CharField(required=False)
    phone = forms.CharField(max_length=15, required=False)
    address = forms.CharField(widget=forms.Textarea, required=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2', 'first_name', 'last_name']

class CheckoutForm(forms.ModelForm):
    delivery_address = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        help_text="Please provide your complete delivery address"
    )
    special_instructions = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 2}),
        required=False,
        help_text="Any special instructions for your order?"
    )
    
    class Meta:
        model = Order
        fields = ['delivery_address', 'special_instructions']

class CartItemForm(forms.ModelForm):
    quantity = forms.IntegerField(min_value=1, max_value=20)
    
    class Meta:
        model = CartItem
        fields = ['quantity', 'special_instructions']