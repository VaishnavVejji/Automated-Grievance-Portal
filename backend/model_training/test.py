import torch
import joblib
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification

# Load saved model
tokenizer = DistilBertTokenizerFast.from_pretrained("complaint_category_model")
model = DistilBertForSequenceClassification.from_pretrained("complaint_category_model")
label_encoder = joblib.load("category_encoder.pkl")

def predict_category(text):
    inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True)
    outputs = model(**inputs)
    pred = torch.argmax(outputs.logits, dim=1).item()
    return label_encoder.inverse_transform([pred])[0]

# Example
print(predict_category("dead body found in the road"))
