
def match_skills(resume_skills, job_skills):
    # Convert skills to lowercase sets for easier comparison
    resume_skill_set = {skill.lower() for skill in resume_skills}
    job_skill_set = {skill.lower() for skill in job_skills}

    # Find matching skills
    matching_skills = [
        skill for skill in resume_skills
        if skill.lower() in job_skill_set
    ]

    # Find missing skills
    missing_skills = [
        skill for skill in job_skills
        if skill.lower() not in resume_skill_set
    ]

    # Calculate match score
    if len(job_skills) == 0:
        match_score = 0
    else:
        match_score = (
            len(matching_skills) / len(job_skills)
        ) * 100

    return {
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "match_score": round(match_score, 2)
    }
