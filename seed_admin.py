from werkzeug.security import generate_password_hash
from app import create_app
from app.extensions import mysql

app = create_app()

with app.app_context():
    hashed = generate_password_hash('admin123')
    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO users (full_name, email, password, role)
        VALUES (%s, %s, %s, %s)
    """, ('Arire Admin', 'admin@arirelaundry.com', hashed, 'admin'))
    mysql.connection.commit()
    cur.close()
    print("✅ Admin user created successfully!")