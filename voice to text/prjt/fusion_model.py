import tensorflow as tf
import numpy as np
from tensorflow.keras.layers import (
    Input, Dense, Dropout, MultiHeadAttention,
    LayerNormalization, Softmax, Reshape,
    Concatenate, Multiply, Lambda
)
from tensorflow.keras.models import Model


# ==============================
# Build Attention Fusion Model
# ==============================

def build_model():

    TEXT_DIM = 768
    IMAGE_DIM = 2048
    AUDIO_DIM = 768

    HIDDEN_DIM = 512
    NUM_HEADS = 4

    NUM_DEPARTMENTS = 5
    NUM_PRIORITY = 3


    # Inputs
    text_input = Input(shape=(TEXT_DIM,), name="text_input")
    image_input = Input(shape=(IMAGE_DIM,), name="image_input")
    audio_input = Input(shape=(AUDIO_DIM,), name="audio_input")


    # Projection Layers
    text_proj = Dense(HIDDEN_DIM, activation='relu')(text_input)
    image_proj = Dense(HIDDEN_DIM, activation='relu')(image_input)
    audio_proj = Dense(HIDDEN_DIM, activation='relu')(audio_input)


    # Add sequence dimension
    text_seq = Reshape((1, HIDDEN_DIM))(text_proj)
    image_seq = Reshape((1, HIDDEN_DIM))(image_proj)
    audio_seq = Reshape((1, HIDDEN_DIM))(audio_proj)


    # Combine modalities
    combined = Concatenate(axis=1)([text_seq, image_seq, audio_seq])


    # ==============================
    # Attention Fusion
    # ==============================

    attention_layer = MultiHeadAttention(
        num_heads=NUM_HEADS,
        key_dim=HIDDEN_DIM
    )

    attention_output = attention_layer(combined, combined)

    attention_output = LayerNormalization()(attention_output)


    # ==============================
    # Modality Attention Weights
    # ==============================

    weights = Dense(1, activation='tanh')(attention_output)

    weights = Softmax(axis=1)(weights)


    weighted = Multiply()([weights, attention_output])

    fused = Lambda(lambda x: tf.reduce_sum(x, axis=1))(weighted)


    # ==============================
    # Shared Dense Layer
    # ==============================

    x = Dense(256, activation='relu')(fused)

    x = Dropout(0.3)(x)


    # ==============================
    # Output 1 : Department
    # ==============================

    department_output = Dense(
        NUM_DEPARTMENTS,
        activation='softmax',
        name="department"
    )(x)


    # ==============================
    # Output 2 : Priority
    # ==============================

    priority_output = Dense(
        NUM_PRIORITY,
        activation='softmax',
        name="priority"
    )(x)


    model = Model(
        inputs=[text_input, image_input, audio_input],
        outputs=[department_output, priority_output]
    )


    model.compile(
        optimizer='adam',
        loss={
            "department": "sparse_categorical_crossentropy",
            "priority": "sparse_categorical_crossentropy"
        },
        metrics=["accuracy"]
    )

    return model


# ==============================
# Main Function
# ==============================

def main():

    model = build_model()

    print("\nMODEL SUMMARY\n")

    model.summary()


    # ==============================
    # Example Complaint
    # ==============================

    complaint_text = "Garbage is overflowing near the market"

    print("\nComplaint Text:")
    print(complaint_text)


    # ==============================
    # Simulated Feature Inputs
    # ==============================

    text_features = np.random.rand(1, 768)

    image_features = np.random.rand(1, 2048)

    audio_features = np.random.rand(1, 768)


    # ==============================
    # Prediction
    # ==============================

    dept_pred, priority_pred = model.predict(
        [text_features, image_features, audio_features]
    )


    # ==============================
    # Class Labels
    # ==============================

    department_classes = [
        "Sanitation",
        "Road Maintenance",
        "Electricity",
        "Water Supply",
        "Others"
    ]


    priority_classes = [
        "Low",
        "Medium",
        "High"
    ]


    dept_index = np.argmax(dept_pred)

    priority_index = np.argmax(priority_pred)


    # ==============================
    # Output Results
    # ==============================

    print("\nDepartment Probabilities:")
    print(dept_pred)

    print("\nPriority Probabilities:")
    print(priority_pred)


    print("\nFINAL RESULT")

    print("Department :", department_classes[dept_index])

    print("Priority   :", priority_classes[priority_index])


# ==============================
# Run Program
# ==============================

if __name__ == "__main__":
    main()