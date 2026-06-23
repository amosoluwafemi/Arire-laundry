from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from . import payments_bp
from app.extensions import mysql


@payments_bp.route('/')
@login_required
def index():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT p.*, o.order_code, c.full_name AS customer_name,
               u.full_name AS received_by_name
        FROM payments p
        JOIN orders o ON p.order_id = o.id
        JOIN customers c ON o.customer_id = c.id
        JOIN users u ON p.received_by = u.id
        ORDER BY p.paid_at DESC
    """)
    payments = cur.fetchall()

    # Summary stats
    cur.execute("SELECT COALESCE(SUM(amount_paid), 0) AS total FROM payments")
    total_collected = cur.fetchone()['total']

    cur.execute("SELECT COALESCE(SUM(amount_paid), 0) AS total FROM payments WHERE payment_status = 'partial'")
    total_partial = cur.fetchone()['total']

    cur.close()
    return render_template('payments/index.html',
        payments=payments,
        total_collected=total_collected,
        total_partial=total_partial
    )


@payments_bp.route('/add/<int:order_id>', methods=['GET', 'POST'])
@login_required
def add(order_id):
    cur = mysql.connection.cursor()

    # Get order info
    cur.execute("""
        SELECT o.*, c.full_name AS customer_name
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        WHERE o.id = %s
    """, (order_id,))
    order = cur.fetchone()

    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('payments.index'))

    # Get total already paid
    cur.execute("""
        SELECT COALESCE(SUM(amount_paid), 0) AS paid
        FROM payments WHERE order_id = %s
    """, (order_id,))
    already_paid = cur.fetchone()['paid']
    balance = order['total_amount'] - already_paid

    if request.method == 'POST':
        amount_paid     = float(request.form.get('amount_paid'))
        payment_method  = request.form.get('payment_method')
        payment_status  = request.form.get('payment_status')

        if amount_paid <= 0:
            flash('Amount must be greater than zero.', 'warning')
            return redirect(url_for('payments.add', order_id=order_id))

        cur.execute("""
            INSERT INTO payments (order_id, amount_paid, payment_method, payment_status, received_by)
            VALUES (%s, %s, %s, %s, %s)
        """, (order_id, amount_paid, payment_method, payment_status, current_user.id))
        mysql.connection.commit()
        cur.close()

        flash(f'Payment of ₦{amount_paid:,.0f} recorded successfully!', 'success')
        return redirect(url_for('orders.view', order_id=order_id))

    cur.close()
    return render_template('payments/add.html',
        order=order,
        already_paid=already_paid,
        balance=balance
    )


@payments_bp.route('/delete/<int:payment_id>', methods=['POST'])
@login_required
def delete(payment_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT order_id FROM payments WHERE id = %s", (payment_id,))
    payment = cur.fetchone()

    if not payment:
        flash('Payment not found.', 'danger')
        return redirect(url_for('payments.index'))

    order_id = payment['order_id']
    cur.execute("DELETE FROM payments WHERE id = %s", (payment_id,))
    mysql.connection.commit()
    cur.close()

    flash('Payment record deleted.', 'info')
    return redirect(url_for('orders.view', order_id=order_id))