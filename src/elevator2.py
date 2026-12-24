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

