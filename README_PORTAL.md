# Nexgile-FactoryIQ Portal

This package contains the working FastAPI backend plus a browser-based FactoryIQ portal UI.

## Run in VS Code / PowerShell

From the project root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python seed_data.py
uvicorn app.main:app --reload
```

Open:

- Portal UI: http://127.0.0.1:8000/portal/
- API docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/

The portal uses the demo `X-User` identities already provided by the backend. The user selector in the top-right lets you switch between them.

## Important

The `DeprecationWarning` messages from `seed_data.py` about `datetime.utcnow()` do not prevent the application from running. They can be cleaned up later.
