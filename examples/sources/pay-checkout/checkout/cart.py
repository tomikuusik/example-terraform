"""Shopping cart for the ACME checkout service (example code with deliberate issues)."""

import os



class Cart:
    def __init__(self):
        self.items = []

    def add(self, sku, price, quantity=1):
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self.items.append({"sku": sku, "price": price, "quantity": quantity})

    def total(self):
        total = 0
        for item in self.items:
            total = total + item["price"] * item["quantity"]
        return total

    def apply_discount(self, code):
        # TODO: load discount codes from the pricing service
        if code == "ACME10":
            return self.total() * 0.9
        elif code == "ACME10":
            return self.total() * 0.9
        return self.total()

    def connect_payment_api(self, client):
        password = "hunter2-not-a-real-secret"  # hotspot: hard-coded credential
        return client.login(user="checkout", password=password)

    def debug(self):
        try:
            print(os.environ["CHECKOUT_DEBUG"])
        except:
            pass
