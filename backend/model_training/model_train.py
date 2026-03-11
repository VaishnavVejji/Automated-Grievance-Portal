import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from datasets import Dataset
from transformers import (
    DistilBertTokenizerFast,
    DistilBertForSequenceClassification,
    Trainer,
    TrainingArguments
)
import joblib
import torch

# -------------------------------
# 1️⃣ Load Dataset
# -------------------------------
df = pd.read_csv("text_comp.csv")

df = df.rename(columns={
    "Description": "text",
    "Category": "label"
})

label_encoder = LabelEncoder()
df["label"] = label_encoder.fit_transform(df["label"])

# -------------------------------
# 2️⃣ Train-Test Split
# -------------------------------
train_df, test_df = train_test_split(
    df[["text", "label"]],
    test_size=0.2,
    random_state=42,
    stratify=df["label"]  # IMPORTANT for small datasets
)

# -------------------------------
# 3️⃣ Tokenizer
# -------------------------------
tokenizer = DistilBertTokenizerFast.from_pretrained(
    "distilbert-base-uncased"
)

def tokenize(batch):
    return tokenizer(
        batch["text"],
        truncation=True,
        padding="max_length",
        max_length=128
    )

train_dataset = Dataset.from_pandas(train_df.reset_index(drop=True))
test_dataset = Dataset.from_pandas(test_df.reset_index(drop=True))

train_dataset = train_dataset.map(tokenize, batched=True)
test_dataset = test_dataset.map(tokenize, batched=True)

train_dataset.set_format(
    type="torch",
    columns=["input_ids", "attention_mask", "label"]
)
test_dataset.set_format(
    type="torch",
    columns=["input_ids", "attention_mask", "label"]
)

# -------------------------------
# 4️⃣ Model
# -------------------------------
num_labels = len(label_encoder.classes_)

model = DistilBertForSequenceClassification.from_pretrained(
    "distilbert-base-uncased",
    num_labels=num_labels
)

# -------------------------------
# 5️⃣ Training Arguments (FIXED)
# -------------------------------
training_args = TrainingArguments(
    output_dir="./results",
    do_train=True,
    do_eval=True,
    learning_rate=2e-5,
    per_device_train_batch_size=8,
    per_device_eval_batch_size=8,
    num_train_epochs=4,
    weight_decay=0.01,
    logging_dir="./logs",
    logging_steps=10,
    save_total_limit=1,
    report_to="none"  # avoids extra dependency issues
)

# -------------------------------
# 6️⃣ Trainer
# -------------------------------
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    eval_dataset=test_dataset,
    tokenizer=tokenizer
)

# -------------------------------
# 7️⃣ Train
# -------------------------------
trainer.train()

# -------------------------------
# 8️⃣ Save Model
# -------------------------------
model.save_pretrained("complaint_category_model")
tokenizer.save_pretrained("complaint_category_model")
joblib.dump(label_encoder, "category_encoder.pkl")

print("✅ Complaint category classifier trained successfully!")
