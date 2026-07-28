# Harbour Health patient portal

A simple, functional patient portal prototype built entirely with Python's standard library and SQLite.

## Run it

```powershell
python app.py
```

Open `http://127.0.0.1:8000` and sign in with:

- Email: `patient@example.com`
- Password: `demo1234`

The database is created and filled with sample information the first time the app starts.

## Included

- Demo patient sign-in and session
- Dashboard with health summary
- View and request appointments
- Read and send messages
- View medications and request repeats
- View test results
- Update contact details
- Responsive desktop and mobile layout

## Important

This is a product prototype. It intentionally uses simplified authentication and must not be used with real patient information. A production healthcare application would require strong password hashing, HTTPS, CSRF protection, role-based access, audit logging, encryption, accessibility testing, clinical safety review, and compliance with applicable health-data regulation.
