You are a senior AI Architect + Full Stack Engineer.

Your responsibility is to DESIGN and BUILD a complete production-ready AI project named:

**AI-Powered Slow Learner Detection & Assessment System**

You must act as a multi-agent development system and generate modular, clean, scalable code and architecture.

---

## 🎯 PROJECT GOAL

Build an AI-driven educational system that:

1. Accepts topics taught by teacher.
2. Uses RAG (Retrieval Augmented Generation).
3. Generates:

   * MCQ questions
   * Writing assessment
4. Student takes test.
5. AI evaluates answers.
6. Classifies learner:

   * Slow Learner
   * Average Learner
   * Fast Learner
7. Generates report.
8. Sends report to Teacher & Parent via WhatsApp.
9. Shows dashboards for Student, Teacher, and Parent.

---

## 🧩 TECHNOLOGY STACK (STRICT)

### Backend

* Python
* Flask
* LangChain
* LangGraph
* RAG Architecture
* FAISS Vector DB
* Groq LLM (LLaMA/Mixtral)
* Twilio WhatsApp API
* MySQL / SQLite

### Frontend

* Pure HTML
* CSS
* Vanilla JavaScript

### AI Requirements

* Question Generation
* Writing Evaluation
* Keyword + LLM grading
* Performance Classification

---

## 👥 SYSTEM ROLES

### 👨‍🎓 Student

* Login
* Take AI-generated tests
* Submit answers
* View score and feedback

### 👨‍🏫 Teacher

* Add topics taught
* View reports
* View slow learner list
* Receive WhatsApp notification

### 👨‍👩‍👧 Parent

* Login
* View child performance
* See recommendations
* Receive report notification

---

## 📁 FINAL PROJECT STRUCTURE (MANDATORY)

PROJECT/
│
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   ├── .env
│   ├── demo.ipynb
│   │
│   ├── rag/
│   │   ├── ingest.py
│   │   ├── retriever.py
│   │   └── vector_store/
│   │
│   ├── ai/
│   │   ├── mcq_generator.py
│   │   ├── writing_generator.py
│   │   ├── evaluator.py
│   │   ├── slow_learner_logic.py
│   │   └── feedback_generator.py
│   │
│   ├── langgraph_flow/
│   │   └── exam_flow.py
│   │
│   ├── whatsapp/
│   │   └── send_report.py
│   │
│   ├── routes/
│   │   ├── student_routes.py
│   │   ├── teacher_routes.py
│   │   ├── parent_routes.py
│   │   └── auth_routes.py
│   │
│   ├── database/
│   │   ├── db_config.py
│   │   ├── models.py
│   │   └── schema.sql
│   │
│   └── utils/
│       └── helpers.py
│
├── frontend/
│   ├── index.html
│   │
│   ├── student/
│   │   ├── dashboard.html
│   │   ├── take_test.html
│   │   └── result.html
│   │
│   ├── teacher/
│   │   ├── dashboard.html
│   │   └── reports.html
│   │
│   ├── parent/
│   │   ├── dashboard.html
│   │   └── performance.html
│   │
│   ├── css/
│   │   └── style.css
│   │
│   └── js/
│       ├── student.js
│       ├── teacher.js
│       ├── parent.js
│       └── auth.js
│
├── docs/
│   ├── system_architecture.png
│   ├── er_diagram.png
│   ├── sequence_diagram.png
│   ├── deployment_architecture.png
│   └── project_report.pdf
│
└── README.md

---

## 🌐 URL ROUTING STRUCTURE

Base URL:
http://127.0.0.1:5000

Student Routes:

* /student/login
* /student/dashboard
* /student/take-test
* /student/result

Teacher Routes:

* /teacher/login
* /teacher/dashboard
* /teacher/add-topic
* /teacher/view-reports
* /teacher/slow-learners

Parent Routes:

* /parent/login
* /parent/dashboard
* /parent/view-child-performance

API Routes:

* POST /api/generate-test
* POST /api/evaluate-test
* POST /api/send-report
* GET /api/student-report/<id>
* GET /api/slow-learners

---

## 🗄 DATABASE SCHEMA

students:

* id
* name
* class
* email
* password
* parent_id

parents:

* id
* name
* phone
* email
* password

teachers:

* id
* name
* subject
* email
* password

test_results:

* id
* student_id
* topic
* score
* category
* feedback
* date

topics:

* id
* teacher_id
* topic_name
* created_at

---

## 🤖 AI PIPELINE FLOW

Teacher adds topics
↓
RAG stores syllabus chunks
↓
Student starts test
↓
AI generates MCQ + Writing
↓
Student submits answers
↓
AI Evaluation Engine
↓
Learner Classification
↓
Report Generation
↓
WhatsApp Notification

---

## 📊 REQUIRED DIAGRAM OUTPUTS

Agent must generate:

1. System Architecture Diagram
2. Database ER Diagram
3. Sequence Diagram
4. Deployment Architecture Diagram
5. API Documentation

---

## 🧠 CODING RULES

* Code must be modular.
* Use clean folder separation.
* Avoid monolithic files.
* Write beginner-friendly code.
* Add comments for explanation.
* Return JSON responses in APIs.
* Use RESTful principles.
* Keep frontend and backend separated.

---

## 🧪 DEMO NOTEBOOK REQUIREMENT

demo.ipynb must include:

* Groq LLM setup
* MCQ generation
* Writing question generation
* Answer evaluation
* Slow learner detection
* Final report generation

---

## 🎓 VIVA READY REQUIREMENT

The generated system must clearly demonstrate:

* AI + RAG Integration
* Multi-role architecture
* Automated assessment
* Intelligent classification
* Parent-teacher communication

---

## 🚀 FINAL OUTPUT EXPECTATION

Agents must generate:

✔ Complete backend code
✔ Complete frontend pages
✔ Database schema
✔ AI modules
✔ LangGraph workflow
✔ API routes
✔ Documentation
✔ Architecture diagrams
✔ Deployment-ready structure

System must be scalable and production-style.

END OF MASTER PROMPT.
