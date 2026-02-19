import os
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime

# Initialize App
app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hostel_portal.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB limit

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'admin_login'

# --- Models ---

class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class College(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(3), unique=True, nullable=False) # 3-digit code
    name = db.Column(db.String(150), nullable=False)
    college_type = db.Column(db.String(20), nullable=False) # Girls, Boys, Co-ed
    availability = db.Column(db.String(50), nullable=False) # Boys, Girls, Both, N/A
    
    photos = db.relationship('HostelPhoto', backref='college', cascade="all, delete-orphan")
    menus = db.relationship('FoodMenu', backref='college', cascade="all, delete-orphan")
    allowed_pins = db.relationship('StudentPin', backref='college', cascade="all, delete-orphan")
    reviews = db.relationship('Review', backref='college', cascade="all, delete-orphan")

class HostelPhoto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('college.id'), nullable=False)
    image_filename = db.Column(db.String(100), nullable=False)

class FoodMenu(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('college.id'), nullable=False)
    day = db.Column(db.String(20), nullable=False)
    breakfast = db.Column(db.String(200))
    lunch = db.Column(db.String(200))
    dinner = db.Column(db.String(200))

class StudentPin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('college.id'), nullable=False)
    pin_code = db.Column(db.String(10), unique=True, nullable=False)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    college_id = db.Column(db.Integer, db.ForeignKey('college.id'), nullable=False)
    student_pin = db.Column(db.String(10), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=False)
    photo_filename = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return Admin.query.get(int(user_id))

# --- Routes ---

@app.route('/')
def home():
    colleges = College.query.all()
    return render_template('index.html', colleges=colleges)

@app.route('/college/<int:college_id>')
def college_view(college_id):
    college = College.query.get_or_404(college_id)
    # Group menus by day order
    days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    menus = sorted(college.menus, key=lambda x: days_order.index(x.day) if x.day in days_order else 9)
    return render_template('college_view.html', college=college, menus=menus)

@app.route('/college/<int:college_id>/review', methods=['POST'])
def submit_review(college_id):
    college = College.query.get_or_404(college_id)
    pin = request.form.get('pin')
    rating = request.form.get('rating')
    comment = request.form.get('comment')
    photo = request.files.get('review_photo')

    # Validate PIN
    valid_pin = StudentPin.query.filter_by(college_id=college_id, pin_code=pin).first()
    if not valid_pin:
        flash('Invalid Student PIN for this college.', 'danger')
        return redirect(url_for('college_view', college_id=college_id))

    if photo:
        filename = secure_filename(f"rev_{datetime.now().timestamp()}_{photo.filename}")
        photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        new_review = Review(
            college_id=college_id,
            student_pin=pin,
            rating=int(rating),
            comment=comment,
            photo_filename=filename
        )
        db.session.add(new_review)
        db.session.commit()
        flash('Review submitted successfully!', 'success')
    else:
        flash('Photo proof is mandatory for reviews.', 'danger')
        
    return redirect(url_for('college_view', college_id=college_id))

# --- Admin Routes ---

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        admin = Admin.query.filter_by(username=username).first()
        
        if admin and check_password_hash(admin.password, password):
            login_user(admin)
            return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials', 'danger')
    return render_template('admin/login.html')

@app.route('/admin/logout')
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    colleges = College.query.all()
    return render_template('admin/dashboard.html', colleges=colleges)

@app.route('/admin/settings', methods=['GET', 'POST'])
@login_required
def admin_settings():
    if request.method == 'POST':
        new_username = request.form.get('username')
        new_password = request.form.get('password')
        
        current_user.username = new_username
        if new_password:
            current_user.password = generate_password_hash(new_password)
        
        db.session.commit()
        flash('Admin settings updated!', 'success')
    return render_template('admin/settings.html', user=current_user)

