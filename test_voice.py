import win32com.client

speaker = win32com.client.Dispatch("SAPI.SpVoice")

for letter in ["A", "B", "C", "D", "E", "peace"]:
    print("Speaking:", letter)
    speaker.Speak(letter)