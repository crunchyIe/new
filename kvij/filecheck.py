from app import db, Document, Question
import app

with app.app_context():
    documents = Document.query.all()
    print("Documents:", documents)

    questions = Question.query.all()
    print("Questions:", questions)