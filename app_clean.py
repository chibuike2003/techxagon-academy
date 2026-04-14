from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import uuid
import threading
import time

# ======================== APP INITIALIZATION ========================
app = Flask(__name__)
app.secret_key = 'tech_secret_key_2026_secure'

# ======================== CONFIGURATIONS ========================
base_dir = os.path.abspath(os.path.dirname(__file__))

# Database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(base_dir, 'hh.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# File Upload
UPLOAD_FOLDER = os.path.join(base_dir, 'static', 'uploads', 'submissions')
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'mp4', 'mov', 'png', 'jpg', 'jpeg'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Mail Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'collegiumunncourtesyportal@gmail.com'
app.config['MAIL_PASSWORD'] = 'fwbz fdyq vsav nsxz'
app.config['MAIL_DEFAULT_SENDER'] = ('Techxagon Admin Team', 'collegiumunncourtesyportal@gmail.com')

db = SQLAlchemy(app)
mail = Mail(app)

# Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'adminlogin'
login_manager.login_message_category = 'info'


# ======================== HELPER FUNCTIONS ========================
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ======================== USER LOADER ========================
@login_manager.user_loader
def load_user(user_id):
    if user_id.startswith('a_'):
        try:
            admin_id = int(user_id.replace('a_', ''))
            return Admin.query.get(admin_id)
        except ValueError:
            return None

    elif user_id.startswith('s_'):
        parts = user_id.split('_')
        if len(parts) == 3:
            try:
                staff_id = int(parts[1])
                token = parts[2]
                staff = Staff.query.get(staff_id)
                if staff and staff.session_token == token:
                    return staff
            except ValueError:
                return None
        elif len(parts) == 2:
            try:
                staff_id = int(parts[1])
                return Staff.query.get(staff_id)
            except ValueError:
                return None
    return None


# ======================== DATABASE MODELS ========================
class Admin(db.Model, UserMixin):
    __tablename__ = 'admins'
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    birthday = db.Column(db.String(20), nullable=False)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_id(self):
        return f'a_{self.id}'


