# Pet Care & Wellness Tracker

## Project Overview

Pet Care & Wellness Tracker is a web application designed to help pet owners organize their pets' care information and monitor changes in their routines and well-being.

The application supports multiple pets and animal types. Users can create individual pet profiles, record care activities, document wellness observations, set care reminders and goals, and review their pets' information over time. Users can also select tracking categories for each pet and organize their records around those categories.

## Live Application

The application is deployed on Google Cloud Platform using a Compute Engine virtual machine and Docker Compose.

**Application URL:** http://34.172.237.153:5000

Users can register their own accounts to access the application. Each account has separate pet profiles and associated records.

## Implemented Features

### User Accounts and Pet Profiles

- User registration, login, logout, and password recovery using security questions.
- Separate user accounts with data isolation, ensuring users can only access their own pets and associated records.
- Create, view, edit, and delete pet profiles, including animal type, sex, breed, age, and weight.
- Upload pet photos and adjust their positioning.
- Select tracking categories for individual pets and create custom categories.

### Care Activities and Wellness Observations

- Record, view, edit, and delete care activities organized by each pet's selected categories.
- Record, view, edit, and delete wellness observations organized by each pet's selected categories.
- Optional titles and descriptions for care activities and wellness observations.
- Custom subcategories that users can create while recording activities or observations and reuse in future records.
- Activity History and Wellness Journal pages for reviewing and managing records.

### Calendar and Reminders

- Care Calendar displaying scheduled reminders, care activities, and wellness observations.
- Calendar filters for pets and record types.
- Create and manage one-time and recurring care reminders.
- View upcoming and overdue reminders.
- Manage reminder occurrences and dismiss overdue reminders.

### Analytics and Goals

- Analytics dashboard with pet and date filters.
- Summary metrics and visualizations for care activities and wellness observations.
- Activity and observation breakdowns by category and subcategory.
- Trends showing activity and observation records over time.
- Measurement tracking and measurement trends for applicable activities and observations.
- Optional care goals based on activity or observation frequency.
- Goal progress tracking with options to edit or deactivate goals.
- Access to related records through analytics drill-down links.

### Additional Features

- Responsive layouts for different screen sizes.
- Persistent SQLite database storage.
- Docker volumes for persistent database and uploaded photo storage.

## Technology Stack

- **Frontend:** HTML, CSS, JavaScript, Bootstrap
- **Backend:** Python, Flask
- **Database:** SQLite
- **Data Visualization:** Chart.js
- **Version Control:** Git and GitHub
- **Containerization:** Docker and Docker Compose
- **Continuous Integration:** GitHub Actions
- **Cloud Platform:** Google Cloud Platform (Compute Engine)
- **Development Assistance:** ChatGPT and GitHub Copilot

## Development Workflow

Git and GitHub were used to organize development and track changes throughout the project.

Features were developed on separate feature branches rather than directly on the main branch. Changes were committed with descriptive commit messages, pushed to GitHub, and merged into the main branch through pull requests.

GitHub Actions was configured to run automated tests when changes are pushed or pull requests are made. This helps identify issues before changes are merged into the main branch.

Docker and Docker Compose were used to containerize the application and manage its persistent database and uploaded photo storage.

The application was deployed to Google Cloud Platform using a Compute Engine virtual machine. The deployment uses Docker Compose to build and run the application while maintaining persistent storage through Docker volumes.

## Project Files

- **app/__init__.py:** Initializes and configures the Flask application.
- **app/db.py:** Handles database connections, initialization, and database operations.
- **app/routes.py:** Contains the application's Flask routes and backend functionality.
- **app/static/:** Contains CSS, JavaScript, and uploaded pet photos.
- **app/static/css/style.css:** Contains the application's styling.
- **app/static/js/:** Contains JavaScript files for interactive features, including activity forms, analytics, the calendar, dashboard, observation forms, photo positioning, and tracking categories.
- **app/static/uploads/pets/:** Stores uploaded pet photos.
- **app/templates/:** Contains the HTML templates used by the application.
- **instance/:** Stores application-specific files, including the SQLite database during local development.
- **tests/:** Contains automated application tests.
- **.github/workflows/:** Contains GitHub Actions workflow configuration.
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

   ```bash
   git clone https://github.com/matovic98-sm/pet-care-wellness-tracker.git
   ```

2. Navigate to the project folder:

   ```bash
   cd pet-care-wellness-tracker
   ```

3. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

4. Activate the virtual environment in Windows PowerShell:

   ```powershell
   .\venv\Scripts\Activate.ps1
   ```

5. Install the required packages:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the Flask application:

   ```bash
   python run.py
   ```

