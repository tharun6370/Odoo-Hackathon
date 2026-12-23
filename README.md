# LeadPilot — Odoo Hackathon Prototype

LeadPilot is a lightweight lead, quotation and follow-up tracker concept for small businesses. This repository starts with a functional browser prototype using sample/local data.

## Live demo
[![Deploy to Netlify](https://www.netlify.com/img/deploy/button.svg)](https://app.netlify.com/start/deploy?repository=https://github.com/tharun6370/Odoo-Hackathon)

Connect the repository to Netlify and set the publish directory to `demo` (no build command). Netlify generates the live URL after deployment.

## Features
- Add and edit leads.
- Track New, Qualified, Proposal, Won and Lost stages.
- Calculate open pipeline value and follow-ups due.
- Search the lead list.
- Save demo records in browser localStorage.

## Run locally
```bash
cd demo
python -m http.server 8000
# open http://localhost:8000
```

## Demo limitations
This is a front-end prototype. Data stays in the current browser and is not shared across users. Authentication, multi-tenant access control, Odoo integration, quotation PDF generation, WhatsApp delivery, and production reminders are not connected.

## Next implementation steps
1. Add workspace authentication and server-side authorization.
2. Persist leads and quotations in a database.
3. Integrate Odoo CRM / Sales APIs with user-authorized credentials.
4. Add reminder scheduling and audit logs.
5. Add optional AI-assisted lead summaries using each workspace's own provider key (BYOK); never expose shared provider keys in browser code.
