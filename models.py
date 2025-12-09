from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False)

    is_cook = db.Column(db.Boolean, default=False)
    is_delivery_personnel = db.Column(db.Boolean, default=False)

    # Location fields for both cooks and consumers as database columns
    lat = db.Column(db.Float, nullable=False, default=0.0)
    lng = db.Column(db.Float, nullable=False, default=0.0)

    # Relationship for dishes cooked by this user (if the user is a cook)
    dishes = db.relationship('Dish', backref='cook', lazy=True)

    # Specify foreign key for orders as consumer
    orders = db.relationship('Order', backref='consumer_order', lazy=True, foreign_keys='Order.consumer_id')

    # Relationship for deliveries handled by this user (if the user is a delivery personnel)
    deliveries = db.relationship('Order', backref='delivery_orders', lazy=True, foreign_keys='Order.delivery_personnel_id')

class Dish(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(200), nullable=True)
    price = db.Column(db.Float, nullable=False)
    image_file = db.Column(db.String(120), nullable=False, default='default_dish.jpg')  # Field for image
    cook_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    # Relationship for orders associated with this dish
    orders = db.relationship('Order', backref='dish', lazy=True, cascade="all, delete-orphan")

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # Consumer of the order
    consumer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    consumer = db.relationship('User', foreign_keys=[consumer_id], backref='consumer_orders')  # Changed backref name to avoid conflict

    # Dish ordered
    dish_id = db.Column(db.Integer, db.ForeignKey('dish.id'), nullable=False)
    
    # Delivery personnel handling the order
    delivery_personnel_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    delivery_personnel = db.relationship('User', foreign_keys=[delivery_personnel_id])  # Removed backref here

    # Order details
    delivery_status = db.Column(db.String(20), nullable=False, default='Pending')
    order_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)  # This serves as the order creation timestamp

    # New fields for pickup and drop locations
    pickup_lat = db.Column(db.Float, nullable=True)
    pickup_long = db.Column(db.Float, nullable=True)
    drop_lat = db.Column(db.Float, nullable=True)
    drop_long = db.Column(db.Float, nullable=True)

    

    def __repr__(self):
        return f'<Order {self.id}, Dish {self.dish_id}, Consumer {self.consumer_id}, Status {self.delivery_status}>'
