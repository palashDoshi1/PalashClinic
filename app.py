from flask import Flask, render_template, request, redirect, url_for, make_response, flash
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer  # Import Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Image, Paragraph
from io import BytesIO
from flask_mail import Mail, Message
import sqlite3
import hashlib
import datetime

app = Flask(__name__)

# Dummy database
employees = {'palashclinicemployee': {'password': 'employee1234', 'security_code': '9876'}}

app.config['SECRET_KEY'] = 'hiwhoareyou'
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'palashdoshi103@gmail.com'
app.config['MAIL_PASSWORD'] = 'rkuw bmra agtn pryt'

mail = Mail(app)

# Define the admin credentials
ADMIN_USERNAME = 'palashclinicadmin'
ADMIN_PASSWORD = 'palash2015'
SECURITY_CODE = '2015'

DATABASE = 'patients.db'


def create_table():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS patients (
                            id INTEGER PRIMARY KEY,
                            username TEXT NOT NULL,
                            email TEXT NOT NULL UNIQUE,
                            password TEXT NOT NULL
                        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS employees
                         (id INTEGER PRIMARY KEY AUTOINCREMENT,
                         name TEXT, 
                         salary REAL, 
                         email TEXT, 
                         phone TEXT, 
                         absent_days INTEGER)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS bookings (
                                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                                   name TEXT NOT NULL,
                                   email TEXT NOT NULL,
                                   phone TEXT NOT NULL,
                                   date TEXT NOT NULL,
                                   time TEXT NOT NULL,
                                   booking_type TEXT NOT NULL
                               )''')
    conn.commit()
    conn.close()


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


@app.route('/')
def home():
    return render_template('home_page.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if len(password) < 8:
            return "Password should be at least 8 characters long."
        if password != confirm_password:
            return "Passwords do not match."

        hashed_password = hash_password(password)

        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            # Execute INSERT query
            cursor.execute('''INSERT INTO patients (username, email, password) VALUES (?, ?, ?)''',
                           (username, email, hashed_password))

        send_email(email, username)

        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username == 'palashclinicadmin' and password == 'palash2015':
            return redirect(url_for('admin_login'))
        elif username == 'palashclinicemployee' and password == 'employee1234':
            return redirect(url_for('employee_login'))
        else:
            conn = sqlite3.connect(DATABASE)
            cursor = conn.cursor()
            cursor.execute('''SELECT * FROM patients WHERE username = ? AND password = ?''',
                           (username, hash_password(password)))
            patient = cursor.fetchone()
            conn.close()

            if patient:
                return redirect(url_for('home'))
            else:
                return "Invalid username or password."

    return render_template('login.html')


@app.route('/booking', methods=['GET', 'POST'])
def booking():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        date = request.form['date']
        time = request.form['time']
        booking_type = request.form['bookingType']

        # Send confirmation email
        send_confirmation_email(name, email, phone, date, time, booking_type)

        # Store booking details in the database
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO bookings (name, email, phone, date, time, booking_type) VALUES (?, ?, ?, ?, ?, ?)",
                       (name, email, phone, date, time, booking_type))
        conn.commit()
        conn.close()

        return redirect(url_for('home'))

    return render_template('booking.html')


@app.route('/adminlogin')
def admin_login():
    return render_template('adminlogin.html')


@app.route('/authenticate', methods=['POST'])
def authenticate():
    username = request.form['username']
    password = request.form['password']
    security_code = request.form['security_code']

    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD and security_code == SECURITY_CODE:
        return redirect(url_for('admindashboard'))
    else:
        flash('Invalid credentials!')
        return redirect(url_for('login'))


@app.route('/admindashboard')
def admindashboard():
    return render_template('admindashboard.html')


@app.route('/employee_details')
def employee_details():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM employees")
    employees = cursor.fetchall()
    conn.close()
    return render_template('employeedetails.html', employees=employees)


@app.route('/add_employee', methods=['POST'])
def add_employee():
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    salary = float(request.form['salary'])
    absent_days = int(request.form['absent_days'])

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("INSERT INTO employees (name, salary, email, phone, absent_days) VALUES (?, ?, ?, ?, ?)",
                   (name, salary, email, phone, absent_days))
    conn.commit()
    conn.close()

    return redirect(url_for('employee_details'))


@app.route('/modify_employee/<int:employee_id>', methods=['POST'])
def modify_employee(employee_id):
    name = request.form['name']
    email = request.form['email']
    phone = request.form['phone']
    salary = float(request.form['salary'])
    absent_days = int(request.form['absent_days'])

    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("UPDATE employees SET name=?, salary=?, email=?, phone=?, absent_days=? WHERE id=?",
                   (name, salary, email, phone, absent_days, employee_id))
    conn.commit()
    conn.close()

    return redirect(url_for('employee_details'))


@app.route('/delete_employee/<int:employee_id>', methods=['POST'])
def delete_employee(employee_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM employees WHERE id=?", (employee_id,))
    conn.commit()
    conn.close()

    return redirect(url_for('employee_details'))


@app.route('/calculate_salary/<int:employee_id>', methods=['POST'])
def calculate_salary(employee_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT salary, absent_days FROM employees WHERE id=?", (employee_id,))
    result = cursor.fetchone()
    if result:
        salary, absent_days = result
        final_salary = salary - (salary / 31 * absent_days)
        flash(f"Final Salary of Employee: {final_salary}")
        return redirect(url_for('employee_details'))
    else:
        flash('Employee not found')
        return redirect(url_for('employee_details'))


# Assuming your company logo is named 'company_logo.png' and is stored in the 'static' folder
COMPANY_LOGO_PATH = 'static/logo-removebg-preview.png'

@app.route('/generate_pdf')
def generate_pdf():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM employees")
    employees = cursor.fetchall()
    conn.close()

    # Create PDF
    pdf_buffer = BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
    elements = []

    # Add company logo to the document
    logo = Image(COMPANY_LOGO_PATH, width=1.2 * inch, height=1.2 * inch)  # Adjust width and height as needed
    elements.append(logo)

    company_name = Paragraph('<font size="16">PALASH CLINIC</font>',
                             getSampleStyleSheet()['Title'])  # Change the size as needed
    elements.append(company_name)

    title_style = ParagraphStyle(name='Title', fontSize=18, textColor=colors.black, alignment=1)
    normal_style = ParagraphStyle(name='Normal', fontSize=12, textColor=colors.black)

    # Add title and current date
    elements.append(Paragraph("Details of the Employees:", title_style))
    elements.append(Spacer(1, 24))  # Adding extra space below the heading
    elements.append(Paragraph(f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style))
    elements.append(Spacer(1, 12))  # Adding space below the date

    data = [["Name", "Salary", "Email", "Phone", "Absent Days"]]
    for employee in employees:
        name, email, phone, salary, absent_days = employee[1:]

        data.append([name, email, phone, salary, absent_days])

    # Create table
    table = Table(data)
    style = TableStyle([('BACKGROUND', (0, 0), (-1, 0), 'crimson'),
                        ('TEXTCOLOR', (0, 0), (-1, 0), 'white'),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), 'white'),
                        ('GRID', (0, 0), (-1, -1), 1, 'black')])
    table.setStyle(style)
    elements.append(table)

    # Build PDF
    doc.build(elements)

    # Reset buffer pointer to beginning
    pdf_buffer.seek(0)

    response = make_response(pdf_buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=Employee_Details.pdf'

    return response


@app.route('/employeelogin', methods=['GET', 'POST'])
def employee_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        security_code = request.form['security_code']

        if username in employees and employees[username]['password'] == password and employees[username][
            'security_code'] == security_code:
            return redirect(url_for('employeedashboard'))
        else:
            flash('Invalid credentials!')
            return redirect(url_for('employeelogin'))
    else:
        return render_template('employeelogin.html')


@app.route('/employeedashboard')
def employeedashboard():
    current_time = datetime.datetime.now().strftime('%I:%M %p')
    current_date = datetime.datetime.now().strftime('%B %d, %Y')
    # Dummy patient count
    patient_count = 10
    return render_template('employeedashboard.html', time=current_time, date=current_date, patient_count=patient_count)


@app.route('/viewpatientbookings')
def view_patient_bookings():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM bookings")
    bookings = cursor.fetchall()
    conn.close()
    return render_template('viewpatientbookings.html', bookings=bookings)


@app.route('/handle_booking_action/<int:booking_id>', methods=['POST'])
def handle_booking_action(booking_id):
    action = request.form['action']
    if action == 'accept':
        # Logic to accept booking and send confirmation email
        # You need to implement this logic
        send_booking_confirmation_email(booking_id)
    elif action == 'reject':
        # Logic to reject booking and send rejection email
        # You need to implement this logic
        send_booking_rejection_email(booking_id)
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM bookings WHERE id=?", (booking_id,))
        conn.commit()
        conn.close()
    return redirect(url_for('view_patient_bookings'))


@app.route('/generate_patient_pdf')
def generate_patient_pdf():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM bookings")
    bookings = cursor.fetchall()
    conn.close()

    pdf_buffer = BytesIO()
    doc = SimpleDocTemplate(pdf_buffer, pagesize=letter)
    elements = []

    # Add company logo to the document
    logo = Image(COMPANY_LOGO_PATH, width=1.2 * inch, height=1.2 * inch)  # Adjust width and height as needed
    elements.append(logo)

    company_name = Paragraph('<font size="16">PALASH CLINIC</font>',
                             getSampleStyleSheet()['Title'])  # Change the size as needed
    elements.append(company_name)

    # Define custom styles
    title_style = ParagraphStyle(name='Title', fontSize=18, textColor=colors.black, alignment=1)
    normal_style = ParagraphStyle(name='Normal', fontSize=12, textColor=colors.black)

    # Add title and current date
    elements.append(Paragraph("Details of the Patient's Booking Appointments", title_style))
    elements.append(Spacer(1, 24))  # Adding extra space below the heading
    elements.append(Paragraph(f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", normal_style))
    elements.append(Spacer(1, 12))  # Adding space below the date

    # Add booking details table
    data = [['Name', 'Email', 'Phone', 'Date', 'Time', 'Booking Type']]
    for booking in bookings:
        data.append(list(booking[1:]))
    t = Table(data)
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.crimson),
                           ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                           ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                           ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                           ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                           ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                           ('GRID', (0, 0), (-1, -1), 1, colors.black)]))
    elements.append(t)

    doc.build(elements)

    pdf_buffer.seek(0)

    response = make_response(pdf_buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=patient_bookings.pdf'

    return response


@app.route('/get_patient_count')
def get_patient_count():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM bookings")
    patient_count = cursor.fetchone()[0]  # Fetch the count from the result
    conn.close()
    return str(patient_count)


@app.route('/procedure')
def procedure():
    return render_template('procedure.html')

@app.route('/gallery')
def gallery():
    return render_template('gallery.html')

def send_booking_confirmation_email(booking_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT name, email, date, time, booking_type FROM bookings WHERE id=?", (booking_id,))
    booking_details = cursor.fetchone()  # Fetch one row from the result
    conn.close()

    if booking_details:
        name, email, date, time, booking_type = booking_details  # Unpack values
        msg = Message('Appointment Confirmation from PALASH CLINIC',
                      sender='palashdoshi103@gmail.com',
                      recipients=[email])
        msg.body = f'''Dear {name},

Your appointment with PALASH CLINIC has been confirmed:

Date: {date}
Time: {time}
Booking Type: {booking_type}

Please be on time for your appointment. Thank you for choosing PALASH CLINIC.

Best Regards,
PALASH CLINIC & its team'''
        mail.send(msg)
    else:
        # Handle case where booking details are not found
        pass


def send_booking_rejection_email(booking_id):
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM bookings WHERE id=?", (booking_id,))
    booking = cursor.fetchone()
    conn.close()

    if booking:
        name, email = booking[1:3]
        msg = Message('Appointment Rejection', sender='palashdoshi103@gmail.com', recipients=[email])
        msg.body = f'''Dear {name},

                    We regret to inform you that your appointment has been rejected due to scheduling conflicts.

                    We apologize for any inconvenience caused.

                    Best regards,
                    PALASH CLINIC Team'''
        mail.send(msg)


def send_email(email, username):
    msg = Message('Account Created Successfully!', sender='palashdoshi103@gmail.com', recipients=[email])
    msg.body = f"""Your account for PALASH CLINIC has been created successfully!\n\n
                Your username: {username}\n
                Your email: {email}\n
                Explore the website PALASH CLINIC.\n
                For any concerns, please email us at palashclinic@gmail.com.\n
                Have a nice day and remember, the best foundation you can wear is glowing healthy skin.\n
                Thanks from PALASH CLINIC & its team."""
    mail.send(msg)


def send_confirmation_email(name, email, phone, date, time, booking_type):
    msg = Message('PALASH CLINIC - BOOKING APPOINTMENT',
                  sender='palashdoshi103@gmail.com',
                  recipients=[email])
    msg.body = f'''Your Booking Appointment Details:\n
    Name: {name}\n
    Phone Number: {phone}\n
    Date: {date}\n
    Time: {time}\n
    Booking Type: {booking_type}

    Explore the PALASH CLINIC website.

    Thank you!
    Kind regards,
    PALASH CLINIC & Its team!'''

    mail.send(msg)


if __name__ == '__main__':
    create_table()
    app.run(debug=True)