@app.route('/admin/college/add', methods=['GET', 'POST'])
@login_required
def add_college():
    if request.method == 'POST':
        code = request.form.get('code')
        if len(code) != 3 or not code.isdigit():
            flash('College Code must be exactly 3 digits.', 'danger')
            return redirect(url_for('add_college'))
            
        new_college = College(
            code=code,
            name=request.form.get('name'),
            college_type=request.form.get('type'),
            availability=request.form.get('availability')
        )
        db.session.add(new_college)
        db.session.commit()
        flash('College added successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/college_form.html', college=None)

@app.route('/admin/college/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_college(id):
    college = College.query.get_or_404(id)
    if request.method == 'POST':
        code = request.form.get('code')
        if len(code) != 3 or not code.isdigit():
            flash('College Code must be exactly 3 digits.', 'danger')
            return redirect(url_for('edit_college', id=id))

        college.code = code
        college.name = request.form.get('name')
        college.college_type = request.form.get('type')
        college.availability = request.form.get('availability')
        db.session.commit()
        flash('College updated!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin/college_form.html', college=college)

@app.route('/admin/college/delete/<int:id>')
@login_required
def delete_college(id):
    college = College.query.get_or_404(id)
    db.session.delete(college)
    db.session.commit()
    flash('College deleted!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/college/<int:id>/photos', methods=['GET', 'POST'])
@login_required
def manage_photos(id):
    college = College.query.get_or_404(id)
    if request.method == 'POST':
        files = request.files.getlist('photos')
        for file in files:
            if file:
                filename = secure_filename(f"col_{id}_{datetime.now().timestamp()}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                new_photo = HostelPhoto(college_id=id, image_filename=filename)
                db.session.add(new_photo)
        db.session.commit()
        flash('Photos uploaded!', 'success')
    return render_template('admin/manage_photos.html', college=college)

@app.route('/admin/photo/delete/<int:photo_id>')
@login_required
def delete_photo(photo_id):
    photo = HostelPhoto.query.get_or_404(photo_id)
    cid = photo.college_id
    # Remove file from disk
    try:
        os.remove(os.path.join(app.config['UPLOAD_FOLDER'], photo.image_filename))
    except:
        pass
    db.session.delete(photo)
    db.session.commit()
    return redirect(url_for('manage_photos', id=cid))

@app.route('/admin/college/<int:id>/menu', methods=['GET', 'POST'])
@login_required
def manage_menu(id):
    college = College.query.get_or_404(id)
    if request.method == 'POST':
        day = request.form.get('day')
        menu_item = FoodMenu.query.filter_by(college_id=id, day=day).first()
        if not menu_item:
            menu_item = FoodMenu(college_id=id, day=day)
            db.session.add(menu_item)
        
        menu_item.breakfast = request.form.get('breakfast')
        menu_item.lunch = request.form.get('lunch')
        menu_item.dinner = request.form.get('dinner')
        db.session.commit()
        flash(f'Menu for {day} updated!', 'success')
    
    menus = {m.day: m for m in college.menus}
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    return render_template('admin/manage_menu.html', college=college, days=days, menus=menus)

@app.route('/admin/college/<int:id>/pins', methods=['GET', 'POST'])
@login_required
def manage_pins(id):
    college = College.query.get_or_404(id)
    if request.method == 'POST':
        pin = request.form.get('pin')
        if pin:
            new_pin = StudentPin(college_id=id, pin_code=pin)
            try:
                db.session.add(new_pin)
                db.session.commit()
                flash('PIN added!', 'success')
            except:
                db.session.rollback()
                flash('PIN already exists.', 'warning')
    return render_template('admin/manage_pins.html', college=college)

@app.route('/admin/pin/delete/<int:pin_id>')
@login_required
def delete_pin(pin_id):
    pin = StudentPin.query.get_or_404(pin_id)
    cid = pin.college_id
    db.session.delete(pin)
    db.session.commit()
    return redirect(url_for('manage_pins', id=cid))

# Initialize DB and Admin
with app.app_context():
    db.create_all()
    if not Admin.query.filter_by(username='admin').first():
        hashed_pw = generate_password_hash('admin123')
        default_admin = Admin(username='admin', password=hashed_pw)
        db.session.add(default_admin)
        db.session.commit()

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000)
