from flask_mail import Mail, Message
from flask import Flask, render_template, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash, check_password_hash
import random
import string
import os   # ✅ added

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'muskanydv480@gmail.com'

# ✅ FIX (IMPORTANT SECURITY): Removed the quotes around os.environ.get
app.config['MAIL_PASSWORD'] = os.environ.get("MAIL_PASSWORD", "YOUR_APP_PASSWORD_HERE")

mail = Mail(app)

basedir = os.path.abspath(os.path.dirname(__file__))

# ✅ NEW DATABASE CONFIG FOR VERCEL & NEON (Cloud DB setup)
db_url = os.environ.get("DATABASE_URL", 'sqlite:///' + os.path.join(basedir, 'visitor.db'))
# SQLAlchemy 1.4+ fix for postgres urls
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

class User(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(200), nullable=False, unique=True)
    password = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Visitor(db.Model):
    sno = db.Column(db.Integer, primary_key=True)

class Visit(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.sno'), nullable=False)
    visitor_name = db.Column(db.String(200), nullable=False)
    visitor_email = db.Column(db.String(200), nullable=False)
    visitor_phone = db.Column(db.String(20), nullable=True)
    company_name = db.Column(db.String(200), nullable=False)
    visit_type = db.Column(db.String(50), nullable=False)  # company, office, college
    visit_date = db.Column(db.Date, nullable=False)
    visit_time = db.Column(db.Time, nullable=False)
    purpose = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), default='scheduled')  # scheduled, completed, cancelled
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    user = db.relationship('User', backref=db.backref('visits', lazy=True))

