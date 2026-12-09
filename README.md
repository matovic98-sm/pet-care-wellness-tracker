# Pet Care & Wellness Tracker

## Project Overview

Pet Care & Wellness Tracker is a web application designed to help pet owners organize their pets' care information and monitor changes in their routines and well-being.

The application supports multiple pets and animal types. Users can create individual pet profiles, record daily care activities, document wellness observations, and review their pets' information over time.

## Implemented Features

- Create, view, edit, and delete pet profiles.
- Record daily care activities, including feeding, medication, grooming, and exercise.
- View care activity history.
- Edit and delete recorded care activities.
- Record wellness observations related to behavior changes, food, potential sensitivities, and general health.
- View wellness observations in a journal.
- Edit and delete wellness observations.
- Form validation and confirmation messages.
- Persistent SQLite database storage.

## Planned Features

- User registration and login with separate accounts.
- Demo account with sample pet profiles and records.
- Upload and manage pet pictures.
- Select tracking categories for individual pets.
- Record and monitor weight measurements over time.
- View pet care history through a calendar.
- Set up pet care reminders.
- View a dashboard with key metrics and wellness trends.
- Automated testing and CI/CD deployment.

## Technology Stack

- **Frontend:** HTML, CSS, JavaScript, Bootstrap
- **Backend:** Python, Flask
- **Database:** SQLite
- **Version Control:** Git and GitHub
- **Containerization:** Docker and Docker Compose
- **Cloud Platform:** Google Cloud Platform
- **Development Assistance:** ChatGPT and GitHub Copilot

## Getting Started

### Requirements

To run the application locally, you will need:

- Python 3.12 or later
- Git
- Docker Desktop (optional, for containerized execution)

### Running Locally

1. Clone the repository:

   `git clone https://github.com/matovic98-sm/  pet-care-wellness-tracker.git`

2. Navigate to the project folder:

   `cd pet-care-wellness-tracker`

3. Create a virtual environment:

   `python -m venv venv`

4. Activate the virtual environment in Windows PowerShell:

   `.\venv\Scripts\Activate`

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

Docker Compose uses a persistent volume to store the SQLite database, allowing application data to remain available after the container is stopped and restarted.

## Using the Application

Users can:

1. Create pet profiles with information such as name, animal type, breed, age, and weight.
2. Record daily care activities for individual pets.
3. Review, edit, or delete care activity records.
4. Record wellness observations and categorize them.
5. Review, edit, or delete entries in the Wellness Journal.

## Troubleshooting

- **Flask will not start:** Make sure the virtual environment is activated and the required packages have been installed.
- **Port 5000 is already in use:** Stop other applications using the port before starting Flask.
- **Docker cannot connect:** Make sure Docker Desktop has finished starting before running Docker commands.
- **Pet records are different between local Flask and Docker:** Local Flask and Docker use separate SQLite databases. Docker stores its database in a persistent volume.

## AI Tools Usage

ChatGPT and GitHub Copilot were used as development assistance throughout the project.

Examples of their use include:

- Generating and reviewing Flask routes and database operations.
- Assisting with HTML forms and Bootstrap layouts.
- Troubleshooting application errors and debugging functionality.
- Creating Docker configuration files.
- Reviewing code and suggesting improvements.

AI-generated suggestions were reviewed and tested during development to make sure the application worked as expected.