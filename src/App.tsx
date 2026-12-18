import { useState } from "react";
import "./App.css";

function App() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [message, setMessage] = useState<string>("");
  const [resumeText, setResumeText] = useState<string>("");
  const [skills, setSkills] = useState<string[]>([]);
  const [jobDescription, setJobDescription] = useState<string>("");
  const [jobSkills, setJobSkills] = useState<string[]>([]);
  const [matchScore, setMatchScore] = useState<number | null>(null);
  const [matchingSkills, setMatchingSkills] = useState<string[]>([]);
  const [missingSkills, setMissingSkills] = useState<string[]>([]);
  const [matchingJobs, setMatchingJobs] = useState<any[]>([]);
  const [location, setLocation] = useState<string>("Lexington, KY");
  const [remote, setRemote] = useState<string>("include");

  // Handle resume selection
  const handleFileChange = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const file = event.target.files?.[0];

    if (file) {
      setSelectedFile(file);
      setMessage("");
    }
  };

  // Upload resume
  const handleUpload = async () => {
    if (!selectedFile) {
      setMessage("Please select a resume first.");
      return;
    }

    const formData = new FormData();
    formData.append("resume", selectedFile);

    try {
      setMessage("Uploading resume...");

      const response = await fetch(
        "http://127.0.0.1:8000/upload-resume",
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || "Upload failed.");
      }

      setMessage(data.message);
      setResumeText(data.resume_text || "");
      setSkills(data.extracted_skills || []);

      // Reset previous job matching results
      setMatchScore(null);
      setMatchingSkills([]);
      setMissingSkills([]);
      setMatchingJobs([]);
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "An unexpected error occurred."
      );
    }
  };

  // Analyze job description
  const handleAnalyzeJob = async () => {
    if (!jobDescription.trim()) {
      setMessage("Please enter a job description.");
      return;
    }

    const formData = new FormData();
    formData.append("job_description", jobDescription);

    try {
      setMessage("Analyzing job description...");

      const response = await fetch(
        "http://127.0.0.1:8000/analyze-job",
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || "Job analysis failed.");
      }

      setJobSkills(data.job_skills || []);
      setMessage(data.message);
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "An unexpected error occurred."
      );
    }
  };

  // Match resume against job description
  const handleMatchJob = async () => {
    if (skills.length === 0) {
      setMessage("Please upload your resume first.");
      return;
    }

    if (jobSkills.length === 0) {
      setMessage("Please analyze a job description first.");
      return;
    }

    try {
      setMessage("Calculating job match...");

      const response = await fetch(
        "http://127.0.0.1:8000/match-job",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            resume_skills: skills,
            job_skills: jobSkills,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || "Job matching failed.");
      }

      setMatchScore(data.match_score);
      setMatchingSkills(data.matching_skills || []);
      setMissingSkills(data.missing_skills || []);

      setMessage("Job matching completed successfully!");
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "An unexpected error occurred."
      );
    }
  };

  // Search for matching jobs
  const handleSearchMatchingJobs = async () => {
    if (skills.length === 0) {
      setMessage("Please upload your resume first.");
      return;
    }

    if (!location.trim() && remote !== "only") {
      setMessage("Enter a location, or choose Remote only.");
      return;
    }

    try {
      setMessage("Searching for matching jobs...");
      setMatchingJobs([]);

      const formData = new FormData();

      skills.forEach((skill) => {
        formData.append("resume_skills", skill);
      });

      formData.append("location", location.trim());
      formData.append("remote", remote);

      const response = await fetch(
        "http://127.0.0.1:8000/search-matching-jobs",
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || "Job search failed.");
      }

      setMatchingJobs(data.jobs || []);

      setMessage(
        `Found ${data.total_jobs} matching jobs!`
      );
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "An unexpected error occurred."
      );
    }
  };

  return (
    <div className="dashboard">

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">AI</div>
          <h2>Job Intelligence</h2>
        </div>

        <nav>
          <div className="nav-item active">Dashboard</div>
          <div className="nav-item">Resume Analysis</div>
          <div className="nav-item">Job Matching</div>
          <div className="nav-item">Skill Insights</div>
        </nav>

        <div className="sidebar-footer">
          <p>AI Job Intelligence</p>
          <span>Version 1.0</span>
        </div>
      </aside>

      {/* Main Dashboard */}
      <main className="main-content">

        {/* Header */}
        <header className="top-header">
          <div>
            <h1>Dashboard</h1>
            <p>
              Analyze your resume and discover career opportunities.
            </p>
          </div>

          <div className="status-badge">
            <span className="status-dot"></span>
            System Online
          </div>
        </header>

        {/* Dashboard Statistics */}
        <section className="stats-grid">

          <div className="stat-card">
            <span className="stat-label">Resume Status</span>
            <h2>{selectedFile ? "Uploaded" : "Not Uploaded"}</h2>
            <p>Resume readiness</p>
          </div>

          <div className="stat-card">
            <span className="stat-label">Skills Identified</span>
            <h2>{skills.length}</h2>
            <p>Skills extracted from resume</p>
          </div>

          <div className="stat-card">
            <span className="stat-label">Job Descriptions</span>
            <h2>{jobDescription ? "1" : "0"}</h2>
            <p>Job postings analyzed</p>
          </div>

        </section>

        {/* Main Content */}
        <section className="content-grid">

          {/* Resume Analysis */}
          <div className="panel">

            <div className="panel-header">
              <h2>Resume Analysis</h2>
              <span className="panel-icon">📄</span>
            </div>

            <p>
              Upload your resume to extract skills and analyze your experience.
            </p>

            {/* Job Match Results */}
            <div className="match-results">
              <h2>Job Match Results</h2>

              {matchScore !== null ? (
                <>
                  <h1>{matchScore.toFixed(1)}% Match</h1>

                  <h3>Matching Skills</h3>

                  <ul>
                    {matchingSkills.map((skill) => (
                      <li key={skill}>{skill}</li>
                    ))}
                  </ul>

                  <h3>Missing Skills</h3>

                  <ul>
                    {missingSkills.map((skill) => (
                      <li key={skill}>{skill}</li>
                    ))}
                  </ul>
                </>
              ) : (
                <p>
                  Upload your resume and analyze a job to see your match score.
                </p>
              )}
            </div>

            <input
              type="file"
              accept=".pdf,.docx"
              onChange={handleFileChange}
            />

            {selectedFile && (
              <div className="selected-file">
                {selectedFile.name}
              </div>
            )}

            <button onClick={handleUpload}>
              Upload Resume
            </button>

            {message && (
              <div className="message">
                {message}
              </div>
            )}

          </div>

          {/* Job Description Analyzer */}
          <div className="panel">

            <div className="panel-header">
              <h2>Job Description Analyzer</h2>
              <span className="panel-icon">💼</span>
            </div>

            <p>
              Paste a job posting to identify its required skills.
            </p>

            <textarea
              placeholder="Paste a job description here..."
              value={jobDescription}
              onChange={(event) =>
                setJobDescription(event.target.value)
              }
            />

            {/* Job Search Options */}
            <div className="search-options">

              {/* Location Dropdown */}
              <div className="location-field">

                <label htmlFor="job-location">
                  <span className="field-label">
                    📍 Job Location
                  </span>
                </label>

                <select
                  id="job-location"
                  value={location}
                  onChange={(event) =>
                    setLocation(event.target.value)
                  }
                >
                  <option value="Lexington, KY">Lexington, KY</option>
                  <option value="Louisville, KY">Louisville, KY</option>
                  <option value="Cincinnati, OH">Cincinnati, OH</option>
                  <option value="Indianapolis, IN">Indianapolis, IN</option>
                  <option value="Nashville, TN">Nashville, TN</option>
                  <option value="Columbus, OH">Columbus, OH</option>
                  <option value="Chicago, IL">Chicago, IL</option>
                  <option value="Atlanta, GA">Atlanta, GA</option>
                  <option value="New York, NY">New York, NY</option>
                  <option value="United States">United States</option>
                </select>

                <span className="field-hint">
                  Select your preferred job location.
                </span>

              </div>

              {/* Remote Preference Dropdown */}
              <div className="remote-field">

                <label htmlFor="remote-preference">
                  <span className="field-label">
                    Work Arrangement
                  </span>
                </label>

                <select
                  id="remote-preference"
                  value={remote}
                  onChange={(event) =>
                    setRemote(event.target.value)
                  }
                >
                  <option value="include">All opportunities</option>
                  <option value="only">Remote only</option>
                  <option value="exclude">On-site opportunities</option>
                </select>

                <span className="field-hint">
                  Choose your preferred work arrangement.
                </span>

              </div>

            </div>

            {/* Job Action Buttons */}
            <div className="job-action-buttons">

              <button onClick={handleAnalyzeJob}>
                Analyze Job
              </button>

              <div className="button-divider"></div>

              <button onClick={handleMatchJob}>
                Match Resume to Job
              </button>

              <div className="button-divider"></div>

              <button onClick={handleSearchMatchingJobs}>
                Find Matching Jobs
              </button>

            </div>

          </div>

        </section>

        {/* Skills Identified */}
        <section className="panel skills-panel">

          <div className="panel-header">
            <h2>Skills Identified</h2>

            <span className="skill-count">
              {skills.length} Skills
            </span>
          </div>

          {skills.length > 0 ? (
            <div className="skills-container">
              {skills.map((skill) => (
                <span className="skill-badge" key={skill}>
                  {skill}
                </span>
              ))}
            </div>
          ) : (
            <p>
              Upload a resume to view your identified skills.
            </p>
          )}

        </section>

        {/* Extracted Resume Text */}
        {resumeText && (
          <section className="panel">
            <h2>Extracted Resume Text</h2>

            <textarea
              value={resumeText}
              readOnly
            />
          </section>
        )}

        {/* Matching Jobs */}
        <section className="panel matching-jobs-panel">

          <div className="panel-header">
            <h2>Matching Jobs</h2>

            <span className="skill-count">
              {matchingJobs.length} Jobs Found
            </span>
          </div>

          {matchingJobs.length > 0 ? (
            <div className="matching-jobs-container">

              {matchingJobs.map((job, index) => (
                <div
                  className="matching-job-card"
                  key={index}
                >

                  <h3>{job.title}</h3>

                  <p>
                    <strong>Company:</strong> {job.company}
                  </p>

                  <p>
                    <strong>Location:</strong> {job.location}
                  </p>

                  <p>
                    <strong>Match Score:</strong> {job.match_score}%
                  </p>

                  <p>
                    <strong>Matching Skills:</strong>{" "}
                    {job.matching_skills?.join(", ")}
                  </p>

                  <p>
                    <strong>Missing Skills:</strong>{" "}
                    {job.missing_skills?.join(", ")}
                  </p>

                  <a
                    href={job.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    View Job Posting
                  </a>

                </div>
              ))}

            </div>
          ) : (
            <p>
              Choose a location and remote preference, then click
              Find Matching Jobs.
            </p>
          )}

        </section>

      </main>
    </div>
  );
}

export default App;