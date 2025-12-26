# from playsound import playsound
import speech_recognition as sr
# from elevenlabs import play, save,ElevenLabs
import google.generativeai as genai
import pyttsx3

GEMINI_API_KEY = "AIzaSyDazqKROR86poFPba6gDPnsSucOcFfHI98"
# ELEVEN_API_KEY = "sk_2d0779ba5bbee600895ed4b8a71f464612767115b777c059"

def speechToText():
    """Converts speech input to text using SpeechRecognition."""
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("Say something!")
        audio = recognizer.listen(source)
        try:
            text = recognizer.recognize_google(audio)
            print(f"You said: {text}")
            return text
        except sr.UnknownValueError:
            print("Could not understand the audio.")
        except sr.RequestError as e:
            print(f"Could not process the results.{e}")
        return None

def process(input_text):
    """Processes input using Google Gemini."""
    genai.configure(api_key=GEMINI_API_KEY)
    try:
        model = genai.GenerativeModel("gemini-pro")
        response = model.generate_content(input_text)
        return response.text
    except Exception as e:
        print(f"Error in Gemini API: {e}")
        return None

def textToSpeech(text):
    if text:
        print(f"Converting text to speech: {text}")
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()

def main():
    """Main function to run the virtual assistant continuously."""
    print("Virtual Assistant is running. Say 'exit' to stop.")
    while True:
        # Listen for user input
        input_text = speechToText()
        
        # Exit condition
        if input_text and "exit" in input_text.lower():
            print("Exiting the virtual assistant. Goodbye!")
            textToSpeech("Goodbye!")
            break
        
        # Process input and generate response
        if input_text:
            output = process(input_text)
            if output:
                textToSpeech(output)
            else:
                print("No output from processing.")
        else:
            print("No text recognized. Please try again.")

if __name__ == "__main__":
    main()