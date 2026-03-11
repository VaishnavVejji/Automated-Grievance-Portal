from text_model import predict
from speech_to_text import listen_and_transcribe

def process_text_input():
    text = input("Enter complaint text: ")
    dept, priority = predict(text)

    print("\nText Input Result")
    print("Department:", dept)
    print("Priority:", priority)

def process_voice_input():
    text = listen_and_transcribe()
    print("\nConverted Text:", text)

    dept, priority = predict(text)
    print("Department:", dept)
    print("Priority:", priority)


if __name__ == "__main__":
    # Call ANY function you want independently

    # 1️⃣ Only text processing
    # process_text_input()

    # 2️⃣ Only voice processing (voice → text → prediction)
    process_voice_input()
