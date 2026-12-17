# Short Studio — AI Short-Video Generator

Turn a topic into a narrated short video: AI writes the storyboard, creates the visuals and voiceover, and renders a downloadable MP4.

## Tech stack

![React](https://img.shields.io/badge/React-Vite-61DAFB?style=flat-square&logo=react&logoColor=black)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-Styling-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![React Router](https://img.shields.io/badge/React_Router-Navigation-CA4245?style=flat-square&logo=reactrouter&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square&logo=fastapi&logoColor=white)
![Uvicorn](https://img.shields.io/badge/Uvicorn-ASGI-499848?style=flat-square)
![Google Gemini](https://img.shields.io/badge/Gemini_API-gemini--3.5--flash--lite-8E75B2?style=flat-square&logo=googlegemini&logoColor=white)
![Pollinations.ai](https://img.shields.io/badge/Pollinations.ai-Images-FF6B6B?style=flat-square)
![edge-tts](https://img.shields.io/badge/edge--tts-Voiceover-4A90E2?style=flat-square)
![MoviePy](https://img.shields.io/badge/MoviePy-Video_Assembly-FF9900?style=flat-square)
![FFmpeg](https://img.shields.io/badge/FFmpeg-H.264%2FAAC-007808?style=flat-square&logo=ffmpeg&logoColor=white)
![Pillow](https://img.shields.io/badge/Pillow-Image_Processing-3776AB?style=flat-square)
![MongoDB](https://img.shields.io/badge/MongoDB-History_%26_Profiles-47A248?style=flat-square&logo=mongodb&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Accounts_%26_Sessions-003B57?style=flat-square&logo=sqlite&logoColor=white)

| Layer | Technology |
|---|---|
| Frontend | React (Vite), Tailwind CSS, React Router |
| Backend | Python, FastAPI, Uvicorn |
| Script and storyboard | Google Gemini API (`gemini-3.5-flash-lite`) |
| Images | Pollinations.ai |
| Voiceover | edge-tts |
| Video assembly | MoviePy, FFmpeg, Pillow |
| Database | MongoDB (history and profiles), SQLite (accounts and sessions) |

## Features

- 3 to 5 scenes with a choice of five narrator voices
- Editable narration and visual prompts with image previews
- Progress indicators, video player and MP4 download
- Sample gallery and video history
- Register, log in and editable profile

## Blueprint

```mermaid
flowchart LR
    UI[React studio] -->|/api| API[FastAPI]
    API --> G[Gemini: storyboard]
    API --> P[Pollinations: images]
    API --> T[edge-tts: voiceover]
    P --> C[MoviePy + FFmpeg]
    T --> C
    C --> MP4[MP4 file]
    MP4 --> UI
    API --> M[(MongoDB)]
    API --> S[(SQLite)]
```

## Workflow

```mermaid
flowchart TD
    A[Log in] --> B[Enter topic, scene count and voice]
    B --> C[Generate storyboard]
    C --> D[Preview images]
    D --> E[Edit narration or prompts]
    E --> F[Generate voiceover and visuals]
    F --> H[Render MP4 at 24 FPS]
    H --> I[Watch, download and save to history]
```

Each scene stays on screen for exactly as long as its narration. Scenes are resized to 1280x720, joined with fade transitions and exported as H.264/AAC.

## Project structure

```
backend/
  main.py          API routes and render jobs
  storyboard.py    Gemini storyboard generator
  assets.py        Voiceover and image generation
  compiler.py      Video assembly
  auth.py          Accounts and sessions
  history.py       MongoDB history and profiles
  requirements.txt
  .env.example
frontend/
  public/samples/  Three sample videos
  src/             React pages and components
```

## Setup (Windows PowerShell)

### 1. Install the tools

```powershell
winget install Python.Python.3.12
winget install OpenJS.NodeJS.LTS
winget install Gyan.FFmpeg
winget install Git.Git
```

Close and reopen the terminal, then check the installs:

```powershell
python --version
node -v
npm -v
ffmpeg -version
git --version
```

### 2. Clone the project

Replace the placeholders with your GitHub username and repository name.

```powershell
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO
```

### 3. Get the keys

- Gemini API key: https://aistudio.google.com
- Pollinations API key: https://enter.pollinations.ai
- MongoDB connection string: https://www.mongodb.com/atlas

### 4. Set up the backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
notepad .env
```

Add your values and save:

```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
POLLINATIONS_API_KEY=your_key_here
MONGODB_URI=your_connection_string
```

The packages in `requirements.txt` can also be installed directly:

```powershell
.\venv\Scripts\python.exe -m pip install fastapi "uvicorn[standard]" google-genai requests edge-tts "moviepy>=2.0" Pillow python-dotenv pymongo
```

Start the backend:

```powershell
.\venv\Scripts\python.exe -m uvicorn main:app --reload
```

### 5. Set up the frontend (second terminal, from the project folder)

```powershell
cd frontend
npm install
npm run dev
```

`npm install` reads `package.json`. The main packages it installs can also be added by hand:

```powershell
npm install react react-dom react-router
npm install tailwindcss @tailwindcss/vite
```

Open http://localhost:5173. API documentation is at http://127.0.0.1:8000/docs.

## API

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login`, `/api/auth/logout` | Account access |
| GET | `/api/auth/me` | Current user |
| GET | `/api/voices` | Narrator voices |
| POST | `/api/storyboard` | Generate scenes |
| POST | `/api/preview` | Generate a scene image |
| POST | `/api/render` | Start a render job |
| GET | `/api/jobs/{job_id}` | Render progress |
| GET | `/api/history` | Saved videos |
| GET, POST | `/api/profile` | Profile details |

## Changes from the assignment brief

- `gemini-2.5-flash` is retired, so `gemini-3.5-flash-lite` is used.
- Pollinations.ai now requires a free API key.

## Limitations

- Intended for local use, not production deployment.
- Render job progress is lost if the server restarts.
- Video files are stored on the local disk; MongoDB stores their details.
- Free API usage is limited.
