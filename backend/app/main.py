from fastapi import FastAPI, UploadFile, File, Request, Form
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from pydantic import BaseModel
from typing import Literal
import shutil
from backend.app.job_search import search_matching_jobs
from backend.app.skill_extractor import extract_skills
from .resume import ResumeProfile
from .resume_parser import extract_resume_text
from .matching import match_skills


# Create application instance
app = FastAPI(
    title="AI JOB INTELLIGENCE",
    description="AI Job Matching Application",
    version="1.0.0"
)


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Configure directories
BASE_DIR = Path(__file__).resolve().parent.parent
# Configure directories
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to AI JOB INTELLIGENCE",
        "status": "running",
        "frontend": "React"
    }


# Health check
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "message": "Application is running smoothly."
    }


# Create resume profile
@app.post("/resume")
def create_resume(resume: ResumeProfile):
    return {
        "message": "Resume profile created successfully.",
        "resume": resume.model_dump()
    }


# Upload resume
@app.post("/upload-resume", response_class=JSONResponse)
async def upload_resume(resume: UploadFile = File(...)):
    allowed_extensions = [".pdf", ".docx"]

    filename = Path(resume.filename or "").name
    file_extension = Path(filename).suffix.lower()

    if file_extension not in allowed_extensions:
        return JSONResponse(
            status_code=400,
            content={
                "message": "Please upload a PDF or DOCX file."
            }
        )

    file_path = UPLOAD_DIR / filename

    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(resume.file, buffer)

        resume_text = extract_resume_text(file_path)
        extracted_skills = extract_skills(resume_text)

        print("RESUME UPLOADED:", filename)
        print("EXTRACTED SKILLS:", extracted_skills)

        return {
            "message": f"Resume uploaded successfully: {filename}",
            "resume_text": resume_text,
            "extracted_skills": extracted_skills
        }

    except Exception as error:
        print("RESUME UPLOAD ERROR:", error)

        return JSONResponse(
            status_code=500,
            content={
                "message": "An error occurred while processing the resume."
            }
        )


# Job matching request model
class JobMatchRequest(BaseModel):
    resume_skills: list[str]
    job_skills: list[str]


# Analyze job match
@app.post("/match-job")
async def match_job(job: JobMatchRequest):
    print("\n--- MATCH JOB ENDPOINT CALLED ---")

    print("Resume skills:", job.resume_skills)
    print("Job skills:", job.job_skills)

    try:
        results = match_skills(
            job.resume_skills,
            job.job_skills
        )

        print("Match results:", results)

        return results

    except Exception as error:
        print("MATCHING ERROR:", error)

        return JSONResponse(
            status_code=500,
            content={
                "message": "An error occurred during job matching."
            }
        )


@app.post("/analyze-job", response_class=JSONResponse)
async def analyze_job(
    job_description: str = Form(...)
):
    # Extract skills from the job description
    job_skills = extract_skills(job_description)

    return JSONResponse(
        content={
            "message": "Job description analyzed successfully!",
            "job_skills": job_skills
        }
    )
    
@app.post("/search-matching-jobs")
def get_matching_jobs(
    resume_skills: list[str] = Form(...),
    location: str = Form(""),
    remote: Literal["include", "only", "exclude"] = Form("include"),
):
    location = location.strip()

    if not location and remote != "only":
        return JSONResponse(
            status_code=400,
            content={"message": "Enter a location, or choose Remote only."},
        )

    try:
        jobs = search_matching_jobs(resume_skills, location, remote)

        return {
            "message": "Matching jobs retrieved successfully",
            "total_jobs": len(jobs),
            "jobs": jobs
        }

    except Exception as error:
        return {
            "message": str(error)
        }