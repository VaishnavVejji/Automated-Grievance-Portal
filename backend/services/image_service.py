import torch
from PIL import Image
import io
from transformers import AutoImageProcessor, AutoModelForImageClassification

MODEL_PATH = "models/image/image_model/dept_image_model"

processor = AutoImageProcessor.from_pretrained(MODEL_PATH)
model = AutoModelForImageClassification.from_pretrained(MODEL_PATH)

model.eval()


def predict_image(image_bytes):

    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    inputs = processor(images=image, return_tensors="pt")

    with torch.no_grad():
        outputs = model(**inputs)

    logits = outputs.logits

    probabilities = torch.nn.functional.softmax(logits, dim=1)

    confidence, predicted_class_id = torch.max(probabilities, dim=1)

    label = model.config.id2label[predicted_class_id.item()]

    return label, confidence.item()