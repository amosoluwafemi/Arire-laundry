from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from . import orders_bp
from app.extensions import mysql
import random, string
from datetime import datetime


def generate_order_code():
    suffix = ''.join(random.choices(string.digits, k=5))
    return f"ARL-{suffix}"


@orders_bp.route('/')
@login_required
def index():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT o.*, c.full_name AS customer_name
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        ORDER BY o.created_at DESC
    """)
    orders = cur.fetchall()
    cur.close()
    return render_template('orders/index.html', orders=orders)


@orders_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        notes       = request.form.get('notes')
        item_names  = request.form.getlist('item_name[]')
        quantities  = request.form.getlist('quantity[]')
        unit_prices = request.form.getlist('unit_price[]')

        if not item_names or not any(item_names):
            flash('Please add at least one item to the order.', 'warning')
            return redirect(url_for('orders.create'))

        order_code   = generate_order_code()
        total_amount = sum(
            int(q) * float(p)
            for q, p in zip(quantities, unit_prices)
            if q and p
        )

        # Insert order
        cur.execute("""
            INSERT INTO orders (order_code, customer_id, created_by, total_amount, notes)
            VALUES (%s, %s, %s, %s, %s)
        """, (order_code, customer_id, current_user.id, total_amount, notes))
        order_id = cur.lastrowid

        # Insert order items
        for name, qty, price in zip(item_names, quantities, unit_prices):
            if name and qty and price:
                subtotal = int(qty) * float(price)
                cur.execute("""
                    INSERT INTO order_items (order_id, item_name, quantity, unit_price, subtotal)
                    VALUES (%s, %s, %s, %s, %s)
                """, (order_id, name, qty, price, subtotal))

        # Auto-create delivery record
        cur.execute("""
            INSERT INTO deliveries (order_id, delivery_address)
            VALUES (%s, %s)
        """, (order_id, ''))

        mysql.connection.commit()
        cur.close()

        flash(f'Order {order_code} created successfully!', 'success')
        return redirect(url_for('orders.index'))

    # GET - load customers
    cur.execute("SELECT id, full_name, phone FROM customers ORDER BY full_name")
    customers = cur.fetchall()
    cur.close()
    return render_template('orders/create.html', customers=customers)


@orders_bp.route('/view/<int:order_id>')
@login_required
def view(order_id):
    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT o.*, c.full_name AS customer_name, c.phone AS customer_phone,
               u.full_name AS created_by_name
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        JOIN users u ON o.created_by = u.id
        WHERE o.id = %s
    """, (order_id,))
    order = cur.fetchone()

    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('orders.index'))

    cur.execute("SELECT * FROM order_items WHERE order_id = %s", (order_id,))
    items = cur.fetchall()

    cur.execute("SELECT * FROM payments WHERE order_id = %s", (order_id,))
    payments = cur.fetchall()

    cur.execute("SELECT * FROM deliveries WHERE order_id = %s", (order_id,))
    delivery = cur.fetchone()

    cur.close()
    return render_template('orders/view.html',
        order=order, items=items, payments=payments, delivery=delivery)


@orders_bp.route('/update-status/<int:order_id>', methods=['POST'])
@login_required
def update_status(order_id):
    new_status = request.form.get('status')
    cur = mysql.connection.cursor()
    cur.execute("UPDATE orders SET status = %s WHERE id = %s", (new_status, order_id))
    mysql.connection.commit()
    cur.close()
    flash('Order status updated!', 'success')
    return redirect(url_for('orders.view', order_id=order_id))


@orders_bp.route('/delete/<int:order_id>', methods=['POST'])
@login_required
def delete(order_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT order_code FROM orders WHERE id = %s", (order_id,))
    order = cur.fetchone()

    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('orders.index'))

    cur.execute("DELETE FROM orders WHERE id = %s", (order_id,))
    mysql.connection.commit()
    cur.close()

    flash(f'Order {order["order_code"]} deleted.', 'info')
    return redirect(url_for('orders.index'))
@orders_bp.route('/invoice/<int:order_id>')
@login_required
def invoice(order_id):
    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT o.*, c.full_name AS customer_name, c.phone AS customer_phone,
               c.email AS customer_email, c.address AS customer_address,
               u.full_name AS created_by_name
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        JOIN users u ON o.created_by = u.id
        WHERE o.id = %s
    """, (order_id,))
    order = cur.fetchone()

    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('orders.index'))

    cur.execute("SELECT * FROM order_items WHERE order_id = %s", (order_id,))
    items = cur.fetchall()

    cur.execute("""
        SELECT COALESCE(SUM(amount_paid), 0) AS total_paid
        FROM payments WHERE order_id = %s
    """, (order_id,))
    total_paid = cur.fetchone()['total_paid']

    balance = order['total_amount'] - total_paid

    cur.close()
    return render_template('orders/invoice.html',
        order=order,
        items=items,
        total_paid=total_paid,
        balance=balance
    )