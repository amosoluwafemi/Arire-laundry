from flask import render_template
from flask_login import login_required
from . import dashboard_bp
from app.extensions import mysql


@dashboard_bp.route('/')
@login_required
def index():
    cur = mysql.connection.cursor()

    # Total customers
    cur.execute("SELECT COUNT(*) AS total FROM customers")
    total_customers = cur.fetchone()['total']

    # Total orders
    cur.execute("SELECT COUNT(*) AS total FROM orders")
    total_orders = cur.fetchone()['total']

    # Orders by status
    cur.execute("""
        SELECT status, COUNT(*) AS count 
        FROM orders 
        GROUP BY status
    """)
    order_statuses = cur.fetchall()

    # Total revenue (fully paid)
    cur.execute("SELECT COALESCE(SUM(amount_paid), 0) AS total FROM payments")
    total_revenue = cur.fetchone()['total']

    # Pending deliveries
    cur.execute("""
        SELECT COUNT(*) AS total FROM deliveries 
        WHERE delivery_status != 'delivered'
    """)
    pending_deliveries = cur.fetchone()['total']

    # Recent 5 orders
    cur.execute("""
        SELECT o.id, o.order_code, o.status, o.total_amount, o.created_at,
               c.full_name AS customer_name
        FROM orders o
        JOIN customers c ON o.customer_id = c.id
        ORDER BY o.created_at DESC
        LIMIT 5
    """)
    recent_orders = cur.fetchall()

    cur.close()

    return render_template('dashboard/index.html',
        total_customers=total_customers,
        total_orders=total_orders,
        order_statuses=order_statuses,
        total_revenue=total_revenue,
        pending_deliveries=pending_deliveries,
        recent_orders=recent_orders
    )