class Feedback(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    visit_id = db.Column(db.Integer, db.ForeignKey('visit.sno'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.sno'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    
    visit = db.relationship('Visit', backref=db.backref('feedbacks', lazy=True))
    user = db.relationship('User', backref=db.backref('user_feedbacks', lazy=True))

class OTP(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.sno'), nullable=False)
    otp_code = db.Column(db.String(6), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    expires_at = db.Column(db.DateTime, nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    
    user = db.relationship('User', backref=db.backref('otps', lazy=True))

def generate_otp():
    """Generate a 6-digit OTP"""
    return ''.join(random.choices(string.digits, k=6))

def send_otp_email(user_email, otp_code, purpose='login'):
    """Send OTP to user's email"""
    if purpose == 'registration':
        subject = 'Verify Your Email - Registration OTP'
        body = f"Welcome! Your OTP code for email verification is: {otp_code}. This code will expire in 10 minutes."
    else:
        subject = 'Your Login OTP Code'
        body = f"Your OTP code for login is: {otp_code}. This code will expire in 10 minutes."
    
    msg = Message(
        subject,
        sender=app.config['MAIL_USERNAME'],
        recipients=[user_email]
    )
    msg.body = body
    mail.send(msg)

def create_and_send_otp(user, purpose='login'):
    """Create OTP for user and send via email"""
    # Delete any existing unused OTPs for this user
    OTP.query.filter_by(user_id=user.sno, is_used=False).delete()
    
    # Generate new OTP
    otp_code = generate_otp()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    # Save OTP to database
    new_otp = OTP(
        user_id=user.sno,
        otp_code=otp_code,
        expires_at=expires_at
    )
    db.session.add(new_otp)
    db.session.commit()
    
    # Send OTP via email
    send_otp_email(user.email, otp_code)
    
    return otp_code

with app.app_context():
    db.create_all()

    import os
    print("DB PATH:", os.path.abspath("visitor.db"))

    # Create admin user if not exists
    admin_email = 'admin@visitor.com'
    admin_user = User.query.filter_by(email=admin_email).first()
    if not admin_user:
        admin_password = generate_password_hash('admin123')
        admin = User(
            name='System Administrator',
            email=admin_email,
            password=admin_password,
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()
        print("Admin user created: admin@visitor.com / admin123")

@app.route('/')
def home():
    # Get upcoming visits for display
    from datetime import datetime, date
    upcoming_visits = Visit.query.filter(Visit.visit_date >= date.today()).order_by(Visit.visit_date.asc(), Visit.visit_time.asc()).limit(6).all()
    return render_template('index.html', upcoming_visits=upcoming_visits)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/register', methods=["GET","POST"])
def register():
    if 'user_id' in session:
        return redirect('/')

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please login.', 'error')
            return redirect('/login')

        # Hash password
        hashed_password = generate_password_hash(password)
        phone = request.form.get('phone', '')

        new_user = User(
            name=name,
            email=email,
            password=hashed_password,
            phone=phone
        )

        db.session.add(new_user)
        db.session.commit()
        
        # Generate and send OTP for email verification
        otp_code = create_and_send_otp(new_user, purpose='registration')
        
        # Store temporary session data for OTP verification
        session['temp_user_id'] = new_user.sno
        session['temp_user_name'] = new_user.name
        session['temp_is_admin'] = new_user.is_admin
        
        flash(f'Registration successful! Please check your email for OTP verification.', 'info')
        return redirect('/verify_registration_otp')

    return render_template('register.html')

@app.route('/login', methods=["GET","POST"])
def login():
    if 'user_id' in session:
        return redirect('/')

    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.sno
            session['user_name'] = user.name
            session['is_admin'] = user.is_admin
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect('/')
        else:
            flash('Invalid email or password. Please try again.', 'error')
            return redirect('/login')

    return render_template('login.html')

@app.route('/verify_registration_otp', methods=["GET","POST"])
def verify_registration_otp():
    # Check if user has completed registration
    if 'temp_user_id' not in session:
        flash('Please complete registration first.', 'error')
        return redirect('/register')
    
    if request.method == 'POST':
        otp_code = request.form['otp_code']
        
        # Find valid OTP for this user
        otp = OTP.query.filter_by(
            user_id=session['temp_user_id'],
            otp_code=otp_code,
            is_used=False
        ).filter(OTP.expires_at > datetime.now(timezone.utc)).first()
        
        if otp:
            # Mark OTP as used
            otp.is_used = True
            db.session.commit()
            
            # Convert temp session to permanent session
            session['user_id'] = session['temp_user_id']
            session['user_name'] = session['temp_user_name']
            session['is_admin'] = session['temp_is_admin']
            
            # Clear temp session data
            session.pop('temp_user_id', None)
            session.pop('temp_user_name', None)
            session.pop('temp_is_admin', None)
            
            flash(f'Registration complete! Welcome, {session["user_name"]}!', 'success')
            return redirect('/')
        else:
            flash('Invalid or expired OTP. Please try again.', 'error')
            return redirect('/verify_registration_otp')
    
    return render_template('verify_registration_otp.html')

@app.route('/resend_registration_otp')
def resend_registration_otp():
    if 'temp_user_id' not in session:
        flash('Please complete registration first.', 'error')
        return redirect('/register')
    
    user = User.query.get(session['temp_user_id'])
    if user:
        otp_code = create_and_send_otp(user, purpose='registration')
        flash(f'OTP code: {otp_code}', 'info')
    
    return redirect('/verify_registration_otp')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect('/')

@app.route('/debug')
def debug():
    session_data = {k: v for k, v in session.items()}
    return f"Session: {session_data}"

@app.route('/admin')
def admin():
    # Check if user is logged in and is admin
    if 'user_id' not in session or not session.get('is_admin', False):
        flash('Access denied. Admin privileges required.', 'error')
        return redirect('/')
    
    from datetime import datetime
    users = User.query.order_by(User.created_at.desc()).all()
    visits = Visit.query.order_by(Visit.created_at.desc()).all()
    
    # Calculate time ago for each user
    for user in users:
        now = datetime.now(timezone.utc)
        # Ensure user.created_at is timezone-aware
        if user.created_at.tzinfo is None:
            created_at = user.created_at.replace(tzinfo=timezone.utc)
        else:
            created_at = user.created_at
        
        hours_diff = (now - created_at).total_seconds() / 3600
        if hours_diff < 1:
            user.time_ago = "Just now"
        elif hours_diff < 24:
            user.time_ago = f"{int(hours_diff)} hours ago"
        else:
            user.time_ago = f"{int(hours_diff/24)} days ago"
    edit_user = None
    edit_id = request.args.get('edit')

    if edit_id:
        edit_user = User.query.get(edit_id)
    
    return render_template('admin.html', users=users, visits=visits, edit_user=edit_user)

@app.route('/delete/<int:sno>' , methods=['POST'])
def delete(sno):
    if 'user_id' not in session or not session.get('is_admin', False):
        flash('Access denied.', 'error')
        return redirect('/')
        
    user = User.query.get_or_404(sno)
    OTP.query.filter_by(user_id=sno).delete()
    Visit.query.filter_by(user_id=sno).delete()
    Feedback.query.filter_by(user_id=sno).delete()
    db.session.delete(user)
    db.session.commit()
    flash('User deleted successfully.', 'success')
    return redirect('/admin')

@app.route('/update/<int:sno>', methods=["GET","POST"])
def update(sno):
    if 'user_id' not in session or not session.get('is_admin', False):
        flash('Access denied.', 'error')
        return redirect('/')
    if request.method == 'GET':
        return redirect(f'/admin?edit={sno}')     
    user = User.query.get_or_404(sno)
    if request.method == 'POST':
        user.name = request.form['name']
        user.email = request.form['email']
        user.phone = request.form.get('phone', '')
        db.session.commit()
        flash('User updated successfully.', 'success')
        return redirect('/admin')
    
    # Get all users and visits for the admin template
    users = User.query.order_by(User.created_at.desc()).all()
    visits = Visit.query.order_by(Visit.created_at.desc()).all()
    
    # Calculate time ago for each user
    for u in users:
        now = datetime.now(timezone.utc)
        hours_diff = (now - u.created_at).total_seconds() / 3600
        if hours_diff < 1:
            u.time_ago = "Just now"
        elif hours_diff < 24:
            u.time_ago = f"{int(hours_diff)} hours ago"
        else:
            u.time_ago = f"{int(hours_diff/24)} days ago"
    
    return render_template('admin.html', users=users, visits=visits, edit_user=user)

@app.route('/book_visit', methods=["GET","POST"])
def book_visit():
    if 'user_id' not in session:
        flash('Please login to book a visit.', 'error')
        return redirect('/login')
    
    if request.method == 'POST':
        visitor_name = request.form['visitor_name']
        visitor_email = request.form['visitor_email']
        visitor_phone = request.form.get('visitor_phone', '')
        company_name = request.form['company_name']
        visit_type = request.form['visit_type']
        visit_date = datetime.strptime(request.form['visit_date'], '%Y-%m-%d').date()
        visit_time = datetime.strptime(request.form['visit_time'], '%H:%M').time()
        purpose = request.form['purpose']
        
        new_visit = Visit(
            user_id=session['user_id'],
            visitor_name=visitor_name,
            visitor_email=visitor_email,
            visitor_phone=visitor_phone,
            company_name=company_name,
            visit_type=visit_type,
            visit_date=visit_date,
            visit_time=visit_time,
            purpose=purpose
        )
        
        db.session.add(new_visit)
        db.session.commit()
        
        msg = Message(
            'Visit Booked Successfully',
            sender=app.config['MAIL_USERNAME'],
            recipients=[visitor_email]
        )
        msg.body = f"Hello {visitor_name}, your visit to {company_name} has been booked for {visit_date} at {visit_time}."
        
        mail.send(msg)
        
        flash('Visit booked successfully!', 'success')
        return redirect('/profile')
    
    return render_template('book_visit.html')

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        flash('Please login to view your profile.', 'error')
        return redirect('/login')
    
    user = User.query.get(session['user_id'])
    if user is None:
        flash('User not found. Please login again.', 'error')
        session.clear()
        return redirect('/login')
    
    user_visits = Visit.query.filter_by(user_id=session['user_id']).order_by(Visit.visit_date.desc()).all()
    
    return render_template('profile.html', user=user, visits=user_visits)

@app.route('/update_visit/<int:visit_id>', methods=["GET","POST"])
def update_visit(visit_id):
    if 'user_id' not in session:
        flash('Please login to update a visit.', 'error')
        return redirect('/login')
    
    visit = Visit.query.get_or_404(visit_id)
    
    if visit.user_id != session['user_id']:
        flash('Access denied.', 'error')
        return redirect('/profile')
    
    if request.method == 'POST':
        visit.visitor_name = request.form['visitor_name']
        visit.visitor_email = request.form['visitor_email']
        visit.visitor_phone = request.form.get('visitor_phone', '')
        visit.company_name = request.form['company_name']
        visit.visit_type = request.form['visit_type']
        visit.visit_date = datetime.strptime(request.form['visit_date'], '%Y-%m-%d').date()
        visit.visit_time = datetime.strptime(request.form['visit_time'], '%H:%M').time()
        visit.purpose = request.form['purpose']
        
        db.session.commit()
        flash('Visit updated successfully!', 'success')
        return redirect('/profile')
    
    return render_template('update_visit.html', visit=visit)

@app.route('/delete_visit/<int:visit_id>', methods=['POST'])
def delete_visit(visit_id):
    if 'user_id' not in session:
        flash('Please login to delete a visit.', 'error')
        return redirect('/login')
    
    visit = Visit.query.get_or_404(visit_id)
    
    if visit.user_id != session['user_id']:
        flash('Access denied.', 'error')
        return redirect('/profile')
    
    db.session.delete(visit)
    db.session.commit()
    flash('Visit deleted successfully!', 'success')
    return redirect('/profile')

@app.route('/feedback/<int:visit_id>', methods=["GET","POST"])
def feedback(visit_id):
    if 'user_id' not in session:
        flash('Please login to submit feedback.', 'error')
        return redirect('/login')
    
    visit = Visit.query.get_or_404(visit_id)
    
    if visit.user_id != session['user_id']:
        flash('Access denied.', 'error')
        return redirect('/profile')
    
    if request.method == 'POST':
        rating = int(request.form['rating'])
        comment = request.form.get('comment', '')
        
        existing_feedback = Feedback.query.filter_by(visit_id=visit_id, user_id=session['user_id']).first()
        if existing_feedback:
            existing_feedback.rating = rating
            existing_feedback.comment = comment
            flash('Feedback updated successfully!', 'success')
        else:
            new_feedback = Feedback(
                visit_id=visit_id,
                user_id=session['user_id'],
                rating=rating,
                comment=comment
            )
            db.session.add(new_feedback)
            flash('Feedback submitted successfully!', 'success')
        
        db.session.commit()
        return redirect('/profile')
    
    return render_template('feedback.html', visit=visit)

if __name__ == "__main__":
    app.run()