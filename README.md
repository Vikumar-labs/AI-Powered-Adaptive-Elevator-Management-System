
# AI-Powered Adaptive Elevator Management System
An intelligent elevator management prototype that combines computer vision, embedded systems and motor control to verify passenger presence and improve elevator allocation in multi-floor buildings.

<p align="center">
  <img src="Prototype%20Images/AI%20Adapitive%20Elevator.webp"
       alt="AI-Powered Adaptive Elevator Management System Prototype"
       width="200">
</p>

## 🎥 Project Resources

▶️ [**Click to Watch the Live Working Demonstration**](https://github.com/Vikumar-labs/AI-Powered-Adaptive-Elevator-Management-System/tree/main/Demo%20Video)

🔬 [**Click to View Prototype Images, Testing & Results**](https://github.com/Vikumar-labs/AI-Powered-Adaptive-Elevator-Management-System/tree/main/Prototype%20Images)

🔧 [**Click to View Hardware Design, Fabrication & Assembly Process**](https://github.com/Vikumar-labs/AI-Powered-Adaptive-Elevator-Management-System/tree/main/Prototype%20Images)

## Overview

The system addresses two challenges in conventional elevator operation:

1. **Passenger Presence Verification:** Uses a camera and YOLOv4-Tiny object detection on Raspberry Pi 4B to verify whether a passenger is present in the designated waiting area before accepting an elevator request.
2. **Intelligent Elevator Allocation:** Considers the passenger's floor and UP/DOWN travel request to identify the nearest suitable elevator among multiple lifts. The selected elevator number and relevant information are displayed on a master OLED display.

## Key Features

- Real-time passenger detection using YOLOv4-Tiny.
- Verification of elevator requests based on passenger presence.
- Three-floor physical elevator prototype.
- Automatic elevator movement using DC motor control.
- IR sensor-based floor position detection.
- Multi-elevator allocation based on passenger floor and travel direction.
- Master OLED display for selected elevator information.

## Hardware Components

- Raspberry Pi 4 Model B
- Camera Module
- Johnson 100 RPM DC Gear Motor
- BTS7960 Motor Driver
- IR Sensors
- OLED Display
- Push Buttons

## Technologies Used

- Python
- YOLOv4-Tiny
- Computer Vision
- Raspberry Pi GPIO
- I²C Communication
- Embedded Systems
- DC Motor Control

## System Working

**Passenger Request → Camera-Based Presence Verification → Request Validation → Elevator Allocation → Motor Control → IR-Based Floor Detection → Elevator Stops at Target Floor**

The multi-elevator allocation functionality is demonstrated through a simulation, while passenger verification and elevator movement are demonstrated using the physical prototype.

## Documentation

- Project Report
- System Block Diagram
- System Flowchart
- Prototype Images and Working Demonstration

## Project Status

**Completed Academic Engineering Project**

Developed as a team project at PSG College of Technology, Department of Electrical and Electronics Engineering.

