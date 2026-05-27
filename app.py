import os
import json
import random
import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from pymongo import MongoClient

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'super-secret-key-123')

MONGO_URI = os.environ.get('MONGO_URI', 'mongodb+srv://rasettivijaykumar_db_user:vijay12345@cluster0.umh0bgi.mongodb.net/smart_timetable?retryWrites=true&w=majority')
try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command('ping')
    db = client['smart_timetable']
except Exception as e:
    print(f"MongoDB connection error: {e}")
    print("Using fallback - please ensure MongoDB is accessible")
    db = None

users = db.users
departments = db.departments
classes_col = db.classes
faculty = db.faculty
subjects = db.subjects
timetable_config = db.timetable_config
generated_timetable = db.generated_timetable

DAYS_BY_COUNT = {
    '1': ['Monday'],
    '2': ['Monday', 'Tuesday'],
    '3': ['Monday', 'Tuesday', 'Wednesday'],
    '4': ['Monday', 'Tuesday', 'Wednesday', 'Thursday'],
    '5': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
    '6': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
}


def login_required(fn):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return fn(*args, **kwargs)

    wrapper.__name__ = fn.__name__
    return wrapper


def parse_time(value):
    try:
        return datetime.datetime.strptime(value.strip(), '%H:%M')
    except ValueError:
        return None


def overlaps(a_start, a_end, b_start, b_end):
    return not (a_end <= b_start or b_end <= a_start)


def validate_config(payload):
    errors = []
    try:
        config = payload
    except Exception:
        return ['Invalid payload format.']

    days = config.get('working_days', [])
    if not days or len(days) > 6 or len(days) < 1:
        errors.append('Please select between 1 and 6 working days.')

    periods = config.get('periods', [])
    if len(periods) < 1:
        errors.append('Please configure at least one period.')

    parsed_periods = []
    for idx, period in enumerate(periods, start=1):
        name = period.get('name', f'Period {idx}').strip()
        start = parse_time(period.get('start', ''))
        end = parse_time(period.get('end', ''))
        if not start or not end:
            errors.append(f'Invalid time for {name}.')
            continue
        if start >= end:
            errors.append(f'Start time must be before end time for {name}.')
        parsed_periods.append({'name': name, 'start': start, 'end': end})

    for i in range(len(parsed_periods)):
        for j in range(i + 1, len(parsed_periods)):
            if overlaps(parsed_periods[i]['start'], parsed_periods[i]['end'], parsed_periods[j]['start'], parsed_periods[j]['end']):
                errors.append(f'Period timings overlap: {parsed_periods[i]["name"]} and {parsed_periods[j]["name"]}.')

    lunch = config.get('lunch', {})
    if lunch.get('enabled'):
        lunch_start = parse_time(lunch.get('start', ''))
        lunch_end = parse_time(lunch.get('end', ''))
        if not lunch_start or not lunch_end:
            errors.append('Please enter valid lunch start and end times.')
        elif lunch_start >= lunch_end:
            errors.append('Lunch start must be before lunch end.')
        else:
            for period in parsed_periods:
                if overlaps(period['start'], period['end'], lunch_start, lunch_end):
                    errors.append('Lunch overlaps with period timings.')
                    break

    breaks = config.get('breaks', [])
    parsed_breaks = []
    for item in breaks:
        name = item.get('name', 'Break').strip()
        start = parse_time(item.get('start', ''))
        end = parse_time(item.get('end', ''))
        if not start or not end:
            errors.append(f'Invalid time for {name}.')
            continue
        if start >= end:
            errors.append(f'Start time must be before end time for {name}.')
        parsed_breaks.append({'name': name, 'start': start, 'end': end})

    for i in range(len(parsed_breaks)):
        for j in range(i + 1, len(parsed_breaks)):
            if overlaps(parsed_breaks[i]['start'], parsed_breaks[i]['end'], parsed_breaks[j]['start'], parsed_breaks[j]['end']):
                errors.append(f'Break timings overlap: {parsed_breaks[i]["name"]} and {parsed_breaks[j]["name"]}.')

    if lunch.get('enabled'):
        lunch_start = parse_time(lunch.get('start', ''))
        lunch_end = parse_time(lunch.get('end', ''))
        for brk in parsed_breaks:
            if overlaps(brk['start'], brk['end'], lunch_start, lunch_end):
                errors.append('Lunch overlaps with break timings.')

    for period in parsed_periods:
        for brk in parsed_breaks:
            if overlaps(period['start'], period['end'], brk['start'], brk['end']):
                errors.append(f'{brk["name"]} overlaps with {period["name"]}.')

    department = config.get('department', {}).get('name', '').strip()
    semester = config.get('department', {}).get('semester', '').strip()
    if not department:
        errors.append('Department name is required.')
    if not semester:
        errors.append('Semester or Academic Year is required.')

    classes = config.get('classes', [])
    if len(classes) < 1:
        errors.append('Please add at least one class/section.')

    class_names = set()
    for idx, c in enumerate(classes, start=1):
        name = c.get('name', '').strip()
        strength = c.get('strength')
        if not name:
            errors.append(f'Class name is required for Class {idx}.')
        if name in class_names:
            errors.append(f'Duplicate class name: {name}.')
        class_names.add(name)
        if not strength or not str(strength).isdigit() or int(strength) < 1:
            errors.append(f'Please enter a valid strength for {name}.')

    subjects_data = config.get('subjects', {})
    if any(name not in subjects_data or len(subjects_data[name]) < 1 for name in class_names):
        errors.append('Each class must have at least one subject.')

    for class_name, subject_list in subjects_data.items():
        for idx, subj in enumerate(subject_list, start=1):
            title = subj.get('name', '').strip()
            hours = subj.get('weekly_hours')
            if not title:
                errors.append(f'Subject name is required for {class_name} subject {idx}.')
            if not hours or not str(hours).isdigit() or int(hours) < 1:
                errors.append(f'Weekly hours are required and must be positive for {title or "subject"} in {class_name}.')
            if subj.get('type') == 'lab':
                f1 = subj.get('faculty1_name', '').strip()
                f1id = subj.get('faculty1_id', '').strip()
                f2 = subj.get('faculty2_name', '').strip()
                f2id = subj.get('faculty2_id', '').strip()
                cont = subj.get('continuous_duration')
                if not f1 or not f1id or not f2 or not f2id:
                    errors.append(f'Both lab teachers are required for lab {title} in {class_name}.')
                if not cont or not str(cont).isdigit() or int(cont) < 2:
                    errors.append(f'Continuous duration must be at least 2 for lab {title} in {class_name}.')

    return errors


