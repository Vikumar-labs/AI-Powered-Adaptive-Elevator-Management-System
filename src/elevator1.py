import cv2
from gpiozero import (
    PWMOutputDevice,
    DigitalOutputDevice,
    DigitalInputDevice,
    Button,
    LED
)
from time import time, sleep
from pathlib import Path

from luma.core.interface.serial import i2c
from luma.oled.device import ssd1306
from PIL import Image, ImageDraw


# =========================================================
# 1. YOLOv4-TINY
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

YOLO_CONFIG = str(BASE_DIR / "yolov4-tiny.cfg")
YOLO_WEIGHTS = str(BASE_DIR / "yolov4-tiny.weights")
YOLO_NAMES = str(BASE_DIR / "coco.names")

with open(YOLO_NAMES, "r") as f:
    yolo_classes = [line.strip() for line in f.readlines()]

net = cv2.dnn.readNetFromDarknet(
    YOLO_CONFIG,
    YOLO_WEIGHTS
)

net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)

layer_names = net.getLayerNames()

output_layers = [
    layer_names[i - 1]
    for i in net.getUnconnectedOutLayers().flatten()
]

YOLO_CONFIDENCE = 0.40
YOLO_INPUT_SIZE = (320, 320)


# =========================================================
# 2. CAMERA
# =========================================================

camera = cv2.VideoCapture("/dev/video0")

if not camera.isOpened():
    print("ERROR: Camera could not be opened")
    raise SystemExit

print("Camera started successfully.")


# =========================================================
# 3. BTS7960 MOTOR DRIVER
# =========================================================
RPWM = PWMOutputDevice(18)
LPWM = PWMOutputDevice(19)

REN = DigitalOutputDevice(23)
LEN = DigitalOutputDevice(24)


# =========================================================
# 4. FLOOR IR SENSORS
# =========================================================

floor0_sensor = DigitalInputDevice(25)
floor1_sensor = DigitalInputDevice(12)
floor2_sensor = DigitalInputDevice(16)


# =========================================================
# 5. FLOOR BUTTONS
# =========================================================

floor0_button = Button(5)
floor1_button = Button(6)
floor2_button = Button(13)


# =========================================================
# 6. VIRTUAL ELEVATOR LEDs
#
# E2 -> GPIO20 -> Physical Pin 38
# E3 -> GPIO21 -> Physical Pin 40
# =========================================================

E2_LED = LED(20)
E3_LED = LED(21)

E2_LED.off()
E3_LED.off()


# =========================================================
# 7. OLED DISPLAY
# =========================================================

OLED_ADDRESS = 0x3C

oled_serial = i2c(port=1, address=OLED_ADDRESS)
oled = ssd1306(oled_serial)


def oled_display(line1, line2="", line3=""):

    image = Image.new("1", (128, 64))
    draw = ImageDraw.Draw(image)

    draw.text((2, 2), line1, fill=255)
    draw.text((2, 23), line2, fill=255)
    draw.text((2, 44), line3, fill=255)

    oled.display(image)


oled_display("AI ELEVATOR", "SYSTEM READY")


# =========================================================
# 8. MOTOR SETTINGS
# =========================================================

MOTOR_SPEED = 0.5
MAX_TRAVEL_TIME = 15


# =========================================================
# 8. WAITING AREA ROI
# =========================================================

ROI_X = 100
ROI_Y = 100
ROI_W = 440
ROI_H = 300


# =========================================================
# 9. PASSENGER VERIFICATION
# =========================================================

VERIFICATION_TIME = 3


# =========================================================
# 10. ELEVATOR STATES
#
# E1 = Physical elevator
# E2 = Virtual elevator
# E3 = Virtual elevator
# =========================================================

elevators = {

    "E1": {
        "floor": 0,
        "direction": "IDLE",
        "busy": False
    },

    "E2": {
        "floor": 1,
        "direction": "IDLE",
        "busy": True
    },

    "E3": {
        "floor": 2,
        "direction": "IDLE",
        "busy": True
    }
}


# =========================================================
# 11. MOTOR FUNCTIONS
# =========================================================

