
# AI-Based Online Examination Cheating Detection System

## 📌 Project Overview

The AI-Based Online Examination Cheating Detection System is a web-based application developed to conduct secure online examinations and identify suspicious student activities using Artificial Intelligence and Machine Learning techniques.

The system provides separate login facilities for students and faculty. Faculty members can create examinations, manage questions, monitor student performance, and view violation reports. Students can attend online examinations through the system.

It uses webcam monitoring, face detection, eye movement monitoring, object detection, browser activity monitoring, and audio monitoring to identify possible examination violations.

## 🎯 Objectives

- To conduct secure online examinations.
- To detect suspicious student activities during examinations.
- To monitor face presence and multiple faces.
- To identify prohibited objects such as mobile phones and laptops.
- To monitor browser tab switching and copy-paste activities.
- To calculate risk scores based on recorded violations.
- To generate student performance and violation reports.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| HTML | Web page structure |
| CSS | Web page styling |
| JavaScript | Frontend functionality |
| MySQL | Database management |
| OpenCV | Face detection and image processing |
| YOLO | Object detection |
| Scikit-learn | Machine learning and data mining |

## ⚙️ Main Modules

1. **User Authentication:** Separate login for students and faculty.
2. **Examination Management:** Create exams and manage questions.
3. **Face and Person Detection:** Detect face absence and multiple persons.
4. **Eye and Head Movement Monitoring:** Monitor suspicious eye and head movements.
5. **Object Detection:** Identify mobile phones, laptops, tablets, and smartwatches where supported.
6. **Browser and Keyboard Monitoring:** Detect tab switching and copy-paste activities.
7. **Audio Monitoring:** Monitor unusual audio activity.
8. **Violation Recording:** Store detected violations with timestamps and severity.
9. **Risk Assessment and Data Mining:** Analyse recorded activities using Decision Tree, Random Forest, and Logistic Regression.
10. **Faculty Dashboard:** View student performance, risk scores, and violation details.

## 🗄️ Database

The project uses MySQL to store:

- Student and faculty details
- Examination details
- Question bank
- Student answers
- Examination attempts
- Violation records
- Examination activity logs

## 🚀 Installation and Execution

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Open the Project Folder

```bash
cd AI_Online_Exam
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install Required Packages

```bash
pip install -r requirements.txt
```

### 6. Configure MySQL Database

- Start MySQL using XAMPP.
- Create a database named `online_exam`.
- Configure database credentials in `config.py`.
- Import the project database schema if required.

**Note:** Importing a schema that drops existing tables can delete existing records. Use a fresh database for initial setup.

### 7. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## 📊 Expected Output

- Student and faculty login pages.
- Online examination interface.
- Webcam-based monitoring.
- Suspicious activity detection and violation recording.
- Automatic risk assessment.
- Faculty performance dashboard and reports.

## 🔮 Future Enhancements

- Improve detection accuracy using advanced deep learning models.
- Enhance real-time suspicious activity monitoring.
- Improve audio-based activity analysis.
- Generate detailed examination analytics.
- Support larger numbers of students and examinations.

## 👩‍💻 Developed By

**JESINTHA A.**

B.Tech – Information Technology

K. Ramakrishnan College of Technology

## 📄 License

This project is developed for academic and educational purposes.
