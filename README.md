# Pet Care & Wellness Tracker

## Project Overview

Pet Care & Wellness Tracker is a web application designed to help pet owners organize their pets' care information and monitor changes in their routines and well-being.

The application supports multiple pets and animal types. Users can create individual pet profiles, record care activities, document wellness observations, and review their pets' information over time. Users can also select tracking categories for each pet and organize their records around those categories.

## Implemented Features

- User registration, login, logout, and password recovery using security questions.
- Separate user accounts with data isolation, ensuring users can only access their own pets and associated records.
- Create, view, edit, and delete pet profiles, including animal type, sex, breed, age, and weight.
- Upload pet photos and adjust their positioning.
- Select tracking categories for individual pets and create custom categories.
- Record, view, edit, and delete care activities organized by each pet's selected categories.
- Record, view, edit, and delete wellness observations organized by each pet's selected categories.
- Optional titles and descriptions for care activities and wellness observations.
- Activity History and Wellness Journal pages for reviewing records.
- Care Calendar with pet and record-type filters.
- Dashboard with pet profiles and quick access to application features.
- Responsive layouts for different screen sizes.
- Persistent SQLite database storage.

## Future Improvements

- Add a demo account with sample pet profiles and records.
- Add pet care reminders.
- Expand weight tracking to show changes over time.
- Add dashboard metrics and wellness trends.
- Implement automated testing and CI/CD deployment.

## Technology Stack

- **Frontend:** HTML, CSS, JavaScript, Bootstrap
- **Backend:** Python, Flask
- **Database:** SQLite
- **Version Control:** Git and GitHub
- **Containerization:** Docker and Docker Compose
- **Cloud Platform:** Google Cloud Platform
- **Development Assistance:** ChatGPT and GitHub Copilot

## Development Workflow

Git and GitHub were used to organize development and track changes throughout the project.

Features were developed on separate feature branches rather than directly on the main branch. Changes were committed with descriptive commit messages, pushed to GitHub, and merged into the main branch through pull requests.

Docker and Docker Compose were used to containerize the application and manage its persistent database and uploaded photo storage.

## Project Files

- **app/__init__.py:** Initializes and configures the Flask application.
- **app/db.py:** Handles database connections, initialization, and database operations.
- **app/routes.py:** Contains the application's Flask routes and backend functionality.
- **app/static/:** Contains CSS, JavaScript, and uploaded pet photos.
- **app/static/css/style.css:** Contains the application's styling.
- **app/static/js/:** Contains JavaScript files for interactive features, including activity forms, the calendar, dashboard, observation forms, photo positioning, and tracking categories.
- **app/static/uploads/pets/:** Stores uploaded pet photos.
- **app/templates/:** Contains the HTML templates used by the application.
- **instance/:** Stores application-specific files, including the SQLite database.
- **.dockerignore:** Specifies files and folders excluded from the Docker build context.
- **.gitignore:** Specifies files and folders Git should not track.
- **Dockerfile:** Defines the application container.
- **docker-compose.yml:** Configures the application service and persistent storage volumes.
- **requirements.txt:** Lists the Python packages required by the application.
- **run.py:** Starts the Flask application.

## Getting Started

### Requirements

To run the application locally, you will need:

- Python 3.12 or later
- Git
- Docker Desktop (optional, for containerized execution)

The Docker configuration uses Python 3.12. Local development was also tested using Python 3.15.2.

### Running Locally

1. Clone the repository:

   `git clone https://github.com/matovic98-sm/pet-care-wellness-tracker.git`

2. Navigate to the project folder:

   `cd pet-care-wellness-tracker`

3. Create a virtual environment:

   `python -m venv venv`

4. Activate the virtual environment in Windows PowerShell:

   `.\venv\Scripts\Activate.ps1`

5. Install the required packages:

   `pip install -r requirements.txt`

6. Start the Flask application:

   `python run.py`

7. Open the application in your browser:

   `http://127.0.0.1:5000`

The SQLite database is automatically initialized when the application starts.

### Running with Docker

1. Make sure Docker Desktop is running.
2. Navigate to the project directory.
3. Build and start the application:

   `docker compose up --build`

4. Open the application in your browser:

   `http://localhost:5000`

5. To stop the application, press `Ctrl + C` in the terminal.

Docker Compose uses persistent volumes to store the SQLite database and uploaded pet photos, allowing application data and images to remain available after the container is stopped and restarted.

## Using the Application

1. Register a user account and set up a password recovery question.
2. Log in and create pet profiles.
3. Add tracking categories to each pet's profile. Users can select from the available categories or create custom ones.
4. Record care activities using the categories selected for the pet.
5. Record wellness observations using the categories selected for the pet.
6. Review, edit, or delete care activity and wellness observation records.
7. Use the Activity History, Wellness Journal, and Care Calendar to review recorded information.
8. Manage pet profiles and access application features through the dashboard.

## Troubleshooting

- **Flask will not start:** Make sure the virtual environment is activated and the required packages have been installed.
- **Port 5000 is already in use:** Stop other applications using the port before starting Flask.
- **Docker cannot connect:** Make sure Docker Desktop has finished starting before running Docker commands.
- **Pet records are different between local Flask and Docker:** Local Flask and Docker use separate SQLite databases. Docker stores its database in a persistent volume.
- **Uploaded pet photos are not displaying:** Check that the uploaded image is in a supported format and that the application has access to its uploads directory.

## AI Tools Usage

ChatGPT and GitHub Copilot were used as development assistance throughout the project. I designed and developed the application and used these tools to work through specific programming challenges, troubleshoot errors, and better understand technical concepts.

### ChatGPT

ChatGPT was primarily used for assistance with more complex backend functionality, database operations, and interactive features.

Examples include:

- **Flask application development:** Provided guidance on implementing Flask routes, handling form submissions, managing user sessions, and connecting frontend forms to backend functionality.
- **User authentication and account security:** Assisted with implementing registration, login, logout, and password recovery. This included working with session management and ensuring users could only access their own pets and associated records.
- **Database design and operations:** Helped troubleshoot SQL queries and understand database changes as new features were introduced. Examples included adding optional titles to care activities and wellness observations and updating pet profile information.
- **Pet photo uploads:** Provided assistance with handling uploaded image files, storing their filenames, and implementing JavaScript functionality that allows users to adjust photo positioning.
- **Custom tracking categories:** Helped work through the interaction between pet profile settings, database records, and care activity and wellness observation forms so that users could select categories for individual pets.
- **Calendar functionality:** Assisted with combining care activity and wellness observation records for calendar display, implementing filters, and distinguishing between record types and individual pets.
- **Docker configuration:** Helped troubleshoot container configuration and understand how Docker Compose uses persistent storage to retain SQLite database records and uploaded pet photos.

ChatGPT was also used to interpret error messages, identify potential causes of unexpected behavior, and work through solutions one step at a time.

### GitHub Copilot

GitHub Copilot was used as an additional coding assistant during development.

Examples include:

- Providing code suggestions while writing Python, HTML, CSS, and JavaScript.
- Assisting with repetitive coding tasks and syntax.
- Suggesting ways to complete smaller implementation tasks.

### Reviewing AI-Generated Suggestions

AI-generated suggestions were reviewed rather than accepted automatically. I checked suggested changes against the existing application and project requirements, made adjustments when necessary, and tested functionality locally to verify that it worked as expected.
