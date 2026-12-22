# SkillBridge - UML and System Architecture

## 1. System Architecture Diagram

```mermaid
flowchart TD
    U[Student] --> F[Next.js Frontend]
    F --> B[FastAPI Backend]
    B --> A[AI Engine]
    B --> D[(Database)]
    A --> B
    B --> F
```

## 2. Use Case Diagram

```mermaid
flowchart LR
    U((Student))
    subgraph SkillBridge
        A([Register])
        B([Login])
        C([Upload CV])
        D([View Extracted Skills])
        E([Browse Jobs])
        F([Analyze Skill Gaps])
        G([Generate Roadmap])
        H([Complete Tasks])
        I([Track Progress])
    end
    U --- A
    U --- B
    U --- C
    U --- D
    U --- E
    U --- F
    U --- G
    U --- H
    U --- I
```

## 3. Conceptual Class Diagram

```mermaid
classDiagram
    class User {
        int id
        string name
        string email
        string password_hash
    }

    class Resume {
        int id
        int user_id
        string filename
        string extracted_text
    }

    class Skill {
        string name
    }

    class Job {
        int id
    }

    class Roadmap {
        int id
        int user_id
        int resume_id
        int job_id
    }

    class RoadmapTask {
        int id
        bool completed
    }

    User "1" --> "0..*" Resume
    Resume "0..*" -- "0..*" Skill
    User "1" --> "0..*" Roadmap
    Roadmap --> Job
    Roadmap --> Resume
    Roadmap "1" --> "0..*" RoadmapTask
```

## 4. Roadmap Sequence Diagram

```mermaid
sequenceDiagram
    actor Student
    participant Frontend
    participant Backend
    participant Database

    Student->>Frontend: Request learning roadmap
    Frontend->>Backend: POST /roadmaps/generate
    Backend->>Database: Retrieve relevant data
    Backend->>Backend: Generate roadmap
    Backend->>Database: Save roadmap
    Backend-->>Frontend: Return roadmap
    Frontend-->>Student: Display roadmap
```

## 5. Progress Tracking Sequence Diagram

```mermaid
sequenceDiagram
    actor Student
    participant Frontend
    participant Backend
    participant Database

    Student->>Frontend: Complete task
    Frontend->>Backend: POST /roadmaps/{roadmap_id}/tasks/{task_id}/complete
    Backend->>Database: Mark task complete
    Database-->>Backend: Return result
    Backend-->>Frontend: Completion response
    Frontend->>Backend: GET /roadmaps/{roadmap_id}/progress
    Backend->>Database: Retrieve task status
    Backend-->>Frontend: Return progress
    Frontend-->>Student: Display progress
```

## 6. Activity Diagram

```mermaid
flowchart TD
    A([Start]) --> B[Register or Login]
    B --> C[Upload CV]
    C --> D[Extract Skills]
    D --> E[Browse Jobs]
    E --> F[Select Target Job]
    F --> G[Analyze Skill Gaps]
    G --> H[Generate Roadmap]
    H --> I[Complete Learning Task]
    I --> J[Update Progress]
    J --> K{All Tasks Completed?}
    K -->|No| I
    K -->|Yes| L([End])
```
