def grade_quiz_attempt(quiz, submitted_answers):
    """
    Evaluates submitted answers against quiz questions.
    Returns:
        total_score (int): Total points earned.
        passed (bool): Whether the student passed the quiz.
    """
    total_score = 0
    
    # Retrieve all questions for the quiz
    questions = {str(q.id): q for q in quiz.questions.all()}
    
    for submission in submitted_answers:
        question_id = str(submission.get('question'))
        user_answer = submission.get('answer')
        
        # If the question belongs to this quiz
        if question_id in questions:
            question = questions[question_id]
            correct_answer = question.correct_answer
            
            is_correct = False
            
            # Single-choice grading
            if question.type == 'single':
                if isinstance(user_answer, str) and isinstance(correct_answer, str):
                    if user_answer.strip().lower() == correct_answer.strip().lower():
                        is_correct = True
                        
            # Multiple-choice grading
            elif question.type == 'multiple':
                if isinstance(user_answer, list) and isinstance(correct_answer, list):
                    # Compare list contents ignoring order
                    user_set = {str(a).strip().lower() for a in user_answer}
                    correct_set = {str(c).strip().lower() for c in correct_answer}
                    if user_set == correct_set:
                        is_correct = True
            
            if is_correct:
                total_score += question.score
                
    # Check if total score is greater than or equal to passing score
    passed = total_score >= quiz.pass_score
    return total_score, passed
