import os

folders = [
    "templates",
    "static/images",
    "static/css",
]

for folder in folders:
    os.makedirs(folder, exist_ok=True)

files = [
    "app.py",
    "models.py",
    "forms.py",
    "templates/base.html",
    "templates/home.html",
    "templates/about.html",
    "templates/contact.html",
    "templates/login.html",
    "templates/register.html",
    "templates/students.html",
    "static/css/style.css",
]

for file_path in files:
    with open(file_path, "w", encoding="utf-8") as f:
        pass

print("Project structure and files created.")