# List of skills the application can identify
SKILLS_DATABASE = [
    "Python",
    "SQL",
    "Java",
    "JavaScript",
    "C++",
    "C#",
    "FastAPI",
    "Flask",
    "Django",
    "HTML",
    "CSS",
    "React",
    "SAP",
    "Excel",
    "Power BI",
    "Tableau",
    "Machine Learning",
    "Data Analysis",
    "Data Science",
    "REST API",
    "Git",
    "GitHub",
    "Docker",
    "AWS",
    "Azure",
    "Linux",
    "Pandas",
    "NumPy",
    "Scikit-learn",
    "Hadoop",
    "MapReduce",
    "ETL",
    "Data Engineering"
]


def extract_skills(resume_text):
    # Store the skills found in the resume
    extracted_skills = []

    # Convert resume text to lowercase
    resume_text = resume_text.lower()

    # Check each skill against the resume text
    for skill in SKILLS_DATABASE:

        if skill.lower() in resume_text:
            extracted_skills.append(skill)

    # Return the extracted skills
    return extracted_skills