7. Open the application in your browser:

   ```text
   http://127.0.0.1:5000
   ```

The SQLite database is automatically initialized when the application starts.

### Running with Docker

1. Make sure Docker Desktop is running.
2. Navigate to the project directory.
3. Build and start the application:

   ```bash
   docker compose up --build
   ```

4. Open the application in your browser:

   ```text
   http://localhost:5000
   ```

5. To stop the application, press `Ctrl + C` in the terminal.

Docker Compose uses persistent volumes to store the SQLite database and uploaded pet photos, allowing application data and images to remain available after the container is stopped and restarted.

## Using the Application

1. Register a user account and set up a password recovery question.
2. Log in and create pet profiles.
3. Select tracking categories for each pet. Users can choose available categories or create custom ones.
4. Record care activities using the categories selected for the pet.
5. Record wellness observations using the categories selected for the pet.
6. Add custom subcategories when recording activities or observations. These can be reused in future records.
7. Review, edit, or delete care activity and wellness observation records.
8. Use the Activity History, Wellness Journal, and Care Calendar to review recorded information.
9. Create care reminders and recurring schedules.
10. Use the Analytics dashboard to review activity patterns, observations, measurements, reminders, and goal progress.
11. Manage pet profiles and access application features through the dashboard.

## Testing and Continuous Integration

Automated tests are included in the project and run through GitHub Actions. The workflow checks application functionality when changes are pushed or pull requests are opened.

The application was also tested manually during development, including account registration and data isolation, pet profile management, care activities, wellness observations, calendar functionality, reminders, measurements, analytics, and goals.

## Troubleshooting

- **Flask will not start:** Make sure the virtual environment is activated and the required packages have been installed.
- **Port 5000 is already in use:** Stop other applications using the port before starting Flask.
- **Docker cannot connect:** Make sure Docker Desktop has finished starting before running Docker commands.
- **Pet records are different between local Flask and Docker:** Local Flask and Docker use separate SQLite databases. Docker stores its database in a persistent volume.
- **Uploaded pet photos are not displaying:** Check that the uploaded image is in a supported format and that the application has access to its uploads directory.
- **Changes are not appearing in the deployed application:** The application container must be rebuilt and restarted after updating the source code.

## AI Tools Usage

ChatGPT and GitHub Copilot were used as development assistance throughout the project. I designed and developed the application and used these tools to work through specific programming challenges, troubleshoot errors, and better understand technical concepts.

### ChatGPT

ChatGPT was primarily used for assistance with more complex backend functionality, database operations, and interactive features.

Examples include:

- **Flask application development:** Provided guidance on implementing Flask routes, handling form submissions, managing user sessions, and connecting frontend forms to backend functionality.
- **User authentication and account security:** Assisted with implementing registration, login, logout, and password recovery. This included working with session management and ensuring users could only access their own pets and associated records.
- **Database design and operations:** Helped troubleshoot SQL queries and understand database changes as new features were introduced. Examples included adding optional titles, custom subcategories, measurement tracking, reminders, and care goals.
- **Pet photo uploads:** Provided assistance with handling uploaded image files, storing their filenames, and implementing JavaScript functionality that allows users to adjust photo positioning.
- **Custom tracking categories:** Helped work through the interaction between pet profile settings, database records, and care activity and wellness observation forms so that users could select categories for individual pets.
- **Calendar functionality:** Assisted with combining care activity and wellness observation records for calendar display, implementing filters, and distinguishing between record types and individual pets.
- **Analytics and data visualization:** Provided guidance on database queries, calculating record summaries, organizing category and subcategory breakdowns, displaying trends, and implementing interactive charts.
- **Automated testing:** Assisted with designing Python tests using pytest, including identifying important application behaviors to test, organizing test cases, and troubleshooting test failures.
- **Reminders and goals:** Assisted with implementing recurring reminders, reminder management, goal creation, and progress calculations.
- **Docker configuration and deployment:** Helped troubleshoot container configuration, understand persistent storage, and update the application on Google Cloud.

ChatGPT was also used to interpret error messages, identify potential causes of unexpected behavior, and work through solutions one step at a time.

### GitHub Copilot

GitHub Copilot was used as an additional coding assistant during development.

Examples include:

- Providing code suggestions while writing Python, HTML, CSS, and JavaScript.
- Assisting with repetitive coding tasks and syntax.
- Suggesting ways to complete smaller implementation tasks.

### Reviewing AI-Generated Suggestions

AI-generated suggestions were reviewed rather than accepted automatically. I checked suggested changes against the existing application and project requirements, made adjustments when necessary, and tested functionality locally to verify that it worked as expected.
