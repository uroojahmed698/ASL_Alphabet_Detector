# ASL Alphabet Hand Tracker

A real-time American Sign Language (ASL) alphabet recognition application that uses computer vision and machine learning to identify hand gestures through a webcam.

The application uses MediaPipe to detect hand landmarks and a personalized Random Forest classifier to recognize ASL letters. Recognized letters are displayed on the screen and spoken aloud using offline text-to-speech.

Video Demo Link: https://youtu.be/2kV7zHfl3q8 

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer_Vision-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Hand_Tracking-00897B?style=flat-square)
![Scikit-learn](https://img.shields.io/badge/Scikit--learn-Machine_Learning-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&logo=windows&logoColor=white)

---

## Overview

This project combines computer vision, machine learning, and text-to-speech technology to create an interactive ASL alphabet recognition system.

Unlike a pre-trained letter recognition system, this application requires personalized calibration. The classifier learns from the user's own hand landmarks, allowing it to adapt to individual signing styles and hand positioning.

## Features

- **Real-time hand tracking:** Detects and tracks hand landmarks using a webcam.
- **Personalized machine learning:** Trains a Random Forest classifier using user-generated calibration samples.
- **Live letter recognition:** Displays one stable ASL letter at a time.
- **Text-to-speech:** Reads recognized letters aloud using Windows SAPI.
- **Interactive alphabet reference:** Opens and closes an ASL alphabet chart directly from the camera window.
- **Persistent calibration:** Saves calibration samples locally for future sessions.
- **Individual letter recalibration:** Allows users to replace samples for specific letters without repeating the entire calibration process.
- **Offline speech synthesis:** Uses the installed Windows voice without requiring an external speech API.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| OpenCV | Webcam capture and visual interface |
| MediaPipe Tasks | Hand landmark detection |
| NumPy | Landmark coordinate processing |
| Scikit-learn | Random Forest classification |
| Random Forest | Personalized ASL letter recognition |
| Windows SAPI | Offline speech synthesis |
| pywin32 | Windows speech API integration |

---

## How It Works

1. **Hand Detection:** MediaPipe detects a single hand and extracts its landmarks from the webcam feed.
2. **Data Collection:** The user provides three calibration takes for each letter.
3. **Model Training:** A Random Forest classifier is trained using the collected landmark samples.
4. **Gesture Recognition:** The classifier predicts letters from incoming hand landmark data.
5. **Stable Prediction:** The application displays a letter once the prediction is stable.
6. **Speech Output:** The recognized letter is spoken aloud.

---

## Getting Started

### Prerequisites

- Python 3.11 or newer
- Windows
- A working webcam
- MediaPipe hand landmarker model (`hand_landmarker.task`)

### Installation

**1. Clone the repository**

```bash
git clone <repository-url>
cd <repository-name>
```

**2. Install dependencies**

```bash
python -m pip install -r requirements.txt
```

**3. Verify the model file**

Ensure `hand_landmarker.task` is located in the same directory as `sign_hand.py`.

**4. Run the application**

```bash
python sign_hand.py
```

---

## Calibration Guide

Personal calibration is required before letter recognition begins. Calibration samples are saved locally, so the full process only needs to be completed once.

### Initial Calibration

1. Launch the application.
2. Click the camera window to ensure it has keyboard focus.
3. Follow the on-screen `CALIBRATION` prompt.
4. Form the ASL letter displayed on the screen.
5. Press **Space** to capture a sample.
6. Complete all three takes for each letter.
7. Slightly change your hand position or angle between takes.

Keep holding the sign until each capture is complete. The on-screen prompt displays the current take and capture progress.

**Note:** During calibration, the large letter represents the target sign to copy, not a predicted letter.

### Recalibrating Individual Letters

During calibration, press the corresponding letter key to redo that letter.

The application's existing samples for that letter will be replaced while samples for all other letters are preserved.

### Calibration Storage

Calibration samples are saved locally in:

```text
asl_landmark_samples_v2.npz
```

The personalized classifier is rebuilt from the saved samples when the application starts.

The current frame-based calibration format requires one fresh calibration. Older saved samples remain untouched.

---

## Keyboard Controls

| Key | Action |
|---|---|
| `Space` | Capture a calibration take |
| `C` | Pause or resume calibration |
| `A–Z` | Recalibrate a specific letter during calibration |
| `Q` | Exit the application |
| `Esc` | Exit the application |

### Alphabet Reference Chart

Click **ASL alphabet** in the camera window to open the reference chart.

Click **Hide ASL chart** to close it.

The chart's file location can be configured using the `ASL_CHART_PATH` variable near the top of `sign_hand.py`.

---

## Recognition Tips

For more consistent recognition:

- Keep your hand clearly visible within the camera frame.
- Use adequate lighting.
- Hold each sign steady until the letter appears.
- Vary your hand position slightly during calibration.
- Briefly remove your hand before signing the same letter again.

### Motion-Based Letters

The letters **J** and **Z** involve movement. Perform the complete motion during each calibration take.

These letters may be less reliable than static handshapes due to their motion-based nature.

---

## Project Structure

```text
ASL-Alphabet-Hand-Tracker/
├── sign_hand.py
├── hand_landmarker.task
├── requirements.txt
├── asl_landmark_samples_v2.npz
└── README.md
```

The calibration sample file is generated locally during calibration.

---

## Current Limitations

- Recognition is limited to one hand at a time.
- Personal calibration is required before recognition.
- Motion-based letters may be less reliable than static letters.
- Speech synthesis currently relies on Windows SAPI.
- The application recognizes individual alphabet letters rather than continuous ASL sentences.

---

## Skills Demonstrated

- Computer vision
- Machine learning classification
- Real-time data processing
- Hand landmark detection
- Feature processing
- Personalized model training
- Data persistence
- Human-computer interaction
- Python application development
- API integration

---

## Future Improvements

- Improve recognition accuracy for motion-based letters.
- Add confidence scores for predictions.
- Support word and sentence formation.
- Introduce cross-platform text-to-speech.
- Develop a graphical calibration interface.
- Explore sequence-based machine learning models for dynamic gestures.

---

## Project Objective

The objective of this project is to explore how computer vision and machine learning can be combined to recognize ASL alphabet gestures in real time, while providing an accessible and interactive experience through visual and spoken output.

---

## Acknowledgements

Built using the open-source technologies provided by:

- Google MediaPipe
- OpenCV
- Scikit-learn
- NumPy
