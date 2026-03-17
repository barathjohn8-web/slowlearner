# 🚀 DEPLOYMENT & SETUP GUIDE

## The Complete AI-Powered Slow Learner Detection System is Ready!

---

## ⚡ Quick Start (2 Minutes)

### **Option 1: Docker (Easiest)**

```bash
# Step 1: Clone/Navigate to project
cd slowlearner1

# Step 2: Configure environment
cp .env.example .env
# Edit .env and add GROQ_API_KEY (get free from https://console.groq.com)

# Step 3: Start system
docker-compose up

# Step 4: Open browser
# Home:    http://localhost:8000
# Student: http://localhost:8000/static/student.html
# Teacher: http://localhost:8000/static/teacher.html
# Parent:  http://localhost:8000/static/parent.html
# API:     http://localhost:8000/docs
```

---

##  📝 Detailed Setup (10 Minutes)

### **Option 2: Local Python Development**

#### **Step 1: Prerequisites**
```
✓ Python 3.11+
✓ pip package manager
✓ Git (optional)
```

#### **Step 2: Setup Virtual Environment**

**Windows:**
```powershell
# Create virtual environment
python -m venv .venv

# Activate it
.\.venv\Scripts\Activate.ps1

# If you get execution policy error:
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**Mac/Linux:**
```bash
# Create virtual environment
python3 -m venv .venv

# Activate it
source .venv/bin/activate
```

#### **Step 3: Install Dependencies**
```bash
pip install -r requirements.txt
```

#### **Step 4: Configure Environment**
```bash
# Copy template
cp .env.example .env

# Edit .env with your values:
# GROQ_API_KEY=your_api_key_here (required for LLM)
# TWILIO_ACCOUNT_SID=xxx (optional, for WhatsApp)
# TWILIO_AUTH_TOKEN=xxx (optional, for WhatsApp)
```

#### **Step 5: Get Groq API Key (Free)**
1. Visit https://console.groq.com/keys
2. Sign up (free account)
3. Create new API key
4. Copy to .env file as GROQ_API_KEY

#### **Step 6: Run Application**
```bash
uvicorn app.main:app --reload --port 8000

# Output:
# INFO:     Uvicorn running on http://127.0.0.1:8000
# INFO:     Application startup complete
```

#### **Step 7: Access Application**
- Home: http://127.0.0.1:8000
- API Docs: http://127.0.0.1:8000/docs
- Student: http://127.0.0.1:8000/static/student.html
- Teacher: http://127.0.0.1:8000/static/teacher.html
- Parent: http://127.0.0.1:8000/static/parent.html

---

## 📓 Demo Notebook (5 Minutes)

```bash
# Option 1: Jupyter Lab
jupyter lab

# Option 2: Jupyter Notebook
jupyter notebook

# Then open demo.ipynb and run cells
```

**Or run directly:**
```bash
# Make sure you're in the project directory
jupyter nbconvert --to notebook --execute demo.ipynb
```

---

## 🧪 Test the System

### **1. API Health Check**
```bash
curl http://localhost:8000/healthz

# Expected:
# {"status": "ok", "database": "connected"}
```

### **2. View API Documentation**
```
Open: http://localhost:8000/docs
```
Use Swagger UI to test all endpoints interactively

### **3. Test Student Flow**
1. Open http://localhost:8000/static/student.html
2. Enter name and topics (e.g., "variables, loops")
3. Click "Start Test"
4. Answer MCQ and writing questions
5. Click "Submit Answers"
6. View score and classification

### **4. Test Teacher Dashboard**
1. Open http://localhost:8000/static/teacher.html
2. View dashboard statistics
3. Click tabs to explore:
   - All Students
   - Slow Learners
   - Reports

### **5. Test Parent Dashboard**
1. Open http://localhost:8000/static/parent.html
2. Select a student from dropdown
3. View performance metrics
4. Check test reports
5. Try contacting teacher

---

## 🔌 API Testing Examples

### **Generate Test**
```bash
curl -X POST http://localhost:8000/api/start-test \
  -H "Content-Type: application/json" \
  -d '{
    "student_name": "John Doe",
    "topics": ["variables", "loops"],
    "difficulty_preference": "basic"
  }'
```

### **Submit Answers**
```bash
curl -X POST http://localhost:8000/api/submit-answers \
  -H "Content-Type: application/json" \
  -d '{
    "student_name": "John Doe",
    "mcq_questions": [...],
    "mcq_answers": ["A", "B"],
    "writing_prompts": ["Explain..."],
    "writing_answers": ["Variables are..."]
  }'
```

### **Get Teacher Dashboard**
```bash
curl http://localhost:8000/api/teacher/dashboard?teacher_name=Mr.Smith
```

### **Get Parent Dashboard**
```bash
curl http://localhost:8000/api/parent/dashboard/1
```

---

## 🐳 Docker Commands Reference

### **Build Image**
```bash
docker build -t slowlearner-app .
```

### **Run Container**
```bash
docker run -p 8000:8000 \
  -e GROQ_API_KEY=your_key \
  slowlearner-app
```

### **Docker Compose (Recommended)**
```bash
# Start all services
docker-compose up

# Start in background
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f

# Rebuild images
docker-compose build
```

---

## ❌ Troubleshooting

### **Issue: "Module not found"**
```bash
# Solution: Make sure virtual environment is activated
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Mac/Linux

