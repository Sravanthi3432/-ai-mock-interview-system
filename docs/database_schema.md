# Database Schema & ER Diagram (MySQL)

## Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--|| user_profiles : "1:1 profile"
    users ||--o{ resumes : "1:N uploads"
    users ||--o{ interviews : "1:N sessions"
    resumes ||--o{ interviews : "0:N personalization"
    interviews ||--o{ interview_questions : "1:N questions"
    interview_questions ||--o| user_answers : "1:1 answer"
    users ||--o{ user_answers : "1:N answers"
    user_answers ||--o| evaluation_results : "1:1 evaluation"
    interviews ||--o| interview_reports : "1:1 report"

    users {
        int id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        boolean is_active
        datetime created_at
        datetime updated_at
    }
    user_profiles {
        int id PK
        int user_id FK,UK
        varchar target_role
        varchar experience_level
        text bio
        text primary_skills
        varchar linkedin_url
        varchar github_url
        datetime updated_at
    }
    resumes {
        int id PK
        int user_id FK
        varchar file_name
        varchar file_path
        varchar candidate_name
        json extracted_skills
        json education
        json projects
        json experience
        text raw_text
        datetime created_at
    }
    interviews {
        int id PK
        int user_id FK
        int resume_id FK
        varchar job_role
        varchar difficulty_level
        varchar interview_type
        int total_questions
        varchar status
        int duration_seconds
        datetime started_at
        datetime completed_at
        datetime created_at
    }
    interview_questions {
        int id PK
        int interview_id FK
        int question_order
        text question_text
        varchar topic
        varchar question_type
        text expected_answer
        json evaluation_criteria
        datetime created_at
    }
    user_answers {
        int id PK
        int question_id FK,UK
        int interview_id FK
        int user_id FK
        text answer_text
        int time_spent_seconds
        datetime submitted_at
        datetime updated_at
    }
    evaluation_results {
        int id PK
        int answer_id FK,UK
        float score
        text positive_feedback
        json missing_points
        text correct_explanation
        text improved_answer
        json rubric_breakdown
        datetime evaluated_at
    }
    interview_reports {
        int id PK
        int interview_id FK,UK
        int user_id FK
        int total_questions
        int answered_questions
        int correct_answers
        float average_score
        float performance_percentage
        json strong_topics
        json weak_topics
        json improvement_suggestions
        datetime generated_at
    }
```

## MySQL Reference DDL

SQLAlchemy automatically creates all 8 tables via `init_db()` on startup. For reference or manual provisioning:

```sql
CREATE DATABASE IF NOT EXISTS ai_mock_interview CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ai_mock_interview;

CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE user_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    target_role VARCHAR(100) NULL,
    experience_level VARCHAR(50) NULL,
    bio TEXT NULL,
    primary_skills TEXT NULL,
    linkedin_url VARCHAR(255) NULL,
    github_url VARCHAR(255) NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_profile_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE resumes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    candidate_name VARCHAR(150) NULL,
    extracted_skills JSON NOT NULL,
    education JSON NOT NULL,
    projects JSON NOT NULL,
    experience JSON NOT NULL,
    raw_text LONGTEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_resume_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE interviews (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    resume_id INT NULL,
    job_role VARCHAR(100) NOT NULL,
    difficulty_level VARCHAR(50) NOT NULL,
    interview_type VARCHAR(50) NOT NULL,
    total_questions INT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'in_progress',
    duration_seconds INT NOT NULL DEFAULT 0,
    started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_interview_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_interview_resume FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE SET NULL
);

CREATE TABLE interview_questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    interview_id INT NOT NULL,
    question_order INT NOT NULL,
    question_text TEXT NOT NULL,
    topic VARCHAR(120) NOT NULL,
    question_type VARCHAR(50) NOT NULL,
    expected_answer TEXT NOT NULL,
    evaluation_criteria JSON NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_question_interview FOREIGN KEY (interview_id) REFERENCES interviews(id) ON DELETE CASCADE
);

CREATE TABLE user_answers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    question_id INT NOT NULL UNIQUE,
    interview_id INT NOT NULL,
    user_id INT NOT NULL,
    answer_text TEXT NOT NULL,
    time_spent_seconds INT NOT NULL DEFAULT 0,
    submitted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_answer_question FOREIGN KEY (question_id) REFERENCES interview_questions(id) ON DELETE CASCADE,
    CONSTRAINT fk_answer_interview FOREIGN KEY (interview_id) REFERENCES interviews(id) ON DELETE CASCADE,
    CONSTRAINT fk_answer_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE evaluation_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    answer_id INT NOT NULL UNIQUE,
    score FLOAT NOT NULL,
    positive_feedback TEXT NOT NULL,
    missing_points JSON NOT NULL,
    correct_explanation TEXT NOT NULL,
    improved_answer TEXT NOT NULL,
    rubric_breakdown JSON NOT NULL,
    evaluated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_eval_answer FOREIGN KEY (answer_id) REFERENCES user_answers(id) ON DELETE CASCADE
);

CREATE TABLE interview_reports (
    id INT AUTO_INCREMENT PRIMARY KEY,
    interview_id INT NOT NULL UNIQUE,
    user_id INT NOT NULL,
    total_questions INT NOT NULL,
    answered_questions INT NOT NULL,
    correct_answers INT NOT NULL,
    average_score FLOAT NOT NULL,
    performance_percentage FLOAT NOT NULL,
    strong_topics JSON NOT NULL,
    weak_topics JSON NOT NULL,
    improvement_suggestions JSON NOT NULL,
    generated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_report_interview FOREIGN KEY (interview_id) REFERENCES interviews(id) ON DELETE CASCADE,
    CONSTRAINT fk_report_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```
