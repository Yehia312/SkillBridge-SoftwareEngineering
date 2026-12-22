# SkillBridge - Software Requirements Specification

Version: 1.0
Project: Intelligent Career Gap Analyzer
Team: Nayera, Salma, Yahia and Mina

## 1. Introduction

### 1.1 Purpose
SkillBridge helps university students identify career opportunities, analyze their CVs, discover missing skills and follow personalized learning roadmaps.

### 1.2 Scope
The system integrates CV analysis, job matching, career gap analysis, learning roadmaps, authentication, database persistence and progress tracking through a web application.

### 1.3 Intended Users
- University students
- Fresh graduates
- Internship seekers
- Authorized job catalogue administrators

## 2. Overall Description

SkillBridge follows a layered client-server architecture.

- Frontend: Next.js, React and Tailwind CSS.
- Backend: Python and FastAPI.
- Database: SQLite in the current MVP.
- AI Engine: PDF extraction, skill dictionaries and rule-based NLP.
- Career Engine: Skill matching, recommendations and roadmap generation.
- Version Control: Git and GitHub.
- Continuous Integration: GitHub Actions.

## 3. Functional Requirements

### FR-01: User Registration
The system shall allow users to register using their name, email and password. Passwords shall contain at least eight characters. Duplicate emails shall be rejected.

### FR-02: Authentication
The system shall validate login credentials and issue signed JWT access tokens. Protected resources shall require authentication.

### FR-03: CV Upload
The system shall accept text-based PDF resumes. Empty files, unsupported formats and files exceeding 10 MB shall be rejected.

### FR-04: CV Analysis
The system shall extract technical skills, projects, experience, education and certifications from uploaded resumes.

### FR-05: Skill Evidence Classification
The system shall distinguish listed skills from skills supported by evidence in the CV. Extracted evidence shall not be treated as independent proof of proficiency.

### FR-06: Job Catalogue
The system shall display available job records and their required skills. Authorized administrators shall be able to add job records.

### FR-07: Job Matching
The system shall compare normalized candidate skills with job requirements and calculate matching percentages.

Matching Score = (Matched Skills / Required Skills) * 100

A job with no required skills shall receive a score of zero.

### FR-08: Career Gap Analysis
The system shall identify matched and missing skills for each job.

### FR-09: Job Recommendations
The system shall rank jobs according to the selected matching strategy.

Supported strategies:
- Skill coverage.
- Fewest missing skills.

### FR-10: Learning Roadmap
The system shall generate a personalized roadmap based on missing skills and available learning resources.

### FR-11: Learning Tasks
Each roadmap skill shall include learning, practice, mini-project and completion tasks.

### FR-12: Progress Tracking
The system shall allow users to complete roadmap tasks and calculate their completion percentage.

### FR-13: Database Persistence
The system shall store users, resumes, skills, jobs, roadmaps, tasks and progress records.

### FR-14: Guest Access
The system shall support anonymous CV analysis by creating a guest session and issuing a session token.

### FR-15: Data Authorization
Users shall access only resumes and persistent roadmaps associated with their accounts.

## 4. Non-Functional Requirements

### NFR-01: Security
Passwords shall be hashed. Authentication tokens shall be signed and expire. Production secrets shall be configured through environment variables.

### NFR-02: Usability
The interface shall provide understandable navigation, loading indicators, validation messages and analysis results.

### NFR-03: Reliability
The system shall handle invalid input and return appropriate HTTP error responses.

### NFR-04: Maintainability
The system shall separate frontend, backend, AI and career engine responsibilities into maintainable modules.

### NFR-05: Explainability
Job recommendations shall display matching scores, matched skills and missing skills.

### NFR-06: Privacy
Resume information shall not be accessible to unrelated users. Production deployment shall apply appropriate data retention and access controls.

### NFR-07: Testability
Core services and API endpoints shall be covered by automated tests.

### NFR-08: Deployment
The production application shall be accessible online through HTTPS. Testing and deployment shall be automated through CI/CD.

### NFR-09: Data Integrity
The database shall enforce primary keys, foreign keys and appropriate uniqueness constraints.

## 5. External Interfaces

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /health | Service health |
| POST | /auth/register | Register user |
| POST | /auth/login | Authenticate user |
| GET | /auth/me | Current user |
| POST | /resumes/upload | Upload and analyze CV |
| GET | /resumes | List user resumes |
| GET | /resumes/{resume_id} | Resume details |
| GET | /resumes/{resume_id}/skills | Resume skills |
| GET | /jobs | Job catalogue |
| GET | /jobs/{job_id} | Job details |
| POST | /jobs | Add job |
| POST | /jobs/{job_id}/match | Calculate match |
| POST | /recommendations | Rank jobs |
| POST | /roadmaps/generate | Generate roadmap |
| GET | /roadmaps/{roadmap_id}/progress | Retrieve progress |
| POST | /roadmaps/{roadmap_id}/tasks/{task_id}/complete | Complete task |

## 6. Database Requirements

The current database contains:

- Users
- Resumes
- Skills
- ResumeSkills
- Jobs
- JobSkills
- Roadmaps
- RoadmapTasks
- UserProgress
- Candidates (legacy compatibility)

Relationships shall preserve data integrity between users, resumes, jobs and learning roadmaps.

## 7. Design Patterns

### 7.1 Strategy Pattern
The job recommendation service supports interchangeable ranking algorithms through MatchingStrategy, CoverageStrategy, FewestGapsStrategy and RecommendationContext.

### 7.2 Observer Pattern
TaskSubject notifies ProgressObserver and ActivityObserver when roadmap task completion is processed.

## 8. Acceptance Criteria

- Successful registration and login return an authentication token.
- Invalid login credentials are rejected.
- A valid PDF produces structured CV analysis results.
- Invalid or unsupported CV files are rejected.
- Job matching produces correct matched and missing skills.
- Switching matching strategies changes ranking when appropriate.
- Missing skills generate learning tasks.
- Completing a task updates saved progress.
- Users cannot retrieve another user's protected resume or roadmap.
- All automated tests pass on the main branch.
- The frontend and backend work together in the deployed environment.

## 9. Constraints and Limitations

- The current MVP uses SQLite rather than PostgreSQL.
- Scanned PDFs require OCR support, which is outside the current implementation.
- Matching is primarily based on normalized skill comparison rather than embeddings.
- Matching percentages indicate skill coverage, not guaranteed employment suitability.
- Task completion is user-reported, not independently verified.
- Account management APIs exist, but full frontend account workflows require verification.
- Production privacy, legacy API authorization and deployment require further review.

## 10. Future Enhancements

- Semantic matching using embeddings.
- PostgreSQL migration.
- OCR support.
- Improved skill verification.
- Job application tracking.
- Historical CV and career progress comparison.
- Expanded frontend and end-to-end tests.

## 11. Team Responsibilities

| Member | Responsibility |
| --- | --- |
| Nayera | Backend, authentication, database, API integration and design patterns |
| Salma | Frontend and user interface |
| Yahia | CV analysis and AI engine |
| Mina | Job matching, learning roadmaps and progress tracking |

## 12. Validation Status

Automated backend and AI tests are available through GitHub Actions.

Live deployment, frontend end-to-end validation and automated deployment must be verified separately before final acceptance.
