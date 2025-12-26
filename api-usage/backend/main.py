from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from utils.extract_text import extract_text_from_pdf
from utils.story_generator import generate_story
from utils.audio_converter import convert_audio
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # or ["*"] for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    contents = await file.read()
    extracted_text = extract_text_from_pdf(contents)
    gemini = generate_story(extracted_text)
    print('gemini: ',gemini)
    audio = convert_audio(gemini)
    return JSONResponse(content={"audio_url": audio})


