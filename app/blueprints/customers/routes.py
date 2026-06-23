from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required
from . import customers_bp
from app.extensions import mysql


@customers_bp.route('/')
@login_required
def index():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT c.*, COUNT(o.id) AS total_orders 
        FROM customers c
        LEFT JOIN orders o ON o.customer_id = c.id
        GROUP BY c.id
        ORDER BY c.created_at DESC
    """)
    customers = cur.fetchall()
    cur.close()
    return render_template('customers/index.html', customers=customers)


@customers_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone     = request.form.get('phone')
        email     = request.form.get('email')
        address   = request.form.get('address')

        cur = mysql.connection.cursor()

        # Check duplicate phone
        cur.execute("SELECT id FROM customers WHERE phone = %s", (phone,))
        existing = cur.fetchone()

        if existing:
            flash('A customer with this phone number already exists.', 'warning')
            return redirect(url_for('customers.add'))

        cur.execute("""
            INSERT INTO customers (full_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
        """, (full_name, phone, email, address))
        mysql.connection.commit()
        cur.close()

        flash(f'Customer "{full_name}" added successfully!', 'success')
        return redirect(url_for('customers.index'))

    return render_template('customers/add.html')


@customers_bp.route('/edit/<int:customer_id>', methods=['GET', 'POST'])
@login_required
def edit(customer_id):
    cur = mysql.connection.cursor()

    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone     = request.form.get('phone')
        email     = request.form.get('email')
        address   = request.form.get('address')

        cur.execute("""
            UPDATE customers 
            SET full_name=%s, phone=%s, email=%s, address=%s
            WHERE id=%s
        """, (full_name, phone, email, address, customer_id))
        mysql.connection.commit()
        cur.close()

        flash('Customer updated successfully!', 'success')
        return redirect(url_for('customers.index'))

    cur.execute("SELECT * FROM customers WHERE id = %s", (customer_id,))
    customer = cur.fetchone()
    cur.close()

    if not customer:
        flash('Customer not found.', 'danger')
        return redirect(url_for('customers.index'))

    return render_template('customers/edit.html', customer=customer)


@customers_bp.route('/view/<int:customer_id>')
@login_required
def view(customer_id):
    cur = mysql.connection.cursor()

    cur.execute("SELECT * FROM customers WHERE id = %s", (customer_id,))
    customer = cur.fetchone()

    cur.execute("""
        SELECT o.order_code, o.status, o.total_amount, o.created_at
        FROM orders o
        WHERE o.customer_id = %s
        ORDER BY o.created_at DESC
    """, (customer_id,))
    orders = cur.fetchall()
    cur.close()

    if not customer:
        flash('Customer not found.', 'danger')
        return redirect(url_for('customers.index'))

    return render_template('customers/view.html', customer=customer, orders=orders)


@customers_bp.route('/delete/<int:customer_id>', methods=['POST'])
@login_required
def delete(customer_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT full_name FROM customers WHERE id = %s", (customer_id,))
    customer = cur.fetchone()

    if not customer:
        flash('Customer not found.', 'danger')
        return