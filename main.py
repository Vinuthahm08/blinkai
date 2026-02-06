# main.py
from video_processor import VideoProcessor
import cv2
import time

def main():
    vp = VideoProcessor()
    if not vp.start_capture():
        return

    # pre-calibration instruction (camera)
    t0 = time.time()
    while time.time() - t0 < 2.8:
        ret, frame = vp.cap.read()
        if not ret:
            continue
        cv2.putText(frame, "Get ready: Calibration will start...", (10,30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0,255,0),2)
        cv2.imshow("Calibration", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            vp.stop_capture()
            return

    # run calibration (this will push CALIB_DONE events)
    vp.calibrate(duration_open=4, duration_blink=4)

    print("Calibration done. Starting blink detection. Press 'q' to quit.")
    while True:
        frame, ok = vp.process_frame()
        if not ok:
            break
        cv2.imshow("Blink Detector", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    vp.stop_capture()

if __name__ == "__main__":
    main()