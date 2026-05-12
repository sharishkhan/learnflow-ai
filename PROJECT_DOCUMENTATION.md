1. Project Overview
Purpose: LearnFlow AI is a Flask-based AI learning assistant that converts educational videos or YouTube lectures into study material.
Problem Statement: Long videos are hard to revise. Students often need transcripts, summaries, notes, timestamps, and quizzes, but creating them manually takes time.
Core Functionality:
•	Upload local video or paste YouTube link
•	Extract/transcribe audio using local Whisper
•	Generate summaries using FLAN-T5 with fallback summarization
•	Generate key points, structured notes, timestamps, and quiz
•	Watch video inside dashboard
•	Download notes as PDF/TXT
2. Complete Architecture
End-to-end flow:
text
User ↓ Frontend Dashboard ↓ upload file / YouTube URL Flask API /api/process ↓ Video/audio handling ↓ Whisper transcription ↓ Transcript cleaning + chunking ↓ Summarization ↓ Key points + notes + quiz + timestamps ↓ JSON response ↓ Dashboard renders study pack ↓ PDF/TXT export available 
Frontend sends one request to the backend. Backend returns one complete JSON payload containing transcript, summary, notes, quiz, timestamps, and download IDs.
3. Folder Structure Explanation
app.py
Main Flask application. Defines routes, handles upload/YouTube input, runs the AI pipeline, returns JSON, and serves downloads.
templates
Contains HTML pages:
•	index.html: landing page
•	dashboard.html: main learning dashboard
static
Frontend assets:
•	css/styles.css: responsive SaaS-style UI
•	js/app.js: dashboard interactivity, fetch calls, rendering, quiz, timestamps
utils
Backend helper modules. Each AI/media task is separated into its own file.
uploads
Stores uploaded videos so they can be played in the HTML5 video player.
outputs
Stores generated PDF/TXT notes.
temp
Stores temporary audio files extracted from videos or downloaded from YouTube.
4. Backend Logic
Main routes:
•	/: renders landing page
•	/dashboard: renders dashboard
•	/uploads/<filename>: serves uploaded video files
•	/api/process: main processing endpoint
•	/api/download/<job_id>/<filetype>: downloads PDF/TXT notes
/api/process flow:
1.	Creates a unique job_id
2.	Checks input type: upload or YouTube
3.	For YouTube, downloads audio using yt-dlp
4.	For uploaded video, saves file and extracts WAV audio
5.	Sends audio to Whisper transcription
6.	Summarizes transcript
7.	Generates key points, notes, quiz, timestamps
8.	Saves PDF/TXT
9.	Returns JSON to frontend
Example response contains:
json
{ "ok": true, "title": "...", "transcript": "...", "summary": {}, "key_points": [], "notes": {}, "timestamps": [], "quiz": [] } 
5. AI / NLP Pipeline
Whisper Transcription:
transcriber.py tries faster-whisper first for efficient CPU inference. If unavailable, it falls back to openai-whisper. Output includes full transcript and timestamped segments.
Transcript Chunking:
text_processing.py splits transcript into sentences and chunks. Chunking prevents long transcripts from exceeding transformer input limits.
FLAN-T5 Summarization:
summarizer.py uses Hugging Face pipeline("text2text-generation", model="google/flan-t5-small"). Long transcript chunks are summarized separately, then merged.
Fallback Summarization:
fallback_summarizer.py uses extractive scoring. It selects important sentences based on word frequency.
Key Points:
keypoints.py currently uses validated summary-based extraction. It avoids noisy fragments like greetings, reminders, or incomplete phrases.
Notes:
notes_generator.py creates structured notes from cleaned summary sentences: overview, concepts, definitions, examples, conclusion.
Quiz:
quiz_generator.py uses rule-based MCQ generation from validated facts. It detects patterns like “called”, “take in”, “give out”, “produce”, and creates safer questions.
Important accuracy note: In the current code, FLAN-T5 is actively used for summarization. Key points, notes, and quiz are mainly deterministic summary-based systems for reliability.
6. Frontend Workflow
app.js controls the dashboard.
Main frontend responsibilities:
•	Switch between Upload and YouTube input
•	Submit form using fetch("/api/process")
•	Show progress messages
•	Render video player
•	Render transcript, summary, key points, notes, quiz
•	Handle quiz scoring
•	Handle timestamp seeking
•	Enable PDF/TXT downloads
Video player logic:
•	Uploaded videos use <video controls>
•	YouTube videos use iframe + YouTube Player API
•	Timestamp buttons call seekTo(seconds)
7. Important Python Libraries
•	Flask: backend web framework and API routes
•	Werkzeug: secure filename handling
•	yt-dlp: downloads YouTube audio
•	moviepy: extracts audio from uploaded videos
•	faster-whisper: efficient local speech-to-text
•	openai-whisper: fallback Whisper implementation
•	transformers: FLAN-T5 summarization pipeline
•	torch: backend runtime for transformer/Whisper models
•	sentencepiece: required by T5-style models
•	reportlab: preferred PDF generation
•	fpdf: fallback PDF generation
•	nltk, sumy, keybert: listed as possible NLP extensions, but not central in the current code
8. Error Handling and Reliability
Reliability features:
•	User-friendly API errors via friendly_error()
•	Unsupported video format check
•	YouTube URL validation
•	Fallback from faster-whisper to openai-whisper
•	Fallback from FLAN-T5 summary to extractive summary
•	Fallback from ReportLab PDF to FPDF
•	Modular utilities keep failures isolated
The app avoids showing raw Flask errors to users.
9. Educational AI Features
•	Summaries: short, detailed, bullet summary
•	Structured Notes: overview, main concepts, definitions, examples, conclusion
•	Key Points: cleaned educational statements from summary
•	Interactive Quiz: MCQ questions with answer tracking
•	Timestamp Navigation: clickable study chapters linked to video time
•	Downloads: PDF/TXT revision material
10. Viva Preparation
Likely viva questions:
•	What problem does your project solve?
•	How does video become text?
•	Why did you use Whisper?
•	What is FLAN-T5 used for?
•	How do you handle long transcripts?
•	What happens if summarization fails?
•	How does timestamp navigation work?
•	How is YouTube handled?
•	Why local AI instead of paid APIs?
•	What are limitations and future improvements?
Good answer for architecture:
“The user uploads a video or gives a YouTube link. Flask extracts or downloads audio, Whisper converts speech to timestamped text, the transcript is chunked and summarized, and cleaned NLP logic generates notes, key points, quiz, and timestamps. The frontend receives one JSON response and renders the learning dashboard.”
NLP concepts used:
•	Speech-to-text
•	Sentence segmentation
•	Text chunking
•	Extractive summarization
•	Abstractive summarization
•	Keyword/concept extraction
•	Rule-based question generation
Transformer concepts:
•	FLAN-T5 is a text-to-text transformer
•	It receives an instruction prompt and transcript chunk
•	It generates summary text
•	Chunking is needed because transformer models have token limits
Why local AI:
•	No paid API dependency
•	Better privacy
•	Works offline after models are installed
•	Suitable for academic demonstration
Limitations:
•	Local models can be slow
•	Whisper accuracy depends on audio quality
•	Rule-based quiz is safer but less creative
•	YouTube may fail if network/yt-dlp is blocked
•	FLAN-T5 small may produce basic summaries
Future scope:
•	Better domain-specific quiz generation
•	Progress streaming from backend
•	User accounts and history
•	Editable notes
•	Better chapter detection
•	Larger local models
•	Background job queue
11. Project Workflow Diagram
text
Landing Page ↓ Dashboard Input ↓ Upload Video OR YouTube URL ↓ Flask /api/process ↓ Audio Extraction / YouTube Audio Download ↓ Whisper Transcription ↓ Transcript + Timestamp Segments ↓ Chunking + Summarization ↓ Key Points + Notes + Quiz + Timestamps ↓ PDF/TXT Export ↓ JSON Response ↓ Frontend Dashboard Rendering 
12. Module Dependency Flow
text
app.py ├─ downloader.py ├─ audio_extractor.py ├─ transcriber.py ├─ summarizer.py │ ├─ text_processing.py │ └─ fallback_summarizer.py ├─ keypoints.py ├─ notes_generator.py ├─ quiz_generator.py └─ pdf_export.py 
app.py is the controller. Utility files perform specialized tasks and return clean data.
13. Utility File Explanation
transcriber.py: Converts audio into transcript using local Whisper. Returns full text and timestamp segments.
summarizer.py: Uses FLAN-T5 for abstractive summary. Falls back to extractive summary.
keypoints.py: Extracts clean educational statements from the summary and removes noisy fragments.
notes_generator.py: Builds structured notes from summary sentences and key points.
quiz_generator.py: Creates MCQs using validated rule patterns. Avoids vague sentence-completion questions.
downloader.py: Validates YouTube URLs, builds embed URLs, downloads YouTube audio with yt-dlp.
audio_extractor.py: Converts uploaded video to WAV audio using MoviePy.
pdf_export.py: Converts generated study pack into TXT and PDF.
14. Prompt Engineering Strategy
Current active prompt use is mainly in summarization.
FLAN-T5 summary prompt:
text
Summarize these lecture notes clearly for a student: <transcript chunk> 
For long videos:
1.	Split transcript into chunks
2.	Summarize each chunk
3.	Merge partial summaries with another prompt
Why this works:
•	FLAN-T5 follows instruction-style prompts
•	“clearly for a st
•	udent” guides educational tone
•	Chunking avoids model length limits
For key points, notes, and quiz, the current implementation avoids depending fully on prompts because small local models produced unreliable fragments. Instead, it uses validated summary-based logic for cleaner outputs.
15. Final Technical Summary
LearnFlow AI is a modular Flask web application that transforms educational videos into AI-assisted study material. It supports uploaded videos and YouTube links, extracts audio, transcribes speech locally with Whisper, summarizes long transcripts using FLAN-T5 with fallback summarization, and generates structured learning outputs. The frontend provides a polished dashboard with video playback, timestamp navigation, transcript, summary, key points, notes, quiz, and downloadable PDF/TXT notes. The system is designed for local AI processing, reliability, and educational

