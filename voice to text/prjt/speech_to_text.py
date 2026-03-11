import whisper
import sounddevice as sd
import numpy as np

_whisper_model = whisper.load_model("base")

def listen_and_transcribe(fs=16000):
    input("🎤 Press ENTER and start speaking...")

    print("🎙 Recording... Speak now (5 seconds)")
    duration = 5

    audio = sd.rec(
        int(duration * fs),
        samplerate=fs,
        channels=1,
        dtype=np.float32
    )
    sd.wait()

    print("⏹ Recording stopped. Processing...")

    audio = audio.flatten()
    result = _whisper_model.transcribe(audio, fp16=False)

    return result["text"].strip()


# 🔁 MAIN LOOP (runs ONLY if this file is executed directly)
if __name__ == "__main__":
    while True:
        user_input = input("\nType 'exit' to quit OR press ENTER to give voice input: ")

        if user_input.lower() == "exit":
            print("👋 Exiting voice input.")
            break

        text = listen_and_transcribe()
        print(f"📝 You said: {text}")
