from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from . import delivery_bp
from app.extensions import mysql


@delivery_bp.route('/')
@login_required
def index():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT d.*, o.order_code, c.full_name AS customer_name,
               c.phone AS customer_phone, u.full_name AS handled_by_name
        FROM deliveries d
        JOIN orders o ON d.order_id = o.id
        JOIN customers c ON o.customer_id = c.id
        LEFT JOIN users u ON d.handled_by = u.id
        ORDER BY d.id DESC
    """)
    deliveries = cur.fetchall()

    # Summary counts
    cur.execute("SELECT COUNT(*) AS total FROM deliveries WHERE pickup_status = 'not_picked'")
    not_picked = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) AS total FROM deliveries WHERE delivery_status = 'out_for_delivery'")
    out_for_delivery = cur.fetchone()['total']

    cur.execute("SELECT COUNT(*) AS total FROM deliveries WHERE delivery_status = 'delivered'")
    delivered = cur.fetchone()['total']

    cur.close()
    return render_template('delivery/index.html',
        deliveries=deliveries,
        not_picked=not_picked,
        out_for_delivery=out_for_delivery,
        delivered=delivered
    )


@delivery_bp.route('/update/<int:order_id>', methods=['GET', 'POST'])
@login_required
def update(order_id):
    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT d.*, o.order_code, c.full_name AS customer_name, c.address
        FROM deliveries d
        JOIN orders o ON d.order_id = o.id
        JOIN customers c ON o.customer_id = c.id
        WHERE d.order_id = %s
    """, (order_id,))
    delivery = cur.fetchone()

    if not delivery:
        flash('Delivery record not found.', 'danger')
        return redirect(url_for('delivery.index'))

    # Load staff list for assignment
    cur.execute("SELECT id, full_name FROM users ORDER BY full_name")
    staff = cur.fetchall()

    if request.method == 'POST':
        pickup_address   = request.form.get('pickup_address')
        delivery_address = request.form.get('delivery_address')
        pickup_status    = request.form.get('pickup_status')
        delivery_status  = request.form.get('delivery_status')
        pickup_date      = request.form.get('pickup_date') or None
        delivery_date    = request.form.get('delivery_date') or None
        handled_by       = request.form.get('handled_by') or None
        notes            = request.form.get('notes')

        cur.execute("""
            UPDATE deliveries
            SET pickup_address=%s, delivery_address=%s,
                pickup_status=%s, delivery_status=%s,
                pickup_date=%s, delivery_date=%s,
                handled_by=%s, notes=%s
            WHERE order_id=%s
        """, (
            pickup_address, delivery_address,
            pickup_status, delivery_status,
            pickup_date, delivery_date,
            handled_by, notes, order_id
        ))
        mysql.connection.commit()
        cur.close()

        flash('Delivery info updated successfully!', 'success')
        return redirect(url_for('orders.view', order_id=order_id))

    cur.close()
    return render_template('delivery/update.html', delivery=delivery, staff=staff)