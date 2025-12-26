from murf import Murf

client = Murf(
    api_key="ap2_497ac89f-20ff-4b7b-9e09-c26d42221c3b" # Not required if you have set the MURF_API_KEY environment variable
)
def convert_audio(text):
    res = client.text_to_speech.generate(
        text=text,
        voice_id="en-US-terrell",
    )

    print(res.audio_file)
    return res.audio_file

