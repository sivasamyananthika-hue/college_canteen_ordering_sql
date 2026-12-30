import streamlit as st
import mysql.connector
from datetime import date

def connect_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="231207",
        database="college_canteen"
    )


db = connect_db()
cursor = db.cursor(dictionary=True)


st.set_page_config(
    page_title="College Canteen",
    page_icon="🍽️",
    layout="wide"
)

st.title("🍽️ College Canteen Ordering System")

def get_menu():
    cursor.execute("SELECT * FROM menu")
    return cursor.fetchall()



page = st.sidebar.selectbox(
    "Choose Option",
    ["Customer", "Cancel Order", "Admin"]
)

if page == "Customer":

    st.header("Today's Menu")

    menu = get_menu()

    if not menu:
        st.warning("No food items available.")

    else:

        categories = set(item["category"] for item in menu)

        for category in sorted(categories):

            st.subheader(category)

            for item in menu:

                if item["category"] == category:

                    availability = "Available"

                    if item["availability"] == "N":
                        availability = "Unavailable"

                    st.write(
                        f'{item["code"]} - {item["name"]} - '
                        f'₹{item["price"]} - {availability}'
                    )

        st.divider()

        st.subheader("Place Your Order")

        quantities = {}

        with st.form("order_form"):

            for item in menu:

                if item["availability"] == "Y":

                    quantities[item["code"]] = st.number_input(
                        f'{item["name"]} - ₹{item["price"]}',
                        min_value=0,
                        step=1,
                        key=item["code"]
                    )

            submitted = st.form_submit_button("Place Order")

            if submitted:

                selected_items = []

                for item in menu:

                    qty = quantities.get(item["code"], 0)

                    if qty > 0 and item["availability"] == "Y":
                        cursor.execute(
                            """
                            UPDATE menu
                            SET quantity=quantity-(%s)
                            where code=%s
                            """,
                            (qty,item["code"])
                        )
                        cursor.execute(
                            """
                            UPDATE menu
                            SET availability='N'
                            where quantity=0
                            """
                        )
                        selected_items.append({
                            "code": item["code"],
                            "name": item["name"],
                            "price": float(item["price"]),
                            "quantity": qty
                        })

                if not selected_items:

                    st.warning("Please select at least one item.")

                else:

                    subtotal = 0

                    for item in selected_items:
                        subtotal += item["price"] * item["quantity"]

                    gst = subtotal * 0.05
                    total = round(subtotal + gst)

                    cursor.execute(
                        """
                        INSERT INTO orders
                        (subtotal, gst, total, status)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (subtotal, gst, total, "PENDING")
                    )

                    order_id = cursor.lastrowid

                    for item in selected_items:

                        cursor.execute(
                            """
                            INSERT INTO order_items
                            (order_id, food_code, food_name, quantity, unit_price)
                            VALUES (%s, %s, %s, %s, %s)
                            """,
                            (
                                order_id,
                                item["code"],
                                item["name"],
                                item["quantity"],
                                item["price"]
                            )
                        )

                    db.commit()

                    st.success(
                        f"Order placed successfully! Order Number: {order_id}"
                    )

                    st.write(f"Subtotal: ₹{subtotal:.2f}")
                    st.write(f"GST (5%): ₹{gst:.2f}")
                    st.subheader(f"Total: ₹{total}")


elif page == "Cancel Order":

    st.header("Cancel Order")

    cursor.execute(
        "SELECT * FROM orders WHERE status = 'PENDING'"
    )

    pending_orders = cursor.fetchall()

    if pending_orders:

        for order in pending_orders:

            st.subheader(f'Order Number: {order["order_id"]}')

            cursor.execute(
                "SELECT * FROM order_items WHERE order_id = %s",
                (order["order_id"],)
            )

            items = cursor.fetchall()

            for item in items:

                st.write(
                    f'{item["food_name"]} - '
                    f'Quantity: {item["quantity"]} - '
                    f'Price: ₹{item["unit_price"]}'
                )

            st.write(f'Total: ₹{order["total"]}')
            st.divider()

        order_ids = [
            order["order_id"]
            for order in pending_orders
        ]

        selected_order = st.selectbox(
            "Select Order Number",
            order_ids
        )

        if st.button("Cancel Order"):

            cursor.execute(
                """
                UPDATE orders
                SET status = 'CANCELLED'
                WHERE order_id = %s AND status = 'PENDING'
                """,
                (selected_order,)
            )

            db.commit()

            st.success("Order cancelled successfully!")
            st.rerun()

    else:

        st.info("No pending orders to cancel.")



elif page == "Admin":

    st.header("Admin Panel")

    option = st.selectbox(
        "Choose Admin Option",
        [
            "Add Food",
            "Change Price",
            "Change Availability",
            "Mark Order as Served",
            "Daily Sales Report"
        ]
    )



    if option == "Add Food":

        st.subheader("Add New Food Item")

        with st.form("add_food"):

            code = st.text_input("Food Code")
            name = st.text_input("Food Name")
            category = st.text_input("Category")
            price = st.number_input("Price", min_value=1)
            quantity=st.number_input("quantity",min_value=0)
            submitted = st.form_submit_button("Add Item")

            if submitted:

                if not code or not name or not category:

                    st.warning("Please fill all fields.")

                else:

                    try:

                        cursor.execute(
                            """
                            INSERT INTO menu
                            (code, name, category, price, availability,quantity)
                            VALUES (%s, %s, %s, %s, 'Y', %s)
                            """,
                            (code, name, category, price, quantity)
                        )

                        db.commit()

                        st.success("Food item added successfully!")

                    except mysql.connector.IntegrityError:

                        db.rollback()
                        st.error("Food code already exists!")



    elif option == "Change Price":

        st.subheader("Change Food Price")

        menu = get_menu()

        if menu:

            food_names = {
                item["name"]: item["code"]
                for item in menu
            }

            selected_food = st.selectbox(
                "Select Food",
                list(food_names.keys())
            )

            new_price = st.number_input(
                "Enter New Price",
                min_value=1
            )

            if st.button("Update Price"):

                cursor.execute(
                    "UPDATE menu SET price = %s WHERE code = %s",
                    (new_price, food_names[selected_food])
                )

                db.commit()

                st.success("Price updated successfully!")

        else:

            st.info("No food items available.")

    elif option == "Change Availability":

        st.subheader("Change Food Availability")

        menu = get_menu()

        if menu:

            food_names = {
                item["name"]: item["code"]
                for item in menu
            }

            selected_food = st.selectbox(
                "Select Food",
                list(food_names.keys())
            )

            availability = st.selectbox(
                "Availability",
                ["Y", "N"],
                format_func=lambda x:
                    "Available" if x == "Y" else "Unavailable"
            )

            if st.button("Update Availability"):

                cursor.execute(
                    "UPDATE menu SET availability = %s WHERE code = %s",
                    (availability, food_names[selected_food])
                )

                db.commit()

                st.success("Availability updated!")

        else:

            st.info("No food items available.")
    
    elif option == "Mark Order as Served":

        st.subheader("Serve Orders")

        cursor.execute(
            "SELECT * FROM orders WHERE status = 'PENDING'"
        )

        pending_orders = cursor.fetchall()

        if pending_orders:

            for order in pending_orders:

                st.subheader(f'Order Number: {order["order_id"]}')

                cursor.execute(
                    "SELECT * FROM order_items WHERE order_id = %s",
                    (order["order_id"],)
                )

                items = cursor.fetchall()

                for item in items:

                    st.write(
                        f'{item["food_name"]} - '
                        f'Quantity: {item["quantity"]} - '
                    f'Price: ₹{item["unit_price"]}'
                    )

                st.write(f'Total: ₹{order["total"]}')

                if st.button(
                    "Mark as Served",
                    key=f'serve_{order["order_id"]}'
                ):

                    cursor.execute(
                        """
                        UPDATE orders
                        SET status = 'SERVED'
                        WHERE order_id = %s AND status = 'PENDING'
                        """,
                        (order["order_id"],)
                    )

                    db.commit()

                    st.success(
                        f'Order {order["order_id"]} marked as served!'
                    )

                    st.rerun()

                st.divider()

        else:

            st.info("No pending orders.")


    elif option == "Daily Sales Report":

        st.subheader("Daily Sales Report")

        report_date = st.date_input(
            "Select Date",
            value=date.today()
        )

        if st.button("Generate Report"):

            cursor.execute(
                """
                SELECT COUNT(*) AS order_count,
                       COALESCE(SUM(total), 0) AS revenue
                FROM orders
                WHERE DATE(order_date) = %s
                AND status != 'CANCELLED'
                """,
                (report_date,)
            )

            result = cursor.fetchone()

            st.write(
                "Number of Orders:",
                result["order_count"]
            )

            st.write(
                "Total Revenue: ₹",
                result["revenue"]
            )

            cursor.execute(
                """
                SELECT order_items.food_name,
                       SUM(order_items.quantity) AS quantity_sold
                FROM order_items
                JOIN orders
                ON order_items.order_id = orders.order_id
                WHERE DATE(orders.order_date) = %s
                AND orders.status != 'CANCELLED'
                GROUP BY order_items.food_name
                """,
                (report_date,)
            )

            sales = cursor.fetchall()

            st.subheader("Quantity Sold")

            if sales:

                for item in sales:

                    st.write(
                        f'{item["food_name"]} - '
                        f'{item["quantity_sold"]}'
                    )

                top_item = max(
                    sales,
                    key=lambda x: x["quantity_sold"]
                )

                st.success(
                    f'Top-selling item: {top_item["food_name"]}'
                )

            else:

                st.info("No sales on this date.")

cursor.close()
db.close()
