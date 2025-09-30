

# Purpose: 

    Establish a public-facing status dashboard for available services. 

# Scope: 

    The server should be deployable on a cloud vm, seperate from the network and
    devices which it receives status information from.

# Product Perspective: 

    StatusServer <---data--- MonitoredService

# User Classes and Characteristics: 

    Admins:
        Has access to all networks and devices - determine whether there is a degradation of service.
    Guests:
        A typical internet user - can see what services are available.

    Developer:
        Follow CI/CD pipeline.


# Operating Environment: 

    Specify the software, hardware, network, and database environments in which the software will operate.
    Cloud evironment - AWS
    DB - SQLite
    Software - FastAPI, Nginx
    Networks - multiple networks with aws security policy

# Design and Implementation Constraints: 

    List any factors that restrict the development team's choices, such as mandated standards, specific hardware limitations, or security policies.
    Local development should match the production environment.

    Establishing a CI/CD pipeline to push dev to staging -> testing -> prod.

# Assumptions and Dependencies: 

    List factors that, if they change, will affect the requirements (e.g., "The user has a modern web browser installed").
    Changing cloud environments will impact the role of all admins.
    The browser must support modern web technologies (react).

# Functional Requirements

    All guests and admins should be able to go to site url and see uptime percentage.

# Non-Functional Requirements (todo)

    Performance: Speed, response time, throughput, and capacity (e.g., "95% of API calls shall return a response in less than 500 milliseconds").

    Security: Authentication, authorization, data encryption, and access controls (e.g., "All sensitive data shall be encrypted using AES-256").

    Usability: User-friendliness and aesthetic requirements.

    Reliability: Uptime, mean time between failures (MTBF), and recovery time.

    Maintainability: Ease of modifying the software.

    Scalability: Ability to handle increased load.

# External Interface Requirements (todo)

    User Interfaces: Details on screen layouts, button functions, and content.

    Hardware Interfaces: Requirements for interaction with specific hardware devices.

    Software Interfaces: Requirements for communication with other applications (e.g., APIs, data formats like JSON/XML).

    Communications Interfaces: Network protocols and communication standards.
