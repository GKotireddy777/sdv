import os
import sys
print(sys.executable)
import numpy as np
from sklearn.model_selection import train_test_split  # Import train_test_split
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping


# Parameters
DATASET_PATH = "gesture_dataset"
MODEL_PATH = "gesture_model.h5"
SEQUENCE_LENGTH = 30
INPUT_SHAPE = (SEQUENCE_LENGTH, 63)  # 21 landmarks * 3 coordinates

def load_dataset():
    X, y = [], []
    gesture_classes = sorted([d for d in os.listdir(DATASET_PATH) if os.path.isdir(os.path.join(DATASET_PATH, d))])

    for class_idx, class_name in enumerate(gesture_classes):
        class_dir = os.path.join(DATASET_PATH, class_name)
        for sample_file in os.listdir(class_dir):
            sample_path = os.path.join(class_dir, sample_file)
            if sample_file.endswith('.npy'):
                sequence = np.load(sample_path)
                if sequence.shape == INPUT_SHAPE:  # Check for valid shape
                    X.append(sequence)
                    y.append(class_idx)

    if not X:
        raise ValueError("No valid data found in the dataset directory.")

    return np.array(X), to_categorical(np.array(y))

def create_model(num_classes):
    model = Sequential([
        LSTM(64, return_sequences=True, input_shape=INPUT_SHAPE),
        Dropout(0.2),
        LSTM(128, return_sequences=True),
        Dropout(0.2),
        LSTM(64),
        Dropout(0.2),
        Dense(64, activation='relu'),
        Dense(num_classes, activation='softmax')
    ])

    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
    return model

def train_model():
    X, y = load_dataset()
    print(f"Dataset loaded with {len(X)} samples.")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    num_classes = y.shape[1]
    model = create_model(num_classes)
    model.summary()

    callbacks = [
        ModelCheckpoint(MODEL_PATH, monitor='val_accuracy', save_best_only=True, mode='max', verbose=1),
        EarlyStopping(monitor='val_accuracy', patience=10, restore_best_weights=True)
    ]

    model.fit(
        X_train, y_train,
        validation_data=(X_test, y_test),
        epochs=50,
        batch_size=32,
        callbacks=callbacks
    )

    loss, accuracy = model.evaluate(X_test, y_test)
    print(f"Test Accuracy: {accuracy * 100:.2f}%")

if __name__ == "__main__":
    train_model()