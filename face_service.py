import cv2
import face_recognition

known_encodings = []


def register_face():

    cap = cv2.VideoCapture(0)

    ret, frame = cap.read()

    cap.release()

    if not ret:
        return {"status": "camera error"}

    rgb = frame[:, :, ::-1]

    faces = face_recognition.face_locations(rgb)

    if len(faces) == 0:
        return {"status": "no face detected"}

    encoding = face_recognition.face_encodings(rgb, faces)[0]

    known_encodings.append(encoding)

    return {"status": "face registered"}


def login_face():

    cap = cv2.VideoCapture(0)

    ret, frame = cap.read()

    cap.release()

    if not ret:
        return {"status": "camera error"}

    rgb = frame[:, :, ::-1]

    faces = face_recognition.face_locations(rgb)

    if len(faces) == 0:
        return {"status": "no face detected"}

    encoding = face_recognition.face_encodings(rgb, faces)[0]

    for known in known_encodings:

        match = face_recognition.compare_faces([known], encoding)

        if match[0]:
            return {"status": "login successful"}

    return {"status": "face not recognized"}