def motor_stop():

    RPWM.value = 0
    LPWM.value = 0

    REN.off()
    LEN.off()


def motor_up():

    REN.on()
    LEN.on()

    LPWM.value = 0
    RPWM.value = MOTOR_SPEED


def motor_down():

    REN.on()
    LEN.on()

    RPWM.value = 0
    LPWM.value = MOTOR_SPEED


# =========================================================
# 12. READ CURRENT FLOOR
# =========================================================

def get_current_floor():

    if floor0_sensor.value == 0:
        return 0

    if floor1_sensor.value == 0:
        return 1

    if floor2_sensor.value == 0:
        return 2

    return None


# =========================================================
# 13. YOLO PERSON DETECTION
# =========================================================

def detect_person(frame):

    blob = cv2.dnn.blobFromImage(
        frame,
        1 / 255.0,
        YOLO_INPUT_SIZE,
        swapRB=True,
        crop=False
    )

    net.setInput(blob)

    detections = net.forward(output_layers)

    person_inside = False

    frame_h, frame_w = frame.shape[:2]

    for output in detections:

        for detection in output:

            scores = detection[5:]

            class_id = int(scores.argmax())

            confidence = float(
                scores[class_id]
            )

            # COCO class 0 = person
            if class_id != 0:
                continue

            if confidence < YOLO_CONFIDENCE:
                continue

            center_x = int(
                detection[0] * frame_w
            )

            center_y = int(
                detection[1] * frame_h
            )

            width = int(
                detection[2] * frame_w
            )

            height = int(
                detection[3] * frame_h
            )

            x = int(
                center_x - width / 2
            )

            y = int(
                center_y - height / 2
            )

            # Check whether person's center
            # is inside waiting area

            inside_roi = (

                ROI_X <= center_x <= ROI_X + ROI_W

                and

                ROI_Y <= center_y <= ROI_Y + ROI_H
            )

            if inside_roi:

                person_inside = True

                box_color = (0, 255, 0)

                status = "PERSON - INSIDE"

            else:

                box_color = (0, 0, 255)

                status = "PERSON - OUTSIDE"


            # Draw detection box

            cv2.rectangle(
                frame,
                (x, y),
                (x + width, y + height),
                box_color,
                2
            )


            # Draw center point

            cv2.circle(
                frame,
                (center_x, center_y),
                5,
                box_color,
                -1
            )


            # Status

            cv2.putText(
                frame,
                status,
                (x, max(y - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                box_color,
                2
            )


            # Confidence

            cv2.putText(
                frame,
                f"{confidence:.2f}",
                (x, max(y - 30, 40)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                box_color,
                2
            )

    return person_inside


# =========================================================
# 14. ELEVATOR COST CALCULATION
# =========================================================

def calculate_cost(elevator, request_floor):

    distance = abs(
        elevator["floor"] - request_floor
    )

    direction_penalty = 0

    if elevator["direction"] != "IDLE":

        if request_floor > elevator["floor"]:

            if elevator["direction"] != "UP":

                direction_penalty = 2

        elif request_floor < elevator["floor"]:

            if elevator["direction"] != "DOWN":

                direction_penalty = 2


    busy_penalty = (
        5
        if elevator["busy"]
        else 0
    )


    total_cost = (

        distance

        + direction_penalty

        + busy_penalty
    )

    return total_cost


# =========================================================
# 15. INTELLIGENT ELEVATOR ASSIGNMENT
# =========================================================

def assign_elevator(request_floor):

    print()
    print("========================================")
    print("INTELLIGENT ELEVATOR ASSIGNMENT")
    print("========================================")

    costs = {}


    for name, elevator in elevators.items():

        cost = calculate_cost(
            elevator,
            request_floor
        )

        costs[name] = cost

        print(
            name,
            "| Floor:",
            elevator["floor"],
            "| Direction:",
            elevator["direction"],
            "| Busy:",
            elevator["busy"],
            "| Cost:",
            cost
        )


    selected = min(
        costs,
        key=costs.get
    )


    print("----------------------------------------")
    print(
        "ASSIGNED ELEVATOR:",
        selected
    )

    print(
        "COST:",
        costs[selected]
    )

    print("----------------------------------------")


    elevators[selected]["busy"] = True


    return selected


# =========================================================
# 16. MOVE PHYSICAL E1
# =========================================================

def move_E1(destination):

    current_floor = get_current_floor()


    if current_floor is None:

        print(
            "ERROR: E1 floor not detected."
        )

        motor_stop()

        elevators["E1"]["direction"] = "IDLE"

        elevators["E1"]["busy"] = False

        return False


    print()
    print("E1 PHYSICAL MOVEMENT")

    print(
        "Current Floor:",
        current_floor
    )

    print(
        "Destination:",
        destination
    )


    # Already at destination

    if current_floor == destination:

        print(
            "E1 already at destination."
        )

        motor_stop()

        elevators["E1"]["floor"] = destination

        elevators["E1"]["direction"] = "IDLE"

        elevators["E1"]["busy"] = False

        return True


    # OLED movement status

    oled_display(
        "E1 SELECTED",
        "MOVING...",
        f"TO FLOOR {destination}"
    )


    # Move UP

    if destination > current_floor:

        print("E1 MOVING UP")

        elevators["E1"]["direction"] = "UP"

        motor_up()


    # Move DOWN

    else:

        print("E1 MOVING DOWN")

        elevators["E1"]["direction"] = "DOWN"

        motor_down()


    start_time = time()


    # Monitor floor sensors

    while True:

        detected_floor = get_current_floor()


        if detected_floor is not None:

            print(
                "Floor detected:",
                detected_floor
            )


        # Destination reached

        if detected_floor == destination:

            motor_stop()

            elevators["E1"]["floor"] = destination

            elevators["E1"]["direction"] = "IDLE"

            elevators["E1"]["busy"] = False

            print()
            print(
                "E1 DESTINATION REACHED"
            )

            print(
                "E1 CURRENT FLOOR:",
                destination
            )

            print(
                "MOTOR STOPPED"
            )

            return True


        # Safety timeout

        if (
            time() - start_time
            > MAX_TRAVEL_TIME
        ):

            motor_stop()

            elevators["E1"]["direction"] = "IDLE"

            elevators["E1"]["busy"] = False

            print()
            print("SAFETY TIMEOUT")

            print(
                "E1 MOTOR STOPPED"
            )

            return False


        sleep(0.1)


# =========================================================
# 17. VIRTUAL ELEVATOR MOVEMENT
# =========================================================

def move_virtual_elevator(
    name,
    destination
):

    current = elevators[name]["floor"]


    print()
    print("========================================")

    print(
        name,
        "VIRTUAL MOVEMENT"
    )

    print("========================================")

    print(
        "Current Floor:",
        current
    )

    print(
        "Destination:",
        destination
    )

    oled_display(
        name + " SELECTED",
        "MOVING...",
        f"TO FLOOR {destination}"
    )


    # -----------------------------------------
    # Turn ON selected elevator LED
    # -----------------------------------------

    if name == "E2":

        E2_LED.on()

        E3_LED.off()

        print("E2 LED ON")


    elif name == "E3":

        E3_LED.on()

        E2_LED.off()

        print("E3 LED ON")


    # -----------------------------------------
    # Determine direction
    # -----------------------------------------

    if destination > current:

        elevators[name]["direction"] = "UP"

    elif destination < current:

        elevators[name]["direction"] = "DOWN"

    else:

        elevators[name]["direction"] = "IDLE"


    print(
        name,
        "DIRECTION:",
        elevators[name]["direction"]
    )


    # -----------------------------------------
    # Simulate movement
    # -----------------------------------------

    sleep(1)


    # -----------------------------------------
    # Destination reached
    # -----------------------------------------

    elevators[name]["floor"] = destination

    elevators[name]["direction"] = "IDLE"

    elevators[name]["busy"] = False


    print(
        name,
        "REACHED FLOOR",
        destination
    )


    # -----------------------------------------
    # Turn OFF LED
    # -----------------------------------------

    if name == "E2":

        E2_LED.off()

        print("E2 LED OFF")


    elif name == "E3":

        E3_LED.off()

        print("E3 LED OFF")


# =========================================================
# 18. STARTUP
# =========================================================

physical_floor = get_current_floor()


if physical_floor is not None:

    elevators["E1"]["floor"] = physical_floor

else:

    print(
        "WARNING: E1 floor sensor not detected."
    )


# Ensure LEDs OFF at startup

E2_LED.off()
E3_LED.off()


print()
print("========================================")
print(" AI ADAPTIVE ELEVATOR SYSTEM")
print("========================================")

print()

print(
    "E1 = PHYSICAL + MOTOR"
)

print(
    "E2 = VIRTUAL + GPIO20 LED"
)

print(
    "E3 = VIRTUAL + GPIO21 LED"
)


print()
print("Initial elevator positions:")


for name, elevator in elevators.items():

    print(
        name,
        "-> Floor",
        elevator["floor"]
    )


print()
print("SYSTEM READY")


# =========================================================
# 19. REQUEST STATE
# =========================================================

request_active = False

requested_floor = None

verification_start = 0


# =========================================================
# 20. MAIN LOOP
# =========================================================

try:

    while True:


        # ---------------------------------------------
        # Read camera
        # ---------------------------------------------

        ret, frame = camera.read()


        if not ret:

            print(
                "ERROR: Camera frame unavailable."
            )

            break


        # Resize

        frame = cv2.resize(
            frame,
            (640, 480)
        )


        # ---------------------------------------------
        # Draw waiting area
        # ---------------------------------------------

        cv2.rectangle(
            frame,

            (ROI_X, ROI_Y),

            (
                ROI_X + ROI_W,
                ROI_Y + ROI_H
            ),

            (255, 255, 0),

            2
        )


        cv2.putText(
            frame,

            "WAITING AREA",

            (
                ROI_X,
                ROI_Y - 10
            ),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.7,

            (255, 255, 0),

            2
        )


        # ---------------------------------------------
        # YOLO person detection
        # ---------------------------------------------

        person_inside = detect_person(
            frame
        )


        # =================================================
        # BUTTON DETECTION
        # =================================================

        if not request_active:


            # Floor 0

            if floor0_button.is_pressed:

                requested_floor = 0

                request_active = True

                verification_start = time()

                print()
                print(
                    "FLOOR 0 BUTTON PRESSED"
                )


            # Floor 1

            elif floor1_button.is_pressed:

                requested_floor = 1

                request_active = True

                verification_start = time()

                print()
                print(
                    "FLOOR 1 BUTTON PRESSED"
                )


            # Floor 2

            elif floor2_button.is_pressed:

                requested_floor = 2

                request_active = True

                verification_start = time()

                print()
                print(
                    "FLOOR 2 BUTTON PRESSED"
                )


        # =================================================
        # PASSENGER VERIFICATION
        # =================================================

        if request_active:


            elapsed = (

                time()

                - verification_start
            )


            cv2.putText(
                frame,

                "VERIFYING PASSENGER...",

                (20, 40),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.8,

                (0, 255, 255),

                2
            )


            cv2.putText(
                frame,

                "REQUEST FLOOR: "
                + str(requested_floor),

                (20, 75),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.7,

                (255, 255, 255),

                2
            )


            # -----------------------------------------
            # Passenger detected
            # -----------------------------------------

            if person_inside:


                print(
                    "PASSENGER VERIFIED"
                )

                print(
                    "REQUEST ACCEPTED"
                )


                # Intelligent assignment

                selected_elevator = (
                    assign_elevator(
                        requested_floor
                    )
                )


                print(
                    "Selected:",
                    selected_elevator
                )

                # -------------------------------------
                # OLED: selected elevator
                # -------------------------------------

                oled_display(
                    "ELEVATOR SELECTED",
                    selected_elevator,
                    f"TO FLOOR {requested_floor}"
                )


                # -------------------------------------
                # E1 physical elevator
                # -------------------------------------

                if selected_elevator == "E1":

                    success = move_E1(
                        requested_floor
                    )


                    if not success:

                        print(
                            "E1 movement failed."
                        )


                # -------------------------------------
                # E2 / E3 virtual elevator
                # -------------------------------------

                else:

                    move_virtual_elevator(

                        selected_elevator,

                        requested_floor
                    )


                # -------------------------------------
                # OLED: arrival status
                # -------------------------------------

                oled_display(
                    selected_elevator + " ARRIVED",
                    f"FLOOR {requested_floor}",
                    "READY"
                )


                # -------------------------------------
                # Display result
                # -------------------------------------

                cv2.putText(
                    frame,

                    "REQUEST ACCEPTED",

                    (20, 120),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.8,

                    (0, 255, 0),

                    2
                )


                cv2.putText(
                    frame,

                    "ASSIGNED: "
                    + selected_elevator,

                    (20, 155),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.8,

                    (0, 255, 0),

                    2
                )


                cv2.imshow(
                    "AI Adaptive Elevator System",

                    frame
                )


                cv2.waitKey(1500)


                request_active = False

                requested_floor = None


            # -----------------------------------------
            # No passenger
            # -----------------------------------------

            elif elapsed >= VERIFICATION_TIME:


                print(
                    "NO PASSENGER FOUND"
                )

                print(
                    "REQUEST CANCELLED"
                )

                oled_display("REQUEST", "CANCELLED")


                cv2.putText(
                    frame,

                    "REQUEST CANCELLED",

                    (20, 120),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.8,

                    (0, 0, 255),

                    2
                )


                cv2.imshow(
                    "AI Adaptive Elevator System",

                    frame
                )


                cv2.waitKey(1200)


                request_active = False

                requested_floor = None


        # =================================================
        # NORMAL DISPLAY
        # =================================================

        else:


            if person_inside:


                cv2.putText(
                    frame,

                    "PASSENGER PRESENT",

                    (20, 40),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.8,

                    (0, 255, 0),

                    2
                )


            else:


                cv2.putText(
                    frame,

                    "NO PASSENGER",

                    (20, 40),

                    cv2.FONT_HERSHEY_SIMPLEX,

                    0.8,

                    (0, 0, 255),

                    2
                )


        # =================================================
        # ELEVATOR STATUS DISPLAY
        # =================================================

        cv2.putText(
            frame,

            "E1 Floor: "
            + str(elevators["E1"]["floor"]),

            (400, 35),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.6,

            (255, 255, 255),

            2
        )


        cv2.putText(
            frame,

            "E2 Floor: "
            + str(elevators["E2"]["floor"]),

            (400, 65),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.6,

            (255, 255, 255),

            2
        )


        cv2.putText(
            frame,

            "E3 Floor: "
            + str(elevators["E3"]["floor"]),

            (400, 95),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.6,

            (255, 255, 255),

            2
        )


        # =================================================
        # SHOW CAMERA
        # =================================================

        cv2.imshow(
            "AI Adaptive Elevator System",

            frame
        )


        # =================================================
        # PRESS Q TO EXIT
        # =================================================

        if (
            cv2.waitKey(1)
            & 0xFF
            == ord("q")
        ):

            break


# =========================================================
# 21. CLEANUP
# =========================================================

except KeyboardInterrupt:

    print()
    print(
        "System interrupted."
    )


finally:


    # Stop physical motor

    motor_stop()


    # Turn OFF virtual elevator LEDs

    E2_LED.off()

    E3_LED.off()


    # Camera cleanup

    camera.release()

    cv2.destroyAllWindows()


    # Close sensors

    floor0_sensor.close()

    floor1_sensor.close()

    floor2_sensor.close()


    # Close buttons

    floor0_button.close()

    floor1_button.close()

    floor2_button.close()


    # Close motor GPIO

    RPWM.close()

    LPWM.close()

    REN.close()

    LEN.close()


    # Close LEDs

    E2_LED.close()

    E3_LED.close()

    oled.clear()


    print()
    print(
        "AI ELEVATOR SYSTEM STOPPED SAFELY."
    )

