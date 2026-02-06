# video_processor.py
import cv2
import mediapipe as mp
import numpy as np
import time
from ear_calculator import calculate_ear
from config import (
    MAX_NUM_FACES, MIN_DETECTION_CONFIDENCE, MIN_TRACKING_CONFIDENCE,
    CONSECUTIVE_FRAMES, NORMAL_BLINK_MAX_FRAMES,
    VOLUNTARY_BLINK_FRAMES, LONG_BLINK_FRAMES,
    LEFT_EYE, RIGHT_EYE
)
from events import push_event

class VideoProcessor:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=MAX_NUM_FACES,
            min_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE
        )
        self.cap = None
        self.ear_threshold = 0.25
        self.normal_blink_counter = 0
        self.voluntary_blink_counter = 0
        self.long_blink_counter = 0
        self.frame_counter = 0
        self.fps = 30
        self.calibrated = False
        self._calib_event_sent = False

    def start_capture(self, cam_index=0):
        self.cap = cv2.VideoCapture(cam_index)
        if not self.cap.isOpened():
            print("Error: Could not open webcam.")
            return False
        return True

    def calibrate(self, duration_open=4, duration_blink=4):
        # Step 0: pre-instruction (on-camera)
        print("Calibration: starting. Keep face in frame.")
        # Step 1: collect open-eye EAR values
        open_vals = []
        frame_count = 0
        t0 = time.time()
        while (time.time() - t0) < duration_open:
            ret, frame = self.cap.read()
            if not ret:
                continue
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = self.face_mesh.process(rgb)
            if res.multi_face_landmarks:
                for lm in res.multi_face_landmarks:
                    l = calculate_ear(LEFT_EYE, lm.landmark, frame.shape)
                    r = calculate_ear(RIGHT_EYE, lm.landmark, frame.shape)
                    open_vals.append((l + r) / 2.0)
            cv2.putText(frame, "Calibration: Keep eyes OPEN", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0),2)
            cv2.imshow("Calibration", frame)
            frame_count += 1
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        elapsed = time.time() - t0
        self.fps = frame_count/elapsed if elapsed > 0 else 30

        # Step 2: ask user to blink (on-camera text "Blink now")
        blink_vals = []
        t1 = time.time()
        while (time.time() - t1) < duration_blink:
            ret, frame = self.cap.read()
            if not ret:
                continue
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res = self.face_mesh.process(rgb)
            if res.multi_face_landmarks:
                for lm in res.multi_face_landmarks:
                    l = calculate_ear(LEFT_EYE, lm.landmark, frame.shape)
                    r = calculate_ear(RIGHT_EYE, lm.landmark, frame.shape)
                    blink_vals.append((l + r) / 2.0)
            cv2.putText(frame, "Calibration: Blink NOW", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0),2)
            cv2.imshow("Calibration", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        # Compute threshold
        if open_vals and blink_vals:
            avg_open = np.mean(open_vals)
            min_closed = np.min(blink_vals)
            self.ear_threshold = (avg_open + min_closed) / 2.0
            print(f"Calibration complete. OpenEAR={avg_open:.3f}, ClosedMin={min_closed:.3f}, Threshold={self.ear_threshold:.3f}")
        else:
            print("Calibration insufficient; using default threshold 0.25")
            self.ear_threshold = 0.25

        # mark as calibrated and emit events (burst so SSE won't miss)
        self.calibrated = True
        if not self._calib_event_sent:
            print("[EVENT] pushing CALIB_DONE burst")
            for _ in range(6):
                push_event("CALIB_DONE")
            self._calib_event_sent = True

        # short delay to let events propagate to server/browser
        time.sleep(0.4)
        cv2.destroyWindow("Calibration")
        return self.ear_threshold

    def process_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return None, False

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = self.face_mesh.process(rgb)
        blink_type = None

        if res.multi_face_landmarks:
            for lm in res.multi_face_landmarks:
                l = calculate_ear(LEFT_EYE, lm.landmark, frame.shape)
                r = calculate_ear(RIGHT_EYE, lm.landmark, frame.shape)
                avg = (l + r) / 2.0

                if avg < self.ear_threshold:
                    self.frame_counter += 1
                else:
                    if self.frame_counter >= CONSECUTIVE_FRAMES:
                        d = self.frame_counter
                        if d > LONG_BLINK_FRAMES:
                            blink_type = "RESET"
                            self.long_blink_counter += 1
                        elif d >= VOLUNTARY_BLINK_FRAMES:
                            blink_type = "SELECT"
                            self.voluntary_blink_counter += 1
                        else:
                            self.normal_blink_counter += 1
                    self.frame_counter = 0

                cv2.putText(frame, f"EAR:{avg:.2f}", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0),2)
                cv2.putText(frame, f"Vol:{self.voluntary_blink_counter}", (10,60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,255),2)
                cv2.putText(frame, f"Long:{self.long_blink_counter}", (10,90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,0,0),2)

                if blink_type and self.calibrated:
                    print(f"[EVENT] pushing event: {blink_type}")
                    push_event(blink_type)

        return frame, True

    def stop_capture(self):
        if self.cap:
            self.cap.release()
        cv2.destroyAllWindows()
        if hasattr(self, "face_mesh"):
            self.face_mesh.close()
        total = self.normal_blink_counter + self.voluntary_blink_counter + self.long_blink_counter
        print("\nFinal Counts -> Normal:", self.normal_blink_counter,
              "Voluntary(SELECT):", self.voluntary_blink_counter,
              "Long(RESET):", self.long_blink_counter, "Total:", total)