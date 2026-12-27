# Lesson 1 — Run the fictional banking app

Adapted from the Cyber Agoge Bootcamp Module 1 starter lesson. The original course used Cursor and a shared teaching account; this security iteration uses local, distinct credentials.

1. Clone the ApacheSBC repository and open its folder in your preferred editor.
2. Follow the [local setup](../README.md#run-locally) to create a virtual environment and install the pinned packages.
3. Run `python scripts/seed_demo_accounts.py` in an interactive terminal. Choose a demo-only password of at least 16 characters; the prompt does not echo it.
4. Start the Flask app bound to `127.0.0.1`, open the login page and sign in as `student`.
5. Check the fictional balance, send a small amount to `alice` or `bob`, and view the recent transfer. Log out using the navigation button.

No real accounts, financial data, external services or cloud resources are needed. Do not reuse real credentials or expose this teaching app to the internet. The [security design](SECURITY_DESIGN.md) explains the controls and limits.