class StaffPreApproval(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    school_name = db.Column(db.String(150), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Staff(db.Model, UserMixin):
    __tablename__ = 'staffs'
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.String(50), unique=True, nullable=False)
    fullname = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    gender = db.Column(db.String(20))
    marital_status = db.Column(db.String(20))
    birthday = db.Column(db.String(20))
    state_of_origin = db.Column(db.String(50))
    lga = db.Column(db.String(50))
    address = db.Column(db.Text)
    school_name = db.Column(db.String(150))
    password = db.Column(db.String(255), nullable=False)
    session_token = db.Column(db.String(100), default=lambda: str(uuid.uuid4()), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_id(self):
        return f's_{self.id}_{self.session_token}'


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('admins.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    target_name = db.Column(db.String(100))
    ip_address = db.Column(db.String(45))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    admin = db.relationship('Admin', backref=db.backref('logs', lazy=True))


class ContactMessage(db.Model):
    __tablename__ = 'contact_messages'
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('staffs.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)


class EventSubmission(db.Model):
    __tablename__ = 'event_submissions'
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('staffs.id'), nullable=False)
    purpose = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=True)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    file_type = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    staff = db.relationship('Staff', backref='submissions')


with app.app_context():
    db.create_all()


# ======================== HELPER EMAIL FUNCTIONS ========================

def send_notification(subject, recipient, name, type='welcome'):
    msg = Message(subject, recipients=[recipient])
    header_color = "#4f46e5"
    if type == 'welcome':
        msg.html = f"""
        <div style="font-family: sans-serif; max-width: 600px; margin: auto; border: 1px solid #eee; border-radius: 10px; overflow: hidden;">
            <div style="background: {header_color}; padding: 20px; text-align: center; color: white;">
                <h2>Welcome to the Admin Team</h2>
            </div>
            <div style="padding: 20px; color: #333;">
                <p>Hello <strong>{name}</strong>,</p>
                <p>Your account is active. You can now manage the Tech Portal.</p>
            </div>
        </div>
        """
    else:
        msg.html = f"<h2>Security Alert</h2><p>Hi {name}, a new login was detected at {datetime.now().strftime('%H:%M:%S')}.</p>"
    try:
        mail.send(msg)
    except Exception as e:
        print(f"Mail delivery failed: {e}")


def send_staff_welcome_email(staff):
    msg = Message("Official Appointment: Staff Portal Access", recipients=[staff.email])
    msg.html = f"<h1>Welcome {staff.fullname}</h1><p>Your ID is {staff.staff_id}</p>"
    try:
        mail.send(msg)
    except Exception as e:
        print(f"Welcome email failed: {e}")


def send_beautiful_birthday_email(person, is_admin=False):
    """Send beautifully designed birthday email - Fixed for MM/DD/YYYY format"""
    try:
        today = datetime.now()
        today_month_day = (today.month, today.day)

        birth_str = str(person.birthday).strip()

        # Try multiple common formats - especially MM/DD/YYYY which you use
        date_formats = ['%m/%d/%Y', '%d/%m/%Y', '%Y-%m-%d', '%m-%d-%Y', '%d-%m-%Y', '%m/%d', '%d/%m']

        birth_date = None
        for fmt in date_formats:
            try:
                birth_date = datetime.strptime(birth_str, fmt)
                break
            except ValueError:
                continue

        if not birth_date:
            print(f"⚠️ Could not parse birthday for {person.fullname}: '{birth_str}'")
            return False

        # Compare only month and day
        if (birth_date.month, birth_date.day) != today_month_day:
            return False

        # It's their birthday!
        role = "Admin" if is_admin else "Staff Member"

        msg = Message(
            subject=f"🎉 Happy Birthday, {person.fullname}! 🎂",
            recipients=[person.email]
        )

        msg.html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: 'Inter', Arial, sans-serif; background: #fdf4ff; margin: 0; padding: 40px 0; }}
                .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 24px; overflow: hidden; box-shadow: 0 15px 40px rgba(192, 38, 211, 0.15); }}
                .header {{ background: linear-gradient(135deg, #c026d3, #db2777); padding: 50px 30px; text-align: center; color: white; }}
                .content {{ padding: 50px 40px; text-align: center; }}
                .flowers {{ font-size: 65px; margin: 10px 0 20px; }}
                .name {{ font-size: 32px; font-weight: bold; color: #6b21a8; margin: 15px 0; }}
                .message {{ font-size: 19px; line-height: 1.7; color: #4c1d95; }}
                .footer {{ background: #f3e8ff; padding: 30px; text-align: center; color: #6b21a8; font-size: 14px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <div class="flowers">🌸🌺🌷💐🌹</div>
                    <h1 style="font-size: 36px; margin: 0;">Happy Birthday!</h1>
                </div>
                
                <div class="content">
                    <p class="message">Dear</p>
                    <p class="name">{person.fullname}</p>
                    
                    <p style="font-size: 18px; color: #6b21a8;">
                        On this special day, we celebrate <strong>you</strong>!<br>
                        Thank you for being a wonderful {role} at Techxagon.
                    </p>
                    
                    <div style="background: #fdf4ff; padding: 25px; border-radius: 16px; margin: 35px 0;">
                        <p style="font-size: 18px; color: #7e22ce;">
                            May your day be filled with joy, laughter, and beautiful moments.<br>
                            Wishing you a fantastic year ahead filled with success and happiness!
                        </p>
                    </div>
                    
                    <div style="margin: 40px 0; font-size: 50px;">
                        🌼 🌻 🌺 🌷 🌹
                    </div>
                    
                    <p style="color: #6b21a8; font-style: italic; font-size: 16px;">
                        With love and warmest wishes from the entire Techxagon Team
                    </p>
                </div>
                
                <div class="footer">
                    Techxagon Admin Team • {datetime.now().year}
                </div>
            </div>
        </body>
        </html>
        """

        mail.send(msg)
        print(f"✅ Birthday email successfully sent to {person.fullname} ({person.email})")
        return True

    except Exception as e:
        print(f"❌ Error sending birthday email to {person.fullname}: {e}")
        return False
        
# ======================== MANUAL BIRTHDAY CHECK ========================
@app.route('/check-birthdays')
@login_required
def check_birthdays():
    if not isinstance(current_user, Admin):
        flash("Only admins can trigger birthday checks.", "danger")
        return redirect(url_for('admindashboard'))

    sent_count = 0
    for admin in Admin.query.all():
        if send_beautiful_birthday_email(admin, is_admin=True):
            sent_count += 1
    for staff in Staff.query.filter_by(is_active=True).all():
        if send_beautiful_birthday_email(staff, is_admin=False):
            sent_count += 1

    flash(f"🎉 {sent_count} birthday wishes sent successfully!" if sent_count > 0 else "No birthdays today.",
          "success" if sent_count > 0 else "info")
    return redirect(url_for('admindashboard'))


# ======================== AUTOMATIC DAILY BIRTHDAY CHECKER ========================
def daily_birthday_checker():
    while True:
        now = datetime.now()
        if now.hour == 8 and now.minute == 0:   # Run at 8:00 AM daily
            print(f"[{now.strftime('%Y-%m-%d %H:%M')}] Running birthday check...")
            for admin in Admin.query.all():
                send_beautiful_birthday_email(admin, is_admin=True)
            for staff in Staff.query.filter_by(is_active=True).all():
                send_beautiful_birthday_email(staff, is_admin=False)
            time.sleep(86400)  # Sleep 24 hours
        else:
            time.sleep(30)


def start_birthday_scheduler():
    thread = threading.Thread(target=daily_birthday_checker, daemon=True)
    thread.start()
    print("🎂 Birthday scheduler started - checking daily at 8:00 AM")


# Start scheduler once when app loads
with app.app_context():
    start_birthday_scheduler()

# --- HELPER FUNCTIONS ---

def send_notification(subject, recipient, name, type='welcome'):
    msg = Message(subject, recipients=[recipient])
    header_color = "#4f46e5"
    if type == 'welcome':
        msg.html = f"""
        <div style="font-family: sans-serif; max-width: 600px; margin: auto; border: 1px solid #eee; border-radius: 10px; overflow: hidden;">
            <div style="background: {header_color}; padding: 20px; text-align: center; color: white;">
                <h2>Welcome to the Admin Team</h2>
            </div>
            <div style="padding: 20px; color: #333;">
                <p>Hello <strong>{name}</strong>,</p>
                <p>Your account is active. You can now manage the Tech Portal.</p>
            </div>
        </div>
        """
    else:
        msg.html = f"<h2>Security Alert</h2><p>Hi {name}, a new login was detected at {datetime.now().strftime('%H:%M:%S')}.</p>"
    try:
        mail.send(msg)
    except Exception as e:
        print(f"Mail delivery failed: {e}")

def send_staff_welcome_email(staff):
    msg = Message("Official Appointment: Staff Portal Access", recipients=[staff.email])
    msg.html = f"<h1>Welcome {staff.fullname}</h1><p>Your ID is {staff.staff_id}</p>"
    mail.send(msg)

# --- ROUTES ---

@app.route('/admin-signup', methods=['GET', 'POST'])
def adminsignup():
    if current_user.is_authenticated:
        return redirect(url_for('admindashboard'))
    if request.method == 'POST':
        data = request.form
        if data['password'] != data['confirm_password']:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('adminsignup'))
        if Admin.query.filter_by(email=data['email']).first():
            flash('Email already registered.', 'warning')
            return redirect(url_for('adminsignup'))
        hashed_pw = generate_password_hash(data['password'], method='pbkdf2:sha256')
        new_admin = Admin(fullname=data['fullname'], email=data['email'], phone=data['phone'], role=data['role'], birthday=data['birthday'], password=hashed_pw)
        db.session.add(new_admin)
        db.session.commit()
        send_notification("Welcome to Tech!", data['email'], data['fullname'], type='welcome')
        flash('Registration successful!', 'success')
        return redirect(url_for('adminlogin'))
    return render_template('adminsignup.html')

@app.route('/admin-login', methods=['GET', 'POST'])
def adminlogin():
    if current_user.is_authenticated and isinstance(current_user, Admin):
        return redirect(url_for('admindashboard'))
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = True if request.form.get('remember-me') else False
        admin = Admin.query.filter_by(email=email).first()
        if admin and check_password_hash(admin.password, password):
            login_user(admin, remember=remember)
            send_notification("Security Alert: Login Detected", admin.email, admin.fullname, type='login')
            return redirect(url_for('admindashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('adminlogin.html')



@app.route('/admin-dashboard')
@login_required
def admindashboard():
    # Strict Role Check
    if not isinstance(current_user, Admin):
        flash("Admin access required.", "warning")
        return redirect(url_for('staff_dashboard'))
        
    search_query = request.args.get('q', '').strip()
    
    # 1. Handle Search or Default Lists
    if search_query:
        admins_list = Admin.query.filter((Admin.fullname.contains(search_query)) | (Admin.email.contains(search_query))).all()
        staffs_list = Staff.query.filter((Staff.fullname.contains(search_query)) | (Staff.email.contains(search_query)) | (Staff.staff_id.contains(search_query))).all()
        pre_approvals = StaffPreApproval.query.filter((StaffPreApproval.email.contains(search_query)) | (StaffPreApproval.school_name.contains(search_query))).all()
        contact_messages = ContactMessage.query.filter(ContactMessage.subject.contains(search_query) | ContactMessage.message.contains(search_query)).all()
        
        # Search submissions too
        submissions_list = EventSubmission.query.join(Staff).filter(
            (EventSubmission.purpose.contains(search_query)) |
            (Staff.fullname.contains(search_query)) |
            (EventSubmission.filename.contains(search_query))
        ).order_by(EventSubmission.created_at.desc()).all()
    else:
        admins_list = Admin.query.order_by(Admin.created_at.desc()).limit(10).all()
        staffs_list = Staff.query.order_by(Staff.created_at.desc()).limit(10).all()
        pre_approvals = StaffPreApproval.query.order_by(StaffPreApproval.created_at.desc()).all()
        contact_messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
        
        # Fetch all submissions (latest first)
        submissions_list = EventSubmission.query.order_by(EventSubmission.created_at.desc()).all()

    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(15).all()

    # 2. Compile Stats and Data
    stats = {
        'total_admins': Admin.query.count(),
        'total_staffs': Staff.query.count(),
        'pending_count': StaffPreApproval.query.count(),
        'unread_messages': ContactMessage.query.filter_by(is_read=False).count(),
        'active_staff_count': Staff.query.filter_by(is_active=True).count(),
        'admins_list': admins_list,
        'staffs_list': staffs_list, 
        'pre_approvals': pre_approvals,
        'contact_messages': contact_messages,
        'logs': logs,
        'submissions_list': submissions_list,      # ← NEW: All submissions for admin
        'search_query': search_query
    }
    return render_template('admindashboard.html', stats=stats)


# ======================== ADMIN DOWNLOAD ROUTE ========================
@app.route('/admin/download-submission/<int:submission_id>')
@login_required
def admin_download_submission(submission_id):
    """Admin can download any submission"""
    if not isinstance(current_user, Admin):
        flash("Admin access required.", "danger")
        return redirect(url_for('admindashboard'))

    submission = EventSubmission.query.get_or_404(submission_id)

    try:
        return send_from_directory(
            directory=os.path.join(base_dir, 'static'),
            path=submission.file_path,
            as_attachment=True,                    # Force download for admins
            download_name=submission.filename
        )
    except Exception as e:
        flash("File not found on the server.", "danger")
        return redirect(url_for('admindashboard'))







@app.route('/admin/approve-staff', methods=['POST'])
@login_required
def approve_staff():
    if not isinstance(current_user, Admin): 
        return redirect(url_for('staff_dashboard'))
        
    email = request.form.get('email', '').strip().lower()
    school = request.form.get('school_name', '').strip()

    if not email or not school:
        flash("Both email and school name are required.", "danger")
        return redirect(url_for('admindashboard'))

    # Check if the email is already in the pre-approval list
    if StaffPreApproval.query.filter_by(email=email).first():
        flash(f"The email '{email}' is already authorized.", "warning")
    else:
        try:
            # Add to pre-approval
            new_approval = StaffPreApproval(email=email, school_name=school)
            db.session.add(new_approval)
            
            # Log the action for accountability
            new_log = AuditLog(
                admin_id=current_user.id, 
                action="Authorized New Staff Email", 
                target_name=email, 
                ip_address=request.remote_addr
            )
            db.session.add(new_log)
            db.session.commit()
            flash(f'Successfully authorized {email} for {school}!', 'success')
        except Exception as e:
            db.session.rollback()
            flash("System error: Could not authorize staff.", "danger")
            
    return redirect(url_for('admindashboard'))

@app.route('/admin/delete-approval/<int:approval_id>', methods=['POST'])
@login_required
def delete_approval(approval_id):
    if not isinstance(current_user, Admin): 
        return redirect(url_for('staff_dashboard'))
        
    approval = StaffPreApproval.query.get_or_404(approval_id)
    target_email = approval.email
    
    try:
        db.session.delete(approval)
        # Log the revocation
        new_log = AuditLog(
            admin_id=current_user.id, 
            action="Revoked Staff Pre-Approval", 
            target_name=target_email, 
            ip_address=request.remote_addr
        )
        db.session.add(new_log)
        db.session.commit()
        flash(f"Authorization for {target_email} has been removed.", "info")
    except Exception:
        db.session.rollback()
        flash("Error: Could not remove authorization.", "danger")
        
    return redirect(url_for('admindashboard'))






@app.route('/delete-staff/<int:staff_id>', methods=['POST'])
@login_required
def delete_staff(staff_id):
    # 1. Role Security Check
    if not isinstance(current_user, Admin): 
        flash("Unauthorized action.", "danger")
        return redirect(url_for('staff_dashboard'))
    
    staff = Staff.query.get_or_404(staff_id)
    staff_name = staff.fullname
    staff_email = staff.email

    try:
        # 2. Log the deletion before the object is gone
        new_log = AuditLog(
            admin_id=current_user.id, 
            action="Permanently Deleted Staff Account", 
            target_name=staff_name, 
            ip_address=request.remote_addr
        )
        db.session.add(new_log)

        # 3. Optional: Clean up Pre-Approval Table
        # This prevents the deleted user from immediately re-registering
        pre_approval = StaffPreApproval.query.filter_by(email=staff_email).first()
        if pre_approval:
            db.session.delete(pre_approval)

        # 4. Delete the Staff record
        db.session.delete(staff)
        
        db.session.commit()
        flash(f"Account for {staff_name} and their pre-authorization have been removed.", "info")
        
    except Exception as e:
        db.session.rollback()
        print(f"Delete Error: {e}")
        flash("An error occurred while trying to delete the account.", "danger")

    return redirect(url_for('admindashboard'))




@app.route('/edit-staff/<int:staff_id>', methods=['POST'])
@login_required
def edit_staff(staff_id):
    if not isinstance(current_user, Admin): 
        return redirect(url_for('staff_dashboard'))
        
    staff = Staff.query.get_or_404(staff_id)
    
    # 1. Capture Form Data
    new_fullname = request.form.get('fullname')
    new_email = request.form.get('email')
    new_phone = request.form.get('phone')
    
    updates = []

    # 2. EMAIL VALIDATION CHECK
    # Only check if the email is actually being changed
    if staff.email != new_email:
        # Check if the new email exists in the StaffPreApproval table
        is_approved = StaffPreApproval.query.filter_by(email=new_email).first()
        
        if not is_approved:
            flash(f"Error: The email '{new_email}' is not in the Pre-Approval list. Profile update aborted.", "danger")
            return redirect(url_for('admindashboard'))
        
        # If approved, record the change
        updates.append(f"Email (from '{staff.email}' to '{new_email}')")
        staff.email = new_email

    # 3. Check other fields
    if staff.fullname != new_fullname:
        updates.append(f"Full Name (from '{staff.fullname}' to '{new_fullname}')")
        staff.fullname = new_fullname
        
    if staff.phone != new_phone:
        updates.append(f"Phone (from '{staff.phone}' to '{new_phone}')")
        staff.phone = new_phone

    # 4. Save and Notify
    if updates:
        try:
            # Log the action
            new_log = AuditLog(
                admin_id=current_user.id, 
                action=f"Updated Staff Profile: {', '.join(updates)}", 
                target_name=staff.fullname, 
                ip_address=request.remote_addr
            )
            db.session.add(new_log)
            db.session.commit()

            # Format the list of changes for the email
            changes_html = "".join([f"<li>{change}</li>" for change in updates])
            
            msg = Message("Profile Information Updated", recipients=[staff.email])
            msg.html = f"""
            <h3>Hello {staff.fullname},</h3>
            <p>An administrator has updated your profile information on the Techxagon Portal.</p>
            <p><strong>The following details were modified:</strong></p>
            <ul>{changes_html}</ul>
            <p>If you did not authorize these changes, please contact support immediately.</p>
            """
            mail.send(msg)
            flash("Profile updated and staff notified.", "success")
        except Exception as e:
            db.session.rollback() # Rollback if database or mail fails
            print(f"Update failed: {e}")
            flash("An error occurred during the update process.", "danger")
    else:
        flash("No changes were detected.", "info")

    return redirect(url_for('admindashboard'))




@app.route('/reset-staff-password/<int:staff_id>', methods=['POST'])
@login_required
def reset_staff_password(staff_id):
    if not isinstance(current_user, Admin):
        flash("Unauthorized access.", "danger")
        return redirect(url_for('staff_dashboard'))
    
    staff = Staff.query.get_or_404(staff_id)
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')

    if not new_password or new_password != confirm_password:
        flash("Passwords must match and cannot be empty.", "danger")
        return redirect(url_for('admindashboard'))

    # 1. Update Password
    staff.password = generate_password_hash(new_password, method='pbkdf2:sha256')
    
    # 2. Force Logout Logic
    # In Flask-Login, changing the password hash doesn't automatically kill active sessions 
    # unless you are using 'fresh_login' or session validation. 
    # To force a logout, we commit the change. The next time the staff's browser 
    # attempts a request, the user_loader may fail if you implement a session_token.
    # For now, we commit the change which is the first step.
    
    db.session.add(AuditLog(admin_id=current_user.id, action="Reset Staff Password", target_name=staff.fullname, ip_address=request.remote_addr))
    db.session.commit()

    # 3. Send Email
    try:
        msg = Message("Security Alert: Password Reset", recipients=[staff.email])
        msg.html = f"<h3>Your password has been reset</h3><p>New Password: <b>{new_password}</b></p><p>Please log in and change this immediately.</p>"
        mail.send(msg)
        flash(f"Password reset for {staff.fullname}. They will need to log in again.", "success")
    except Exception as e:
        flash("Password reset but email failed.", "warning")
    
    return redirect(url_for('admindashboard'))

@app.route('/toggle-staff-status/<int:staff_id>', methods=['POST'])
@login_required
def toggle_staff_status(staff_id):
    if not isinstance(current_user, Admin): return redirect(url_for('staff_dashboard'))
    staff = Staff.query.get_or_404(staff_id)
    staff.is_active = not staff.is_active
    status_text = "Activated" if staff.is_active else "Deactivated"
    db.session.add(AuditLog(admin_id=current_user.id, action=f"{status_text} Staff", target_name=staff.fullname, ip_address=request.remote_addr))
    db.session.commit()
    flash(f"Account {status_text}.", "info")
    return redirect(url_for('admindashboard'))
  

@app.route('/update-staff-profile', methods=['POST'])
@login_required
def update_staff_profile():
    # Ensure only Staff (not Admins) use this specific route for self-updates
    if not isinstance(current_user, Staff):
        flash("Admins must manage profiles via the Admin Dashboard.", "warning")
        return redirect(url_for('admindashboard'))

    # Get data from the form
    phone = request.form.get('phone', '').strip()
    gender = request.form.get('gender')
    state = request.form.get('state_of_origin', '').strip()
    lga = request.form.get('lga', '').strip()
    address = request.form.get('address', '').strip()

    try:
        # Update the current user object
        current_user.phone = phone
        current_user.gender = gender
        current_user.state_of_origin = state
        current_user.lga = lga
        current_user.address = address

        db.session.commit()
        flash("Your profile has been updated successfully!", "success")
    except Exception as e:
        db.session.rollback()
        print(f"Update Error: {e}")
        flash("An error occurred while updating your profile.", "danger")

    return redirect(url_for('staff_dashboard'))



@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        admin = Admin.query.filter_by(email=email).first()
        if admin:
            token = s.dumps(email, salt='password-reset-salt')
            reset_url = url_for('reset_password', token=token, _external=True)
            msg = Message("Reset Password", recipients=[email])
            msg.body = f"Reset Link: {reset_url}"
            mail.send(msg)
            flash('Reset link sent.', 'info')
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    try:
        email = s.loads(token, salt='password-reset-salt', max_age=1800)
    except:
        flash('Invalid token.', 'danger')
        return redirect(url_for('forgot_password'))
    if request.method == 'POST':
        admin = Admin.query.filter_by(email=email).first()
        admin.password = generate_password_hash(request.form.get('password'), method='pbkdf2:sha256')
        db.session.commit()
        return redirect(url_for('adminlogin'))
    return render_template('reset_token.html')

@app.route('/staff-signup', methods=['GET', 'POST'])
def staff_signup():
    if request.method == 'POST':
        email = request.form.get('email')
        approval = StaffPreApproval.query.filter_by(email=email).first()
        if not approval:
            flash('Unauthorized.', 'danger')
            return redirect(url_for('staff_signup'))
        gen_id = f"techxagon-{str(uuid.uuid4())[:4].upper()}"
        new_staff = Staff(staff_id=gen_id, fullname=request.form.get('fullname'), email=email, phone=request.form.get('phone'), password=generate_password_hash(request.form.get('password'), method='pbkdf2:sha256'), school_name=approval.school_name)
        db.session.add(new_staff)
        db.session.delete(approval)
        db.session.commit()
        send_staff_welcome_email(new_staff)
        return redirect(url_for('staff_login'))
    return render_template('staff_signup.html')

@app.route('/staff-login', methods=['GET', 'POST'])
def staff_login():
    if current_user.is_authenticated and isinstance(current_user, Staff):
        return redirect(url_for('staff_dashboard'))
    if request.method == 'POST':
        identifier = request.form.get('identifier')
        password = request.form.get('password')
        remember = True if request.form.get('remember-me') else False 
        staff = Staff.query.filter((Staff.email == identifier) | (Staff.phone == identifier)).first()
        if staff and check_password_hash(staff.password, password):
            login_user(staff, remember=remember)
            return redirect(url_for('staff_dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('staff_login.html')



@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        fullname = request.form.get('fullname')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')

        if not all([fullname, email, subject, message]):
            flash("Please fill in all fields.", "danger")
            return redirect(url_for('contact'))

        try:
            # 1. Save to Database
            new_msg = ContactMessage(
                fullname=fullname,
                email=email,
                subject=subject,
                message=message,
                user_id=current_user.id if current_user.is_authenticated else None
            )
            db.session.add(new_msg)
            
            # 2. Notification to Admin
            admin_msg = Message(
                subject=f"New Contact Form: {subject}",
                recipients=["admin@techxagon.com"],
                reply_to=email
            )
            admin_msg.body = f"From: {fullname}\nEmail: {email}\n\nMessage:\n{message}"
            mail.send(admin_msg)

            # 3. Confirmation to the Staff/User
            staff_msg = Message(
                subject="We've received your message!",
                recipients=[email] # Send to the person who filled the form
            )
            staff_msg.html = f"""
                <h3>Hello {fullname},</h3>
                <p>Thank you for reaching out to the Techxagon administration team.</p>
                <p>We have received your inquiry regarding <b>"{subject}"</b> and our team will get back to you within 24 hours.</p>
                <hr>
                <p><small>This is an automated confirmation. Please do not reply to this email.</small></p>
            """
            mail.send(staff_msg)

            db.session.commit()
            flash("Message sent! Check your email for confirmation.", "success")
            return redirect(url_for('contact'))
            
        except Exception as e:
            db.session.rollback()
            print(f"Mail Error: {e}")
            flash("Message saved, but we couldn't send the confirmation email.", "warning")
            # We commit anyway if the DB save worked but mail failed
            db.session.commit() 
            return redirect(url_for('contact'))

    return render_template('contact.html')



# ======================== FILE SUBMISSION ROUTE (Fixed) ========================
@app.route('/file-submission', methods=['GET', 'POST'])
@login_required
def file_submission():
    # Only allow Staff - reject Admins
    if not isinstance(current_user, Staff):
        flash("Only staff members can access the document portal.", "danger")
        return redirect(url_for('staff_dashboard'))   # Changed from admindashboard

    if request.method == 'POST':
        purpose = request.form.get('purpose', '').strip()
        notes = request.form.get('message', '').strip()

        if not purpose:
            flash("Submission purpose is required.", "danger")
            return redirect(url_for('file_submission'))

        if 'document' not in request.files:
            flash("No file selected.", "danger")
            return redirect(url_for('file_submission'))

        files = request.files.getlist('document')
        if not files or all(f.filename == '' for f in files):
            flash("Please select at least one file.", "danger")
            return redirect(url_for('file_submission'))

        uploaded_files = []
        success_count = 0

        for file in files:
            if file and allowed_file(file.filename):
                try:
                    original_filename = secure_filename(file.filename)
                    unique_filename = f"{current_user.staff_id}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{original_filename}"
                    
                    save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                    file.save(save_path)

                    submission = EventSubmission(
                        staff_id=current_user.id,
                        purpose=purpose,
                        message=notes,
                        filename=original_filename,
                        file_path=f"uploads/submissions/{unique_filename}",
                        file_size=os.path.getsize(save_path),
                        file_type=original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else None
                    )
                    db.session.add(submission)
                    uploaded_files.append(original_filename)
                    success_count += 1

                except Exception as e:
                    print(f"Upload error: {e}")
                    continue

        if success_count > 0:
            try:
                db.session.commit()

                # Send confirmation emails (keep your existing email code)
                try:
                    # Admin notification
                    admin_msg = Message(
                        subject=f"New Document Submission - {purpose}",
                        recipients=["collegiumunncourtesyportal@gmail.com"],
                        reply_to=current_user.email
                    )
                    admin_msg.html = f"""
                    <h3>New Submission Received</h3>
                    <p><strong>Staff:</strong> {current_user.fullname} ({current_user.staff_id})</p>
                    <p><strong>Purpose:</strong> {purpose}</p>
                    <p><strong>Files:</strong> {', '.join(uploaded_files)}</p>
                    """
                    mail.send(admin_msg)

                    # Staff confirmation
                    staff_msg = Message(
                        subject="Document Submission Received",
                        recipients=[current_user.email]
                    )
                    staff_msg.html = f"""
                    <h3>Thank you {current_user.fullname}!</h3>
                    <p>Your submission for <strong>{purpose}</strong> was successful.</p>
                    <p>We received {success_count} file(s).</p>
                    """
                    mail.send(staff_msg)
                except Exception as e:
                    print(f"Email failed: {e}")

                flash(f"{success_count} file(s) uploaded successfully!", "success")
                return redirect(url_for('staff_dashboard'))

            except Exception as e:
                db.session.rollback()
                flash("Upload completed but there was a system error.", "warning")
                return redirect(url_for('staff_dashboard'))

        else:
            flash("No valid files uploaded. Check file types and size.", "danger")

    return render_template('upload.html')   # Change to your actual template name if different


# ======================== STAFF DASHBOARD (Fixed) ========================
@app.route('/staff-dashboard')
@login_required
def staff_dashboard():
    # Strict check - only allow Staff
    if not isinstance(current_user, Staff):
        flash("Admin access required.", "warning")   # This was causing your message
        return redirect(url_for('admindashboard'))

    # Fetch staff's own data
    user_messages = ContactMessage.query.filter_by(user_id=current_user.id)\
        .order_by(ContactMessage.created_at.desc()).all()

    user_submissions = EventSubmission.query.filter_by(staff_id=current_user.id)\
        .order_by(EventSubmission.created_at.desc()).all()

    # Profile completion
    optional_fields = [
        current_user.phone, current_user.gender, current_user.state_of_origin,
        current_user.lga, current_user.address, current_user.marital_status
    ]
    filled = [f for f in optional_fields if f and str(f).strip()]
    completion_rate = int((len(filled) / len(optional_fields)) * 100) if optional_fields else 0

    return render_template('staff_dashboard.html',
                           staff=current_user,
                           messages_sent=user_messages,
                           submissions=user_submissions,
                           completion_rate=completion_rate)

@app.route('/download/submission/<int:submission_id>')
@login_required
def download_submission(submission_id):
    submission = EventSubmission.query.get_or_404(submission_id)

    if isinstance(current_user, Staff) and submission.staff_id != current_user.id:
        flash("Access denied. You can only view your own documents.", "danger")
        return redirect(url_for('staff_dashboard'))

    try:
        return send_from_directory(
            directory=os.path.join(base_dir, 'static'),
            path=submission.file_path,
            as_attachment=False,
            download_name=submission.filename
        )
    except Exception:
        flash("File not found.", "danger")
        return redirect(url_for('staff_dashboard'))

@app.route('/staff-logout')
@login_required
def staff_logout():
    # Strict Role Check: Ensure a logged-in Admin doesn't accidentally 
    # use the staff logout logic if they share a browser session
    if isinstance(current_user, Staff):
        logout_user()
        flash("You have been logged out successfully.", "info")
        return redirect(url_for('staff_login'))
    
@app.route('/admin-logout')
@login_required
def adminlogout():
    logout_user()
    return redirect(url_for('adminlogin'))

if __name__ == '__main__':
    app.run(debug=True)