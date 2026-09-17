# 🇮🇳 JanDrishti AI

### AI-Powered Civic Intelligence & Public Need Prioritization Platform

## 🌍 What is JanDrishti?

**JanDrishti AI** transforms citizen complaints into structured, location-aware and priority-based civic intelligence.

Citizens can report issues through **text, voice, or images**. AI understands the complaint, identifies its category and severity, combines it with **location, population, infrastructure and deprivation context**, and generates a **Public Need Index (PNI)** to help authorities identify and prioritize civic issues.

> **Citizen Voice → AI Understanding → Public Need → Action**

---

## 🎯 Problem Statement

Traditional complaint systems mainly work as:

**Complaint → Ticket → Status**

They often do not provide enough intelligence to answer:

- Which problems need attention first?
- Where are multiple problems concentrated?
- How many people may be affected?
- What infrastructure or demographic context exists in that area?
- What action should authorities consider?

### 💡 Our Solution

JanDrishti adds an **AI + Spatial Intelligence layer** to civic complaint management.

It converts unstructured citizen input into actionable information and provides administrators with a unified dashboard for **analysis, prioritization, dispatch and resolution tracking**.

---

## ✨ Key Features

- 📝 **AI Complaint Understanding** — Gemini extracts category, subcategory, summary, severity, urgency, affected population and other structured fields.
- 🎙️ **Voice Reporting** — Speech is converted to text and directly fills the existing complaint form.
- 📷 **Image Analysis** — Gemini Vision identifies visible civic issues from uploaded images.
- 🌐 **Multilingual Support** — Language detection, translation and multilingual complaint processing using Bhashini.
- 🧠 **Public Need Index (PNI)** — Combines severity, urgency, affected population, vulnerability and contextual factors.
- 🗺️ **Spatial Intelligence** — Geospatial clustering and hotspot detection using complaint locations.
- 📍 **Interactive Map** — Leaflet + OpenStreetMap for location selection and hotspot visualization.
- 🏘️ **Context Fusion** — Uses population/census, infrastructure and deprivation-related data for deeper analysis.
- 🤖 **Action Recommendations** — Suggests responsible departments and possible interventions.
- 📊 **Admin Dashboard** — Analytics, complaint management, PNI, trends and hotspot visualization.
- 🔄 **Complaint Lifecycle** — `NEW → REVIEWED → DISPATCHED → RESOLVED`
- 🎫 **Government Ticket Adapter** — Creates mock government-action tickets for demonstrating the dispatch workflow.
- 🔔 **Notifications & Status Updates** — Maintains complaint progress and administrative updates.
- ⚡ **Optional viaSocket Automation** — Dispatch/resolution events can trigger external workflows through webhooks.

---

## 🛠️ Tech Stack

### Backend
- Python
- FastAPI
- SQLAlchemy
- SQLite
- Pydantic / Pydantic Settings

### AI & Intelligence
- Google Gemini
- Gemini Vision
- Gemini Speech-to-Text
- Bhashini
- Public Need Index
- Geospatial Clustering
- Context & Infrastructure Analysis

### Frontend
- HTML5
- CSS3
- JavaScript
- Leaflet.js
- OpenStreetMap

### Automation
- viaSocket Webhooks *(optional)*

---

## 🧩 Solution Approach

```text
Citizen
   │
   ├── Text
   ├── Voice
   └── Image
        │
        ▼
   AI Processing
        │
        ├── Complaint Understanding
        ├── Speech / Image Analysis
        └── Language Processing
        │
        ▼
 Structured Complaint
        │
        ▼
 PNI + Spatial Intelligence
        │
        ├── Severity
        ├── Urgency
        ├── Population
        ├── Vulnerability
        ├── Location / Hotspots
        └── Infrastructure Context
        │
        ▼
 Action Recommendation
        │
        ▼
 Admin Dashboard
        │
        ▼
 Review → Dispatch → Resolve
        │
        ▼
 Notifications / Government Ticket