def build_time_columns(periods, lunch, breaks):
    items = []
    for idx, period in enumerate(periods):
        start = parse_time(period['start'])
        end = parse_time(period['end'])
        items.append({
            'type': 'period',
            'name': period['name'],
            'start': start,
            'end': end,
            'label': f"{period['name']}\n{period['start']} - {period['end']}",
            'index': idx,
        })
    if lunch.get('enabled'):
        start = parse_time(lunch['start'])
        end = parse_time(lunch['end'])
        items.append({
            'type': 'lunch',
            'name': 'Lunch',
            'start': start,
            'end': end,
            'label': f"Lunch\n{lunch['start']} - {lunch['end']}",
            'index': None,
        })
    for brk in breaks:
        start = parse_time(brk['start'])
        end = parse_time(brk['end'])
        items.append({
            'type': 'break',
            'name': brk['name'],
            'start': start,
            'end': end,
            'label': f"{brk['name']}\n{brk['start']} - {brk['end']}",
            'index': None,
        })
    items.sort(key=lambda item: item['start'])
    return items


def generate_class_schedule(config):
    days = config['working_days']
    periods = config['periods']
    lunch = config['lunch']
    breaks = config.get('breaks', [])
    classes = config['classes']
    subjects_data = config['subjects']

    num_periods = len(periods)
    class_names = [c['name'] for c in classes]

    class_schedule = {name: {day: [None] * num_periods for day in days} for name in class_names}
    teacher_schedule = {}

    tasks = []
    for cls in classes:
        class_name = cls['name']
        for subj in subjects_data.get(class_name, []):
            title = subj['name'].strip()
            weekly_hours = int(subj['weekly_hours'])
            if subj['type'] == 'lab':
                duration = int(subj['continuous_duration'])
                count = int(subj.get('weekly_count') or max(1, weekly_hours // duration))
                teachers = [
                    {'name': subj['faculty1_name'].strip(), 'id': subj['faculty1_id'].strip()},
                    {'name': subj['faculty2_name'].strip(), 'id': subj['faculty2_id'].strip()},
                ]
                for _ in range(count):
                    tasks.append({
                        'class_name': class_name,
                        'subject': title,
                        'type': 'lab',
                        'duration': duration,
                        'teachers': teachers,
                        'label': f"{title} (Lab)",
                        'meta': subj,
                    })
            else:
                teacher = {'name': subj['faculty_name'].strip(), 'id': subj['faculty_id'].strip()}
                for _ in range(weekly_hours):
                    tasks.append({
                        'class_name': class_name,
                        'subject': title,
                        'type': 'theory',
                        'duration': 1,
                        'teachers': [teacher],
                        'label': title,
                        'meta': subj,
                    })

    tasks.sort(key=lambda item: (-item['duration'], item['class_name'], item['subject']))

    def is_available(cls_name, day, start_index, duration, teachers):
        for offset in range(duration):
            if class_schedule[cls_name][day][start_index + offset] is not None:
                return False
        for teacher in teachers:
            if teacher['id'] not in teacher_schedule:
                teacher_schedule[teacher['id']] = {d: [False] * num_periods for d in days}
            for offset in range(duration):
                if teacher_schedule[teacher['id']][day][start_index + offset]:
                    return False
        return True

    for task in tasks:
        assigned = False
        day_order = sorted(days, key=lambda d: sum(1 for x in class_schedule[task['class_name']][d] if x is not None))
        random.shuffle(day_order)
        for day in day_order:
            for start in range(0, num_periods - task['duration'] + 1):
                if not is_available(task['class_name'], day, start, task['duration'], task['teachers']):
                    continue
                if start > 0 and class_schedule[task['class_name']][day][start - 1] == task['label']:
                    continue
                if start + task['duration'] < num_periods and class_schedule[task['class_name']][day][start + task['duration']] == task['label']:
                    continue
                for offset in range(task['duration']):
                    class_schedule[task['class_name']][day][start + offset] = {
                        'subject': task['label'],
                        'teachers': [t['name'] for t in task['teachers']],
                        'teacher_ids': [t['id'] for t in task['teachers']],
                        'type': task['type'],
                    }
                    for teacher in task['teachers']:
                        teacher_schedule[teacher['id']][day][start + offset] = True
                assigned = True
                break
            if assigned:
                break
        if not assigned:
            raise ValueError(f"Unable to schedule {task['subject']} for {task['class_name']}. Please adjust periods, breaks, or weekly hours.")

    return class_schedule


def get_display_grid(schedule, config):
    days = config['working_days']
    periods = config['periods']
    lunch = config['lunch']
    breaks = config.get('breaks', [])

    display_columns = build_time_columns(periods, lunch, breaks)
    grid = {day: [] for day in days}
    for day in days:
        for column in display_columns:
            if column['type'] == 'period':
                cell = schedule[day][column['index']]
                if cell is None:
                    grid[day].append({'type': 'empty', 'label': 'Free', 'class': 'table-light'})
                else:
                    cell_label = f"{cell['subject']}<br><small>{', '.join(cell['teachers'])}</small>"
                    badge = 'table-primary' if cell['type'] == 'theory' else 'table-warning'
                    grid[day].append({'type': 'lesson', 'label': cell_label, 'class': badge})
            else:
                style = 'table-info' if column['type'] == 'lunch' else 'table-secondary'
                grid[day].append({'type': column['type'], 'label': column['name'], 'class': style})
    return display_columns, grid


@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user = users.find_one({'username': username})
        if user and check_password_hash(user['password'], password):
            session['user_id'] = str(user['_id'])
            session['username'] = user['username']
            session.permanent = True
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm = request.form.get('confirm_password', '').strip()
        if not username or not email or not password:
            flash('Please fill all required fields.', 'danger')
            return render_template('register.html')
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
        if users.find_one({'username': username}):
            flash('Username already exists.', 'danger')
            return render_template('register.html')
        users.insert_one({'username': username, 'email': email, 'password': generate_password_hash(password)})
        flash('Account created successfully. Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/dashboard', methods=['GET'])
@login_required
def dashboard():
    config = timetable_config.find_one({'user_id': session['user_id']}) or {}
    return render_template('dashboard.html', config=config)


@app.route('/generate', methods=['POST'])
@login_required
def generate():
    raw_payload = request.form.get('payload')
    if not raw_payload:
        flash('Unable to submit timetable configuration.', 'danger')
        return redirect(url_for('dashboard'))
    try:
        payload = json.loads(raw_payload)
    except json.JSONDecodeError:
        flash('Configuration data is corrupted. Please refresh the page and try again.', 'danger')
        return redirect(url_for('dashboard'))

    errors = validate_config(payload)
    if errors:
        for err in errors:
            flash(err, 'danger')
        return redirect(url_for('dashboard'))

    user_id = session['user_id']
    timetable_config.replace_one({'user_id': user_id}, {'user_id': user_id, 'config': payload}, upsert=True)

    # store department, class, faculty and subject collections for later querying
    departments.replace_one(
        {'user_id': user_id},
        {'user_id': user_id, 'department': payload['department'], 'working_days': payload['working_days']},
        upsert=True,
    )
    classes_col.delete_many({'user_id': user_id})
    if payload.get('classes'):
        classes_col.insert_many([
            {'user_id': user_id, 'name': cls['name'], 'strength': int(cls['strength'])}
            for cls in payload['classes']
        ])

    faculty.delete_many({'user_id': user_id})
    subjects.delete_many({'user_id': user_id})
    faculty_entries = {}
    subject_entries = []
    for class_name, class_subjects in payload.get('subjects', {}).items():
        for subj in class_subjects:
            if subj.get('type') == 'lab':
                faculty_entries[subj['faculty1_id']] = {
                    'user_id': user_id,
                    'faculty_id': subj['faculty1_id'],
                    'name': subj['faculty1_name'],
                }
                faculty_entries[subj['faculty2_id']] = {
                    'user_id': user_id,
                    'faculty_id': subj['faculty2_id'],
                    'name': subj['faculty2_name'],
                }
                subject_entries.append({
                    'user_id': user_id,
                    'class_name': class_name,
                    'name': subj['name'],
                    'type': 'lab',
                    'weekly_hours': int(subj['weekly_hours']),
                    'faculty1_id': subj['faculty1_id'],
                    'faculty1_name': subj['faculty1_name'],
                    'faculty2_id': subj['faculty2_id'],
                    'faculty2_name': subj['faculty2_name'],
                    'continuous_duration': int(subj['continuous_duration']) if subj.get('continuous_duration') else None,
                    'weekly_count': int(subj['weekly_count']) if subj.get('weekly_count') else None,
                })
            else:
                faculty_entries[subj['faculty_id']] = {
                    'user_id': user_id,
                    'faculty_id': subj['faculty_id'],
                    'name': subj['faculty_name'],
                }
                subject_entries.append({
                    'user_id': user_id,
                    'class_name': class_name,
                    'name': subj['name'],
                    'type': 'theory',
                    'weekly_hours': int(subj['weekly_hours']),
                    'faculty_id': subj['faculty_id'],
                    'faculty_name': subj['faculty_name'],
                })
    if faculty_entries:
        faculty.insert_many(list(faculty_entries.values()))
    if subject_entries:
        subjects.insert_many(subject_entries)

    try:
        schedule = generate_class_schedule(payload)
    except Exception as exc:
        flash(str(exc), 'danger')
        return redirect(url_for('dashboard'))

    generated_timetable.replace_one({'user_id': user_id}, {'user_id': user_id, 'timetable': schedule, 'config': payload}, upsert=True)
    flash('Timetable generated successfully.', 'success')
    return redirect(url_for('timetable'))


@app.route('/timetable')
@login_required
def timetable():
    record = generated_timetable.find_one({'user_id': session['user_id']})
    if not record:
        flash('No generated timetable found. Please complete setup and generate.', 'warning')
        return redirect(url_for('dashboard'))
    schedule = record['timetable']
    config = record['config']
    display_columns = build_time_columns(config['periods'], config['lunch'], config.get('breaks', []))
    class_grids = {}
    for class_name, class_schedule in schedule.items():
        _, grid = get_display_grid(class_schedule, config)
        class_grids[class_name] = grid
    return render_template('timetable.html', config=config, display_columns=display_columns, class_grids=class_grids)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=port, debug=debug, use_reloader=False)
