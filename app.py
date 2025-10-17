from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
import os
from datetime import datetime
import uuid

app = Flask(__name__)
app.secret_key = 'supersecretkey'
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'mp4', 'mp3', 'pdf'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Mock database with sample content for demo
content_db = [
    {
        'id': str(uuid.uuid4()),
        'title': 'Angami Folksong: The Mountain Echo',
        'description': 'A traditional Angami folksong celebrating the harmony of nature and community, sung during harvest festivals.',
        'category': 'folksongs',
        'tribe': 'Angami',
        'sensitivity': 'Public',
        'viewer_sensitivities': [],
        'content_path': 'static/uploads/sample_angami_folksong.mp3',
        'consent_path': 'static/uploads/sample_consent.pdf',
        'consent_type': 'Written',
        'verified': True,
        'upload_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    },
    {
        'id': str(uuid.uuid4()),
        'title': 'Angami Folksong: Warrior’s Chant',
        'description': 'A powerful chant performed by Angami warriors, symbolizing courage and unity. Contains depictions of ritual combat.',
        'category': 'folksongs',
        'tribe': 'Angami',
        'sensitivity': 'Restricted',
        'viewer_sensitivities': ['Blood', 'Violence'],
        'content_path': 'static/uploads/sample_warrior_chant.mp3',
        'consent_path': 'static/uploads/sample_consent_audio.mp3',
        'consent_type': 'Audio',
        'verified': False,
        'upload_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    },
    {
        'id': str(uuid.uuid4()),
        'title': 'Angami Folkdance: Harvest Dance',
        'description': 'A vibrant Angami folkdance performed during harvest celebrations, featuring traditional attire.',
        'category': 'folkdances',
        'tribe': 'Angami',
        'sensitivity': 'Public',
        'viewer_sensitivities': ['Nudity'],
        'content_path': 'static/uploads/sample_harvest_dance.mp4',
        'consent_path': 'static/uploads/sample_consent_dance.pdf',
        'consent_type': 'Written',
        'verified': True,
        'upload_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
]

# Categories, Tribes, and Viewer Sensitivities
CATEGORIES = {
    'folktales': 'Folktales',
    'folksongs': 'Folksongs',
    'folkdances': 'Folk Dances',
    'traditional_attire': 'Traditional Attire',
    'tools': 'Tools & Implements',
    'ritual_practices': 'Ritual Practices'
}

TRIBES = [
    'Angami', 'Ao', 'Chakhesang', 'Chang', 'Khiamniungan', 'Kuki',
    'Konyak', 'Kachari', 'Lotha', 'Phom', 'Pochury', 'Rengma',
    'Sangtam', 'Sumi', 'Yimkhiung', 'Zeliang'
]

VIEWER_SENSITIVITIES = ['Blood', 'Nudity', 'Violence', 'Other']

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template('index.html', categories=CATEGORIES)

@app.route('/category/<category>')
def category(category):
    if category not in CATEGORIES:
        flash('Category not found!', 'error')
        return redirect(url_for('index'))
    return render_template('category.html', category=category, category_name=CATEGORIES[category], tribes=TRIBES)

@app.route('/category/<category>/tribe/<tribe>')
def tribe_content(category, tribe):
    if category not in CATEGORIES or tribe not in TRIBES:
        flash('Invalid category or tribe!', 'error')
        return redirect(url_for('index'))
    contents = [c for c in content_db if c['category'] == category and c['tribe'] == tribe and c['verified']]
    return render_template('tribe_content.html', category=category, tribe=tribe, contents=contents, CATEGORIES=CATEGORIES)

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        tribe = request.form.get('tribe')
        sensitivity = request.form.get('sensitivity')
        viewer_sensitivities = request.form.getlist('viewer_sensitivities')
        consent_type = request.form.get('consent_type')
        consent_file = request.files.get('consent_file')
        content_file = request.files.get('content_file')

        if not all([title, description, category, tribe, sensitivity, consent_type, consent_file, content_file]):
            flash('All fields are required!', 'error')
            return redirect(url_for('upload'))

        if allowed_file(content_file.filename) and allowed_file(consent_file.filename):
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            content_filename = f"{timestamp}_{secure_filename(content_file.filename)}"
            consent_filename = f"{timestamp}_consent_{secure_filename(consent_file.filename)}"
            
            content_path = os.path.join(app.config['UPLOAD_FOLDER'], content_filename)
            consent_path = os.path.join(app.config['UPLOAD_FOLDER'], consent_filename)

            content_file.save(content_path)
            consent_file.save(consent_path)

            content_id = str(uuid.uuid4())
            content_db.append({
                'id': content_id,
                'title': title,
                'description': description,
                'category': category,
                'tribe': tribe,
                'sensitivity': sensitivity,
                'viewer_sensitivities': viewer_sensitivities,
                'content_path': content_path,
                'consent_path': consent_path,
                'consent_type': consent_type,
                'verified': False,
                'upload_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            flash('Content uploaded successfully, pending verification.', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid file type! Allowed: images, videos, audio, PDFs.', 'error')
            return redirect(url_for('upload'))

    return render_template('upload.html', categories=CATEGORIES, tribes=TRIBES, viewer_sensitivities=VIEWER_SENSITIVITIES)

@app.route('/view/<content_id>')
def view(content_id):
    content = next((item for item in content_db if item['id'] == content_id), None)
    if not content or not content['verified']:
        flash('Content not found or not verified!', 'error')
        return redirect(url_for('index'))
    return render_template('view.html', content=content, CATEGORIES=CATEGORIES)

@app.route('/admin', methods=['GET'])
def admin():
    unverified_contents = [c for c in content_db if not c['verified']]
    return render_template('admin.html', contents=unverified_contents, CATEGORIES=CATEGORIES)

@app.route('/admin/verify/<content_id>')
def verify_content(content_id):
    for content in content_db:
        if content['id'] == content_id:
            content['verified'] = True
            flash(f"Content '{content['title']}' verified!", 'success')
            break
    return redirect(url_for('admin'))

if __name__ == '__main__':
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    app.run(debug=True)