# Reinstall requirements
pip install -r requirements.txt
```

### **Issue: "Port 8000 already in use"**
```bash
# Change port
uvicorn app.main:app --reload --port 8001

# Or kill existing process on port 8000
lsof -ti:8000 | xargs kill -9  # Mac/Linux
netstat -ano | findstr :8000  # Windows
```

### **Issue: "GROQ_API_KEY not found"**
```bash
# Make sure .env file exists in project root
cp .env.example .env

# Add your API key
# GROQ_API_KEY=gsk_your_actual_key_here

# System will use mock responses without real API key
```

### **Issue: "Database locked"**
```bash
# Delete old database and restart
rm dev.db
uvicorn app.main:app --reload --port 8000
```

### **Issue: "Connection refused"**
```bash
# Make sure server is running
# Check: http://localhost:8000/healthz

# If using Docker:
docker-compose ps  # Check if container is running
docker-compose logs  # Check logs
```

---

##  📊 What's Included

### ✅ Backend (Complete)
- FastAPI server with all routes
- 5 AI agents (Question, Evaluator, Detector, Report, WhatsApp)
- SQLAlchemy database models
- RAG system with vector store
- Groq LLM integration
- Twilio WhatsApp integration
- Full API documentation

### ✅ Frontend (Complete)
- Home page with portal selection
- Student test-taking interface
- Teacher dashboard with reports
- Parent performance tracking
- Responsive design (mobile-friendly)
- Real-time score display

### ✅ Database (Complete)
- SQLite for development (PostgreSQL-ready)
- 5 core tables with relationships
- Automatic schema creation
- CRUD operations

### ✅ Documentation (Complete)
- README.md (comprehensive guide)
- ARCHITECTURE.md (system design)
- API documentation (Swagger UI)
- Demo notebook (10 sections)
- Code comments throughout
- .env.example template

### ✅ Testing (Complete)
- Unit tests included
- Demo notebook with examples
- Swagger UI for API testing
- Docker setup for verification

---

## 🎯 Next Steps After Setup

### **1. Customize for Your Needs**
- Modify classification thresholds in `app/agents/detector.py`
- Add more questions to predefined MCQ bank
- Customize report template in `app/agents/report_generator.py`
- Update WhatsApp messages in `app/integrations/whatsapp_sender.py`

### **2. Add Your Content**
- Add teaching topics to database
- Import curriculum materials for RAG
- Configure student/teacher/parent accounts
- Setup WhatsApp integration (optional)

### **3. Deploy to Production**
- Configure PostgreSQL database
- Setup environment variables
- Configure Groq API key
- Setup Twilio credentials
- Deploy to AWS/GCP/Azure
- Configure domain and SSL

### **4. Monitor & Maintain**
- Check API health: `/healthz`
- View logs: `docker-compose logs`
- Monitor database: SQLite Studio or pgAdmin
- Update dependencies: `pip install --upgrade -r requirements.txt`

---

## 📞 Getting Help

### **API Documentation**
```
http://localhost:8000/docs
```
Try any API endpoint directly in Swagger UI

### **System Logs**
```bash
# Terminal logs
# Watch for errors and debug information

# Docker logs
docker-compose logs -f app
```

### **Database Inspection**
```bash
# For SQLite:
sqlite3 dev.db
.tables  # See all tables
SELECT * FROM students;  # View data
```

### **Code Comments**
All source files have detailed comments explaining functionality

---

## ✅ Verification Checklist

After setup, verify everything works:

- [ ] Can access home page (http://localhost:8000)
- [ ] Can view API docs (http://localhost:8000/docs)
- [ ] Can access student portal
- [ ] Can generate test
- [ ] Can submit answers
- [ ] Can view teacher dashboard
- [ ] Can view parent portal
- [ ] Database tables were created
- [ ] No error messages in logs
- [ ] Demo notebook runs successfully

---

## 🚀 Production Deployment Checklist

Before going live:

- [ ] Set production DATABASE_URL (PostgreSQL recommended)
- [ ] Configure Groq API key for production
- [ ] Setup Twilio production account
- [ ] Enable HTTPS/SSL
- [ ] Configure domain name
- [ ] Setup environment variables in deployment platform
- [ ] Run security audit
- [ ] Setup monitoring and logging
- [ ] Configure backups
- [ ] Test all three portals thoroughly
- [ ] Document deployment process
- [ ] Setup support system

---

## 📚 Additional Resources

- **Groq Documentation**: https://console.groq.com/docs
- **FastAPI Guide**: https://fastapi.tiangolo.com/
- **Docker Guide**: https://docs.docker.com/
- **SQLAlchemy ORM**: https://docs.sqlalchemy.org/
- **LangChain Docs**: https://python.langchain.com/

---

## 🎓 Educational Value

This system demonstrates:
1. **Full-stack development** (Frontend + Backend + Database)
2. **AI integration** (LLM + RAG + Embeddings)
3. **API design** (REST principles + Swagger)
4. **Database design** (ER modeling + ORM)
5. **Architecture patterns** (Multi-agent systems)
6. **DevOps** (Docker + Deployment)
7. **Software engineering** (Testing + Documentation)

---

**🎉 You're all set! 🎉**

**Start the system and begin assessing students!**

---

**Need help?**
- Check logs: `docker-compose logs -f`
- Review API docs: http://localhost:8000/docs
- Read ARCHITECTURE.md for system design
- Check demo.ipynb for code examples
