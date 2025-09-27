document.addEventListener('DOMContentLoaded', function () {
    const checkButtons = document.querySelectorAll('.check-answer');

    checkButtons.forEach(button => {
        button.addEventListener('click', function () {
            const correctAnswer = this.getAttribute('data-correct');
            const questionId = this.getAttribute('data-question-id');
            const feedbackElement = document.getElementById(`feedback_${questionId}`);

            // Show feedback
            feedbackElement.style.display = 'block';
        });
    });
});