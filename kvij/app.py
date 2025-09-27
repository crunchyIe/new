import os
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from models import Document, Question, db
from question_generator import extract_number_system_section, generate_numerical_questions, generate_questions
from text_processor import extract_text_from_pdf, extract_text_from_txt

# Initialize Flask app
app = Flask(__name__, template_folder='.')
app.secret_key = os.urandom(24)

# Configure database (SQLite for simplicity)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///assessment.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db.init_app(app)

# Upload folder configuration
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'txt'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    documents = Document.query.all()
    # Get recent documents with their scores
    recent_quizzes = []
    for doc in Document.query.order_by(Document.id.desc()).limit(3).all():
        questions = Question.query.filter_by(document_id=doc.id).all()
        total = len(questions)
        score = 0  # You can modify this based on actual quiz results
        recent_quizzes.append({
            'id': doc.id,
            'title': doc.title,
            'date': doc.created_at.strftime('%Y-%m-%d') if doc.created_at else 'N/A',
            'score': score
        })
    return render_template('index.html', documents=documents, recent_quizzes=recent_quizzes)

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            flash('No file part', 'danger')
            return redirect(url_for('index'))

        file = request.files['file']
        title = request.form.get('title', '')

        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(url_for('index'))

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            # Extract text based on file type
            if filename.endswith('.pdf'):
                text = extract_text_from_pdf(filepath)
            elif filename.endswith('.txt'):
                text = extract_text_from_txt(filepath)
            else:
                flash('Unsupported file type', 'danger')
                return redirect(url_for('index'))

            # Process document with ML model
            mcq_questions, subjective_questions = generate_questions(text)

            # Save document and questions to database
            document = Document(title=title, filename=filename, content=text, processed=True)
            db.session.add(document)
            db.session.commit()

            # Only generate numerical questions if the file is dld.txt
            numerical_questions = []
            if filename.lower() == 'dld.txt':
                number_system_content = extract_number_system_section(text)
                numerical_questions = generate_numerical_questions(number_system_content)

                # Save numerical questions to database
                for numerical in numerical_questions:
                    question = Question(
                        document_id=document.id,
                        question_text=numerical['question_text'],
                        question_type='numerical',
                        correct_answer=numerical['correct_answer']
                    )
                    db.session.add(question)
                db.session.commit()

            # Save MCQ questions
            for mcq in mcq_questions:
                question = Question(
                    document_id=document.id,
                    question_text=mcq['question'],
                    question_type='mcq',
                    options=','.join(mcq['options']),
                    correct_answer=mcq['correct_answer']
                )
                db.session.add(question)

            # Save subjective questions
            for subj in subjective_questions:
                question = Question(
                    document_id=document.id,
                    question_text=subj['question'],
                    question_type='subjective',
                    correct_answer=subj['answer']
                )
                db.session.add(question)

            db.session.commit()

            flash('File uploaded and processed successfully!', 'success')
            return redirect(url_for('practice', document_id=document.id))

        else:
            flash('Invalid file type. Please upload a PDF or TXT file.', 'danger')
            return redirect(url_for('index'))
    except Exception as e:
        db.session.rollback()  # Rollback transaction on error
        app.logger.error(f"Error processing file: {str(e)}")
        flash('An error occurred while processing the file.', 'danger')
        return redirect(url_for('index'))

@app.route('/practice/<int:document_id>')
def practice(document_id):
    try:
        document = Document.query.get_or_404(document_id)
        mcq_questions = Question.query.filter_by(
            document_id=document_id, 
            question_type='mcq'
        ).all()
        subjective_questions = Question.query.filter_by(
            document_id=document_id, 
            question_type='subjective'
        ).all()
        numerical_questions = Question.query.filter_by(
            document_id=document_id,
            question_type='numerical'
        ).all()

        return render_template(
            'practice.html',
            document=document,
            mcq_questions=mcq_questions,
            subjective_questions=subjective_questions,
            numerical_questions=numerical_questions
        )
    except Exception as e:
        app.logger.error(f"Error fetching practice data: {str(e)}")
        flash('An error occurred while fetching practice questions.', 'danger')
        return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()  # Create database tables if they don't exist
    app.run(host='0.0.0.0', port=5001, debug=True)