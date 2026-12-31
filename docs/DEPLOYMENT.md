# Private AWS EC2 demonstration

The included Compose file publishes only the loopback interface. This is a deployment guide. No cloud resources were provisioned.

1. Create a private Linux VM with Docker Engine and Docker Compose v2. Allow SSH only from your IP. Leave 8000 and 8501 closed to inbound internet traffic. Budget for instance, storage and network charges.
2. Transfer the extracted project to the VM. From the folder containing compose.yaml run cp .env.example .env and chmod 600 .env. Replace all five demo passwords with unique values before first startup and set SHOW_DEMO_CREDENTIALS=false. Existing SQLite accounts retain their original passwords. Do not upload .env to Git.
3. Run docker compose up -d --build. Check docker compose ps and docker compose logs -f fraudshield. The volume persists the database. If using the local Docker defaults, the app is at http://127.0.0.1:8501.
4. From your own computer open an SSH tunnel, substituting your key and server details.

       ssh -i key.pem -L 8501:127.0.0.1:8501 ubuntu@SERVER_IP

5. Open http://localhost:8501 and use your configured credentials. Stop with docker compose down. Terminate unneeded resources and review storage charges.

## Optional email delivery

By default the transfer code is displayed locally. To send it through your own SMTP over TLS service, set SMTP_HOST, SMTP_PORT (default 465), SMTP_USER (sender email), SMTP_PASSWORD and DEMO_MAILBOXES in the Python process environment. DEMO_MAILBOXES maps authenticated usernames to addresses you control, for example {"customer":"your-address@example.com"}. For Docker, explicitly pass these variables into the service via a private environment file. Do not store secrets in source control. Once SMTP_HOST is set, transfers require a mapped mailbox. Use only authorized test inboxes. This verifies access to a configured inbox for a simulated transfer. It does not validate identity or provide login MFA.

Use this app only as a private simulation. Production use would require additional controls including robust identity management, TLS, abuse prevention, independent validation, secure secret management, resilient storage and monitoring.
