import os
from flask import Flask, render_template, url_for, flash, redirect, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, current_user, login_user, logout_user, login_required
from forms import RegistrationForm, LoginForm, DishForm
from config import Config
from flask_migrate import Migrate
from models import db, User, Dish, Order
from werkzeug.utils import secure_filename
from datetime import datetime
from math import radians, cos, sin, sqrt, atan2

import geocoder

UPLOAD_FOLDER = 'static/dish_images'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config.from_object(Config)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db.init_app(app)
migrate = Migrate(app, db)

bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Haversine formula to calculate distance between two points (latitude/longitude)
def haversine(lat1, lon1, lat2, lon2):
    # Check if any of the latitude or longitude values are None
    if None in (lat1, lon1, lat2, lon2):
        raise ValueError("Latitude and longitude values cannot be None.")

    R = 6371.0  # Earth radius in kilometers
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = (sin(dlat / 2) ** 2 + 
         cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2)
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c

@app.route('/')
@app.route('/home')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        
        # Get geolocation
        g = geocoder.ip('me')  # This uses the user's IP to get the location
        lat, lng = g.latlng if g.latlng else (None, None)  # Get lat/lng or None
        
        user = User(
            username=form.username.data,
            email=form.email.data,
            password=hashed_password,
            is_cook=form.is_cook.data,
            is_delivery_personnel=form.is_delivery_personnel.data,
            lat=lat,
            lng=lng
        )
        db.session.add(user)
        db.session.commit()
        flash('Account created! You can now log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('home'))
        else:
            flash('Login Unsuccessful. Please check email and password', 'danger')
    return render_template('login.html', form=form)


@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_cook:
        dishes = Dish.query.filter_by(cook_id=current_user.id).all()
        orders = Order.query.join(Dish).filter(Dish.cook_id == current_user.id).all()
        return render_template('cook_dashboard.html', dishes=dishes, orders=orders)
    elif current_user.is_delivery_personnel:
        # Redirect to the delivery dashboard
        return redirect(url_for('delivery_dashboard'))
    else:
        # Show dishes only within 2 km radius of the consumer
        user_lat = current_user.lat
        user_lng = current_user.lng
        dishes = Dish.query.join(User).all()
        nearby_dishes = []

        for dish in dishes:
            cook = dish.cook
            if cook.lat and cook.lng:
                distance = haversine(user_lat, user_lng, cook.lat, cook.lng)
                if distance <= 2:  # 2 km radius
                    nearby_dishes.append(dish)

        return render_template('consumer_dashboard.html', dishes=nearby_dishes)


@app.route('/add_dish', methods=['GET', 'POST'])
@login_required
def add_dish():
    if not current_user.is_cook:
        return redirect(url_for('dashboard'))
    form = DishForm()
    if form.validate_on_submit():
        image_file = None
        if form.image.data:
            image_file = secure_filename(form.image.data.filename)
            name, ext = os.path.splitext(image_file)
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            image_file = f"{name}_{timestamp}{ext}"
            form.image.data.save(os.path.join(app.config['UPLOAD_FOLDER'], image_file))
        else:
            image_file = 'default_dish.jpg'

        dish = Dish(
            name=form.name.data,
            description=form.description.data,
            price=form.price.data,
            image_file=image_file,
            cook_id=current_user.id
        )
        db.session.add(dish)
        db.session.commit()
        flash('Dish added successfully!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('add_dish.html', form=form)

@app.route('/remove_dish/<int:dish_id>', methods=['POST'])
@login_required
def remove_dish(dish_id):
    dish = Dish.query.get_or_404(dish_id)
    if dish.cook_id != current_user.id:
        flash('You cannot delete this dish.', 'danger')
        return redirect(url_for('dashboard'))

    if dish.orders:
        flash('Cannot delete dish because there are existing orders.', 'danger')
        return redirect(url_for('dashboard'))

    db.session.delete(dish)
    db.session.commit()
    flash('Dish removed successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/order/<int:dish_id>')
@login_required
def order_dish(dish_id):
    dish = Dish.query.get_or_404(dish_id)
    order = Order(consumer_id=current_user.id, dish_id=dish_id)
    db.session.add(order)
    db.session.commit()
    flash('Order placed successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/update_location/cook', methods=['POST'])
@login_required
def update_cook_location():
    data = request.get_json()  # Get JSON data from the request
    if data:
        current_user.lat = data['lat']  # Update user's latitude
        current_user.lng = data['lng']  # Update user's longitude
        
        db.session.commit()  # Commit the changes to the database
        return jsonify({'message': 'Cook location updated successfully!'}), 200
    else:
        return jsonify({'message': 'Error updating cook location.'}), 400

@app.route('/update_location/consumer', methods=['POST'])
@login_required
def update_consumer_location():
    data = request.get_json()  # Get JSON data from the request
    if data:
        current_user.lat = data['lat']  # Update user's latitude
        current_user.lng = data['lng']  # Update user's longitude
        
        db.session.commit()  # Commit the changes to the database
        return jsonify({'message': 'Consumer location updated successfully!'}), 200
    else:
        return jsonify({'message': 'Error updating consumer location.'}), 400

@app.route('/delivery_dashboard')
@login_required
def delivery_dashboard():
    # Check if the current user is a delivery personnel
    if current_user.is_delivery_personnel:
        # Fetch all orders from the database
        orders = Order.query.all()  # Get all orders
        return render_template('delivery_dashboard.html', orders=orders)
    else:
        # Redirect to home or an error page if the user is not a delivery personnel
        flash('Access denied. You are not authorized to view this page.', 'danger')
        return redirect(url_for('home'))


if __name__ == '__main__':
    app.run(debug=True, port=3000)
