import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import torch
from torch.utils.data import Dataset, DataLoader
from transformers import BertTokenizer, BertForSequenceClassification
from torch.optim import AdamW
import os


df = pd.read_csv("text_comp.csv")   


required_cols = {"Description", "Category", "Priority"}
assert required_cols.issubset(df.columns), f"CSV must contain columns: {required_cols}"


le_category = LabelEncoder()
le_priority = LabelEncoder()

df["CategoryLabel"] = le_category.fit_transform(df["Category"].astype(str))
df["PriorityLabel"] = le_priority.fit_transform(df["Priority"].astype(str))


train_texts, test_texts, train_cat, test_cat = train_test_split(
    df["Description"].tolist(),
    df["CategoryLabel"].tolist(),
    test_size=0.1,
    random_state=42,
    stratify=df["CategoryLabel"]
)

train_texts2, test_texts2, train_pri, test_pri = train_test_split(
    df["Description"].tolist(),
    df["PriorityLabel"].tolist(),
    test_size=0.1,
    random_state=42,
    stratify=df["PriorityLabel"]
)

# -----------------------------
# 3. TOKENIZATION
# -----------------------------
tokenizer = BertTokenizer.from_pretrained('bert-base-uncased')

class ComplaintDataset(Dataset):
    def __init__(self, texts, labels):
        self.texts = [str(t) if t is not None else "" for t in texts]
        self.labels = labels

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = self.texts[idx] if self.texts[idx].strip() != "" else "no description provided"
        item = tokenizer(
            text,
            padding='max_length',
            truncation=True,
            max_length=64,
            return_tensors="pt"
        )
        item = {k: v.squeeze(0) for k,v in item.items()}
        item['labels'] = torch.tensor(self.labels[idx], dtype=torch.long)
        return item

train_loader = DataLoader(ComplaintDataset(train_texts, train_cat), batch_size=8, shuffle=True)
train_loader2 = DataLoader(ComplaintDataset(train_texts2, train_pri), batch_size=8, shuffle=True)

# -----------------------------
# 4. TRAIN TWO SEPARATE MODELS
# -----------------------------
num_cat_classes = len(le_category.classes_)
num_pri_classes = len(le_priority.classes_)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# CATEGORY MODEL
model_cat = BertForSequenceClassification.from_pretrained('bert-base-uncased', num_labels=num_cat_classes)
optimizer_cat = AdamW(model_cat.parameters(), lr=2e-5)

# PRIORITY MODEL
model_pri = BertForSequenceClassification.from_pretrained('bert-base-uncased', num_labels=num_pri_classes)
optimizer_pri = AdamW(model_pri.parameters(), lr=2e-5)

model_cat.to(device)
model_pri.to(device)

# -----------------------------
# 5. TRAINING LOOP (one epoch for speed)
# -----------------------------
def train_one_epoch(model, loader, optimizer):
    model.train()
    for batch in loader:
        optimizer.zero_grad()
        batch = {k: v.to(device) for k,v in batch.items()}
        outputs = model(**batch)
        loss = outputs.loss
        loss.backward()
        optimizer.step()

print("Training category model...")
train_one_epoch(model_cat, train_loader, optimizer_cat)

print("Training priority model...")
train_one_epoch(model_pri, train_loader2, optimizer_pri)

# Save models
os.makedirs("category_model", exist_ok=True)
os.makedirs("priority_model", exist_ok=True)
model_cat.save_pretrained("category_model")
model_pri.save_pretrained("priority_model")
tokenizer.save_pretrained("tokenizer")

print("Training complete.")

# -----------------------------
# 6. PREDICTION FUNCTION
# -----------------------------
def predict(text: str):
    text = text if (text and str(text).strip() != "") else "no description provided"
    encoding = tokenizer(text, return_tensors="pt", truncation=True, padding="max_length", max_length=64)
    encoding = {k: v.to(device) for k,v in encoding.items()}

    model_cat.eval()
    model_pri.eval()
    with torch.no_grad():
        cat_output = model_cat(**encoding)
        pri_output = model_pri(**encoding)

    cat_label = torch.argmax(cat_output.logits, dim=1).cpu().item()
    pri_label = torch.argmax(pri_output.logits, dim=1).cpu().item()

    return le_category.inverse_transform([cat_label])[0], le_priority.inverse_transform([pri_label])[0]

# -----------------------------
# TEST PREDICTION
# -----------------------------
if __name__ == "__main__":
    test_text = input("Enter the complaint")
    dept, priority = predict(test_text)

    print("\nInput:", test_text)
    print("Predicted Department:", dept)
    print("Predicted Priority:", priority)
