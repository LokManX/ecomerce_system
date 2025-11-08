from rest_framework import viewsets
from .models import Order
from .serializers import OrderSerializer
import requests
from rest_framework.response import Response

class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer

    def create(self, request, *args, **kwargs):
        data = request.data
        customer_id = data.get("customer_id")
        product_id = data.get("product_id")
        quantity = data.get("quantity")
        total_price = data.get("total_price")
    
        print("\n🟢 [Order Service] Received new order request")
        print(f"Customer ID: {customer_id}, Product ID: {product_id}, Quantity: {quantity}, Total: {total_price}")

        # 1️⃣ Validate customer
        customer_url = f"http://customer_service:8000/api/customers/{customer_id}/"
        print(f"➡️ Checking customer from {customer_url}")
        try:
            res = requests.get(customer_url, timeout=3)
            if res.status_code != 200:
                print("❌ Invalid customer ID!")
                return Response({"error": "Invalid customer ID"}, status=400)
            print("✅ Customer validation successful")
        except requests.RequestException as e:
            print("🚨 Customer Service unreachable:", e)
            return Response({"error": "Customer service unreachable"}, status=500)

        # 2️⃣ Check stock
        inventory_url = f"http://inventory_service:8000/api/products/{product_id}/"
        print(f"➡️ Checking inventory from {inventory_url}")
        try:
            res = requests.get(inventory_url, timeout=3)
            if res.status_code != 200:
                print("❌ Product not found in Inventory!")
                return Response({"error": "Invalid product ID"}, status=400)
            product = res.json()
            if product.get("stock", 0) < quantity:
                print("❌ Not enough stock available!")
                return Response({"error": "Not enough stock"}, status=400)
            print("✅ Stock available")
        except requests.RequestException as e:
            print("🚨 Inventory Service unreachable:", e)
            return Response({"error": "Inventory service unreachable"}, status=500)

        # 3️⃣ Process payment
        payment_url = "http://payment_service:8000/api/payments/"
        print(f"➡️ Requesting payment from {payment_url}")
        try:
            pay_res = requests.post(payment_url, json={
                "order_id": 1,  # placeholder until order is saved
                "amount": total_price
            }, timeout=5)

            if pay_res.status_code not in (200, 201):
                print("❌ Payment failed:", pay_res.text)
                return Response({"error": "Payment failed"}, status=400)

            print("✅ Payment successful")
        except requests.RequestException as e:
            print("🚨 Payment Service unreachable:", e)
            return Response({"error": "Payment service unreachable"}, status=500)

        # ✅ Create the order locally
        print("🧾 Creating order record in local DB...")
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        print(f"✅ Order #{order.id} created successfully")

        # 4️⃣ Trigger shipping
        shipping_url = "http://shipping_service:8000/api/shipments/"
        print(f"➡️ Sending shipping request to {shipping_url}")
        try:
            ship_res = requests.post(shipping_url, json={
                "order_id": order.id,
                "address": "Customer default address"
            }, timeout=5)

            if ship_res.status_code in (200, 201):
                print(f"✅ Shipment created successfully for Order #{order.id}")
            else:
                print(f"⚠️ Shipping service responded with {ship_res.status_code}")
        except requests.RequestException as e:
            print("🚨 Shipping Service unreachable:", e)

        # 5️⃣ Notify customer
        notify_url = "http://notification_service:8000/api/notifications/"
        print(f"➡️ Sending notification request to {notify_url}")
        try:
            notif_res = requests.post(notify_url, json={
                "recipient": f"Customer {customer_id}",
                "message": f"Your Order #{order.id} has been placed successfully!"
            }, timeout=5)

            if notif_res.status_code in (200, 201):
                print(f"✅ Notification sent successfully for Order #{order.id}")
            else:
                print(f"⚠️ Notification Service responded with {notif_res.status_code}")
        except requests.RequestException as e:
            print("🚨 Notification Service unreachable:", e)

        print(f"🎉 [Order Service] Completed workflow for Order #{order.id}\n")

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        serializer.save()

    def perform_destroy(self, instance):
        instance.delete()